"""
test_cache.py — Тесты SimpleCache из data_service.

Покрывает: set/get/delete, TTL expiry, clear, size,
           thread-safety при конкурентных операциях.
"""
import time
import threading
import pytest
from unittest.mock import patch
from datetime import datetime, timedelta


# ── Импорт через патч настроек ─────────────────────────────────────────────

import os
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from app.services.data_service import SimpleCache


# ── Базовые операции ────────────────────────────────────────────────────────

class TestSimpleCacheBasic:

    def test_set_and_get(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_get_missing_key_returns_none(self):
        cache = SimpleCache(ttl_hours=1)
        assert cache.get("nonexistent") is None

    def test_overwrite_existing_key(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("key", "old")
        cache.set("key", "new")
        assert cache.get("key") == "new"

    def test_multiple_keys(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.set("c", 3)
        assert cache.get("a") == 1
        assert cache.get("b") == 2
        assert cache.get("c") == 3

    def test_stores_any_type(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("list",  [1, 2, 3])
        cache.set("dict",  {"x": 1})
        cache.set("none",  None)
        cache.set("int",   42)
        assert cache.get("list") == [1, 2, 3]
        assert cache.get("dict") == {"x": 1}
        # None хранится но не отличается от miss — это ожидаемое поведение
        assert cache.get("int") == 42

    def test_size_empty(self):
        cache = SimpleCache(ttl_hours=1)
        assert cache.size() == 0

    def test_size_after_set(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("a", 1)
        cache.set("b", 2)
        assert cache.size() == 2

    def test_clear_empties_cache(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.clear()
        assert cache.size() == 0
        assert cache.get("a") is None

    def test_size_after_overwrite_stays_same(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("key", 1)
        cache.set("key", 2)
        assert cache.size() == 1


# ── TTL ──────────────────────────────────────────────────────────────────────

class TestSimpleCacheTTL:

    def test_unexpired_entry_returned(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("k", "v")
        assert cache.get("k") == "v"

    def test_expired_entry_returns_none(self):
        """Мокаем время чтобы не ждать настоящий час."""
        cache = SimpleCache(ttl_hours=1)
        cache.set("k", "v")
        # Имитируем что запись сделана 2 часа назад
        past = datetime.now() - timedelta(hours=2)
        cache._store["k"]["loaded_at"] = past
        assert cache.get("k") is None

    def test_expired_entry_removed_from_store(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("k", "v")
        past = datetime.now() - timedelta(hours=2)
        cache._store["k"]["loaded_at"] = past
        cache.get("k")  # trigger cleanup
        assert "k" not in cache._store

    def test_expired_entry_reduces_size(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("k", "v")
        past = datetime.now() - timedelta(hours=2)
        cache._store["k"]["loaded_at"] = past
        cache.get("k")
        assert cache.size() == 0

    def test_mixed_expired_and_fresh(self):
        cache = SimpleCache(ttl_hours=1)
        cache.set("fresh", "yes")
        cache.set("stale", "no")
        past = datetime.now() - timedelta(hours=2)
        cache._store["stale"]["loaded_at"] = past
        assert cache.get("fresh") == "yes"
        assert cache.get("stale") is None


# ── Thread safety ─────────────────────────────────────────────────────────────

class TestSimpleCacheThreadSafety:

    def test_concurrent_writes_no_exception(self):
        cache = SimpleCache(ttl_hours=1)
        errors = []

        def writer(i):
            try:
                for j in range(50):
                    cache.set(f"key_{i}_{j}", i * j)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(10)]
        for t in threads: t.start()
        for t in threads: t.join()

        assert errors == [], f"Ошибки при конкурентной записи: {errors}"

    def test_concurrent_reads_no_exception(self):
        cache = SimpleCache(ttl_hours=1)
        for i in range(20):
            cache.set(f"k{i}", i)
        errors = []

        def reader():
            try:
                for i in range(20):
                    cache.get(f"k{i}")
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=reader) for _ in range(10)]
        for t in threads: t.start()
        for t in threads: t.join()

        assert errors == []

    def test_concurrent_read_write_no_corruption(self):
        cache = SimpleCache(ttl_hours=1)
        results = []

        def mixed(i):
            cache.set(f"key_{i}", i)
            val = cache.get(f"key_{i}")
            if val is not None:
                results.append(val)

        threads = [threading.Thread(target=mixed, args=(i,)) for i in range(100)]
        for t in threads: t.start()
        for t in threads: t.join()
        # Все значения должны быть корректными целыми числами
        assert all(isinstance(v, int) for v in results)
