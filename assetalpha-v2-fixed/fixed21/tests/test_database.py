"""
test_database.py — Тесты модуля database.py

Покрывает: _clean_db_url, init_engine (успех/провал/пустой URL),
           get_engine, dispose_engine.
"""
import os
import pytest
from unittest.mock import patch, MagicMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

import app.database as db_module
from app.database import _clean_db_url


# ── _clean_db_url ─────────────────────────────────────────────────────────────

class TestCleanDbUrl:

    def test_standard_postgresql_unchanged(self):
        url = "postgresql://user:pass@localhost:5432/mydb"
        assert _clean_db_url(url) == url

    def test_asyncpg_converted_to_sync(self):
        url = "postgresql+asyncpg://user:pass@localhost:5432/mydb"
        result = _clean_db_url(url)
        assert result == "postgresql://user:pass@localhost:5432/mydb"

    def test_postgres_asyncpg_scheme_converted(self):
        url = "postgres+asyncpg://user:pass@localhost:5432/mydb"
        result = _clean_db_url(url)
        assert result == "postgresql://user:pass@localhost:5432/mydb"

    def test_empty_string_unchanged(self):
        assert _clean_db_url("") == ""

    def test_no_asyncpg_in_url_unchanged(self):
        url = "postgresql://u:p@host/db?sslmode=require"
        assert _clean_db_url(url) == url


# ── init_engine ───────────────────────────────────────────────────────────────

# ── Реальные функции до session-патча conftest ───────────────────────────────
# conftest патчит app.database.init_engine / dispose_engine / get_engine на уровне
# сессии (autouse=True). Чтобы тестировать реальные реализации — сохраняем ссылки
# из исходного кода через importlib ДО того как патч подменит их в модуле.

import importlib as _importlib
_db_src = _importlib.import_module("app.database")
# Сохраняем реальные реализации как атрибуты тестового модуля
_real_init_engine    = _db_src.init_engine.__func__ if hasattr(_db_src.init_engine, "__func__") else _db_src.init_engine
_real_dispose_engine = _db_src.dispose_engine.__func__ if hasattr(_db_src.dispose_engine, "__func__") else _db_src.dispose_engine
_real_get_engine     = _db_src.get_engine.__func__ if hasattr(_db_src.get_engine, "__func__") else _db_src.get_engine


class TestInitEngine:

    def setup_method(self):
        """Сбрасываем глобальный engine перед каждым тестом."""
        db_module._engine = None

    def teardown_method(self):
        db_module._engine = None

    def test_empty_url_returns_none(self):
        result = _real_init_engine("")
        assert result is None

    def test_empty_url_engine_stays_none(self):
        _real_init_engine("")
        assert db_module._engine is None

    def test_successful_connection(self):
        mock_engine = MagicMock()
        mock_conn   = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__  = MagicMock(return_value=False)
        mock_engine.connect.return_value = mock_conn
        mock_conn.execute.return_value   = MagicMock()

        with patch("app.database.create_engine", return_value=mock_engine):
            result = _real_init_engine("postgresql://u:p@h/db")

        assert result is mock_engine
        assert db_module._engine is mock_engine

    def test_connection_failure_returns_none(self):
        with patch("app.database.create_engine", side_effect=Exception("Connection refused")):
            result = _real_init_engine("postgresql://bad:url@nowhere/db")

        assert result is None
        assert db_module._engine is None

    def test_returns_none_when_select_fails(self):
        mock_engine = MagicMock()
        mock_conn   = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__  = MagicMock(return_value=False)
        mock_conn.execute.side_effect = Exception("Auth error")
        mock_engine.connect.return_value = mock_conn

        with patch("app.database.create_engine", return_value=mock_engine):
            result = _real_init_engine("postgresql://u:p@h/db")

        assert result is None


# ── get_engine / dispose_engine ───────────────────────────────────────────────

class TestGetAndDisposeEngine:

    def setup_method(self):
        db_module._engine = None

    def teardown_method(self):
        db_module._engine = None

    def test_get_engine_initially_none(self):
        assert db_module._engine is None

    def test_get_engine_after_set(self):
        mock = MagicMock()
        db_module._engine = mock
        result = _real_get_engine()
        assert result is mock

    def test_dispose_calls_engine_dispose(self):
        mock = MagicMock()
        db_module._engine = mock
        _real_dispose_engine()
        mock.dispose.assert_called_once()

    def test_dispose_sets_engine_to_none(self):
        db_module._engine = MagicMock()
        _real_dispose_engine()
        assert db_module._engine is None

    def test_dispose_when_none_is_safe(self):
        db_module._engine = None
        _real_dispose_engine()
        assert db_module._engine is None
