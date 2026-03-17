"""
test_auth_extended.py — Расширенные тесты аутентификации

Покрывает:
- Rate limiting (_RateLimiter): логика, TTL, thread-safety
- PATCH /api/auth/level — смена уровня знаний, новый JWT
- GET  /api/user/level  — чтение уровня из JWT
- POST /api/user/level  — сохранение уровня в БД
"""
import os
import time
import threading
import pytest
from unittest.mock import patch, MagicMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from app.routers.auth import _RateLimiter


# ── _RateLimiter unit tests ───────────────────────────────────────────────────

class TestRateLimiter:

    def test_first_request_allowed(self):
        limiter = _RateLimiter(max_calls=5, window_seconds=60)
        assert limiter.is_allowed("1.2.3.4") is True

    def test_within_limit_all_allowed(self):
        limiter = _RateLimiter(max_calls=3, window_seconds=60)
        assert limiter.is_allowed("ip") is True
        assert limiter.is_allowed("ip") is True
        assert limiter.is_allowed("ip") is True

    def test_exceeds_limit_blocked(self):
        limiter = _RateLimiter(max_calls=3, window_seconds=60)
        for _ in range(3):
            limiter.is_allowed("ip")
        assert limiter.is_allowed("ip") is False

    def test_different_ips_independent(self):
        limiter = _RateLimiter(max_calls=2, window_seconds=60)
        limiter.is_allowed("ip1")
        limiter.is_allowed("ip1")
        # ip1 превысил лимит, ip2 — нет
        assert limiter.is_allowed("ip1") is False
        assert limiter.is_allowed("ip2") is True

    def test_window_reset_allows_again(self):
        limiter = _RateLimiter(max_calls=2, window_seconds=1)
        limiter.is_allowed("ip")
        limiter.is_allowed("ip")
        assert limiter.is_allowed("ip") is False
        time.sleep(1.1)
        assert limiter.is_allowed("ip") is True

    def test_seconds_until_reset_zero_when_not_blocked(self):
        limiter = _RateLimiter(max_calls=5, window_seconds=60)
        limiter.is_allowed("ip")
        wait = limiter.seconds_until_reset("ip")
        assert isinstance(wait, int)
        assert wait >= 0

    def test_seconds_until_reset_positive_when_blocked(self):
        limiter = _RateLimiter(max_calls=2, window_seconds=60)
        limiter.is_allowed("ip")
        limiter.is_allowed("ip")
        wait = limiter.seconds_until_reset("ip")
        assert wait > 0
        assert wait <= 61

    def test_unknown_ip_reset_is_zero(self):
        limiter = _RateLimiter(max_calls=5, window_seconds=60)
        assert limiter.seconds_until_reset("never_seen") == 0

    def test_thread_safe_concurrent_requests(self):
        limiter = _RateLimiter(max_calls=100, window_seconds=60)
        results = []

        def make_request():
            results.append(limiter.is_allowed("shared_ip"))

        threads = [threading.Thread(target=make_request) for _ in range(50)]
        for t in threads: t.start()
        for t in threads: t.join()

        assert len(results) == 50
        allowed = sum(1 for r in results if r)
        assert allowed == 50  # все 50 запросов в пределах лимита 100


# ── PATCH /api/auth/level ─────────────────────────────────────────────────────

class TestPatchAuthLevel:

    @pytest.fixture
    def setup(self, client, mock_db):
        """Создаём пользователя и возвращаем заголовки."""
        import bcrypt
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel

        hashed = bcrypt.hashpw(b"pass123456", bcrypt.gensalt()).decode()
        mock_db["leveluser"] = {
            "username":        "leveluser",
            "hashed_password": hashed,
            "email":           None,
            "knowledge_level": "beginner",
            "created_at":      "2024-01-01",
        }
        token = _create_token("leveluser", KnowledgeLevel.beginner)
        return {"Authorization": f"Bearer {token}"}

    def test_patch_level_returns_200(self, client, mock_db, setup):
        with patch("app.routers.auth.get_engine", return_value=MagicMock(
            connect=MagicMock(return_value=MagicMock(
                __enter__=MagicMock(return_value=MagicMock(execute=MagicMock(), commit=MagicMock())),
                __exit__=MagicMock(return_value=False)
            ))
        )):
            r = client.patch("/api/auth/level?level=professional", headers=setup)
        assert r.status_code == 200

    def test_patch_level_returns_new_token(self, client, mock_db, setup):
        mock_conn = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__  = MagicMock(return_value=False)
        mock_conn.execute   = MagicMock()
        mock_conn.commit    = MagicMock()

        with patch("app.routers.auth.get_engine", return_value=MagicMock(connect=MagicMock(return_value=mock_conn))):
            r = client.patch("/api/auth/level?level=professional", headers=setup)
        data = r.json()
        assert "access_token" in data
        assert data["access_token"] != ""

    def test_patch_level_response_contains_level(self, client, mock_db, setup):
        mock_conn = MagicMock()
        mock_conn.__enter__ = MagicMock(return_value=mock_conn)
        mock_conn.__exit__  = MagicMock(return_value=False)
        mock_conn.execute   = MagicMock()
        mock_conn.commit    = MagicMock()

        with patch("app.routers.auth.get_engine", return_value=MagicMock(connect=MagicMock(return_value=mock_conn))):
            r = client.patch("/api/auth/level?level=professional", headers=setup)
        assert r.json().get("knowledge_level") == "professional"

    def test_patch_level_without_auth_returns_401(self, client):
        r = client.patch("/api/auth/level?level=professional")
        assert r.status_code == 401

    def test_patch_invalid_level_returns_422(self, client, mock_db, setup):
        r = client.patch("/api/auth/level?level=expert", headers=setup)
        assert r.status_code == 422

    def test_patch_level_db_unavailable_returns_503(self, client, mock_db, setup):
        with patch("app.routers.auth.get_engine", return_value=None):
            r = client.patch("/api/auth/level?level=professional", headers=setup)
        assert r.status_code == 503


# ── GET/POST /api/user/level ──────────────────────────────────────────────────

class TestUserLevel:

    def test_get_level_no_token_returns_beginner(self, client):
        r = client.get("/api/user/level")
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"

    def test_get_level_with_pro_token(self, client):
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel
        token = _create_token("anyone", KnowledgeLevel.professional)
        r = client.get("/api/user/level", headers={"Authorization": f"Bearer {token}"})
        assert r.json()["level"] == "professional"

    def test_get_level_response_has_message(self, client):
        r = client.get("/api/user/level")
        assert "message" in r.json()

    def test_post_level_beginner(self, client, auth_headers):
        r = client.post("/api/user/level",
                        json={"level": "beginner"},
                        headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"

    def test_post_level_professional(self, client, auth_headers):
        r = client.post("/api/user/level",
                        json={"level": "professional"},
                        headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["level"] == "professional"

    def test_post_level_invalid_value_returns_422(self, client, auth_headers):
        r = client.post("/api/user/level",
                        json={"level": "master"},
                        headers=auth_headers)
        assert r.status_code == 422
