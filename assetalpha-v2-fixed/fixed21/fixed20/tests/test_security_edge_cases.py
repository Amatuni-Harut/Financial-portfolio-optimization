"""
test_security_edge_cases.py — Security/auth edge cases и граничные условия

Покрывает:
- JWT: истёкший токен, неверная подпись, кривой payload
- Rate limiter: граничные значения, concurrent IP
- Password: bcrypt edge cases
- _create_token / _get_user: изоляция
- Роутер /api/auth: граничные HTTP сценарии
"""
import os
import time
import pytest
import threading
from unittest.mock import patch, MagicMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")


# ── JWT edge cases ─────────────────────────────────────────────────────────────

class TestJwtEdgeCases:

    def test_expired_token_returns_none(self):
        from app.routers.auth import _create_token, get_current_user
        from app.models import KnowledgeLevel
        from datetime import timedelta
        from jose import jwt
        from config import get_settings
        import asyncio

        settings = get_settings()
        from datetime import datetime, timezone
        expired_payload = {
            "sub": "testuser",
            "level": "beginner",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        }
        token = jwt.encode(expired_payload, settings.secret_key, algorithm="HS256")
        result = asyncio.get_event_loop().run_until_complete(get_current_user(token))
        assert result is None

    def test_token_with_wrong_secret_returns_none(self):
        from app.routers.auth import get_current_user
        from jose import jwt
        from datetime import datetime, timezone, timedelta
        import asyncio

        fake_token = jwt.encode(
            {"sub": "hacker", "level": "beginner",
             "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            "wrong_secret_key_thats_long_enough_32chars",
            algorithm="HS256",
        )
        result = asyncio.get_event_loop().run_until_complete(get_current_user(fake_token))
        assert result is None

    def test_malformed_token_returns_none(self):
        from app.routers.auth import get_current_user
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            get_current_user("not.a.valid.token.at.all")
        )
        assert result is None

    def test_none_token_returns_none(self):
        from app.routers.auth import get_current_user
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(get_current_user(None))
        assert result is None

    def test_token_without_sub_returns_none(self):
        from app.routers.auth import get_current_user
        from jose import jwt
        from datetime import datetime, timezone, timedelta
        from config import get_settings
        import asyncio

        settings = get_settings()
        token = jwt.encode(
            {"level": "beginner", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            settings.secret_key,
            algorithm="HS256",
        )
        result = asyncio.get_event_loop().run_until_complete(get_current_user(token))
        # sub отсутствует → возвращает None
        assert result is None

    def test_valid_token_returns_username(self):
        from app.routers.auth import _create_token, get_current_user
        from app.models import KnowledgeLevel
        import asyncio
        token = _create_token("alice", KnowledgeLevel.beginner)
        result = asyncio.get_event_loop().run_until_complete(get_current_user(token))
        assert result == "alice"

    def test_get_current_level_from_professional_token(self):
        from app.routers.auth import _create_token, get_current_level
        from app.models import KnowledgeLevel
        import asyncio
        token = _create_token("bob", KnowledgeLevel.professional)
        level = asyncio.get_event_loop().run_until_complete(get_current_level(token))
        assert level == KnowledgeLevel.professional

    def test_get_current_level_fallback_for_none(self):
        from app.routers.auth import get_current_level
        from app.models import KnowledgeLevel
        import asyncio
        level = asyncio.get_event_loop().run_until_complete(get_current_level(None))
        assert level == KnowledgeLevel.beginner


# ── Password hashing ──────────────────────────────────────────────────────────

class TestPasswordHashing:

    def test_hash_is_different_from_plain(self):
        from app.routers.auth import _hash_password
        hashed = _hash_password("mypassword")
        assert hashed != "mypassword"

    def test_verify_correct_password_returns_true(self):
        from app.routers.auth import _hash_password, _verify_password
        hashed = _hash_password("secret123")
        assert _verify_password("secret123", hashed) is True

    def test_verify_wrong_password_returns_false(self):
        from app.routers.auth import _hash_password, _verify_password
        hashed = _hash_password("secret123")
        assert _verify_password("wrongpass", hashed) is False

    def test_same_password_different_hashes(self):
        from app.routers.auth import _hash_password
        h1 = _hash_password("pass")
        h2 = _hash_password("pass")
        assert h1 != h2  # bcrypt с разными salt

    def test_verify_invalid_hash_returns_false(self):
        from app.routers.auth import _verify_password
        result = _verify_password("password", "not_a_valid_bcrypt_hash")
        assert result is False


# ── Rate limiter: граничные случаи ────────────────────────────────────────────

class TestRateLimiterEdgeCases:

    def test_exact_limit_allowed(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=3, window_seconds=60)
        for _ in range(3):
            assert limiter.is_allowed("ip1") is True

    def test_one_over_limit_blocked(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=3, window_seconds=60)
        for _ in range(3):
            limiter.is_allowed("ip2")
        assert limiter.is_allowed("ip2") is False

    def test_different_ips_do_not_interfere(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=1, window_seconds=60)
        limiter.is_allowed("ip_a")  # исчерпывает лимит для ip_a
        assert limiter.is_allowed("ip_a") is False
        assert limiter.is_allowed("ip_b") is True  # ip_b не затронут

    def test_thread_safety_no_race(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=50, window_seconds=60)
        results = []
        lock = threading.Lock()

        def hit():
            for _ in range(10):
                r = limiter.is_allowed("shared_ip")
                with lock:
                    results.append(r)

        threads = [threading.Thread(target=hit) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        allowed = sum(1 for r in results if r)
        # Ровно 50 запросов должны пройти (max_calls=50), остальные — нет
        assert allowed == 50

    def test_seconds_until_reset_zero_when_not_blocked(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=5, window_seconds=60)
        assert limiter.seconds_until_reset("fresh_ip") == 0

    def test_seconds_until_reset_positive_when_blocked(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=1, window_seconds=60)
        limiter.is_allowed("blocked_ip")
        limiter.is_allowed("blocked_ip")  # заблокирован
        wait = limiter.seconds_until_reset("blocked_ip")
        assert wait > 0

    def test_window_expiry_clears_old_calls(self):
        from app.routers.auth import _RateLimiter
        limiter = _RateLimiter(max_calls=2, window_seconds=1)
        limiter.is_allowed("ip_exp")
        limiter.is_allowed("ip_exp")
        assert limiter.is_allowed("ip_exp") is False  # заблокирован
        time.sleep(1.1)
        # После истечения окна — снова разрешено
        assert limiter.is_allowed("ip_exp") is True


# ── _get_client_ip ─────────────────────────────────────────────────────────────

class TestGetClientIp:

    def test_returns_x_forwarded_for_first(self):
        from app.routers.auth import _get_client_ip
        request = MagicMock()
        request.headers = {"X-Forwarded-For": "10.0.0.1, 192.168.1.1"}
        request.client = MagicMock(host="127.0.0.1")
        assert _get_client_ip(request) == "10.0.0.1"

    def test_falls_back_to_client_host(self):
        from app.routers.auth import _get_client_ip
        request = MagicMock()
        request.headers = {}
        request.client = MagicMock(host="1.2.3.4")
        assert _get_client_ip(request) == "1.2.3.4"

    def test_returns_unknown_when_no_client(self):
        from app.routers.auth import _get_client_ip
        request = MagicMock()
        request.headers = {}
        request.client = None
        assert _get_client_ip(request) == "unknown"

    def test_strips_spaces_from_forwarded_for(self):
        from app.routers.auth import _get_client_ip
        request = MagicMock()
        request.headers = {"X-Forwarded-For": "  203.0.113.1  , 10.0.0.1"}
        request.client = None
        assert _get_client_ip(request) == "203.0.113.1"


# ── Auth HTTP endpoint: граничные статусы ─────────────────────────────────────

class TestAuthEndpointEdgeCases:

    @pytest.fixture(scope="class")
    def auth_client(self):
        from fastapi.testclient import TestClient
        from unittest.mock import patch, MagicMock, AsyncMock
        with (
            patch("app.services.data_service.startup_preload", AsyncMock()),
            patch("app.services.data_service.configure_cache", MagicMock()),
            patch("app.database.init_engine", return_value=None),
            patch("app.database.dispose_engine", return_value=None),
            patch("app.database.get_engine", return_value=None),
        ):
            from config import get_settings
            get_settings.cache_clear()
            from main import app
            with TestClient(app, raise_server_exceptions=False) as c:
                yield c

    def test_register_with_empty_username_returns_422(self, auth_client):
        r = auth_client.post("/api/auth/register", json={
            "username": "",
            "password": "validpassword",
        })
        assert r.status_code == 422

    def test_register_with_very_long_username_returns_422(self, auth_client):
        r = auth_client.post("/api/auth/register", json={
            "username": "a" * 51,
            "password": "validpassword",
        })
        assert r.status_code == 422

    def test_login_with_empty_fields_returns_422(self, auth_client):
        r = auth_client.post(
            "/api/auth/login",
            data={"username": "", "password": ""},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert r.status_code in (422, 401)

    def test_me_returns_401_without_token(self, auth_client):
        r = auth_client.get("/api/auth/me")
        assert r.status_code == 401

    def test_me_returns_401_with_garbage_token(self, auth_client):
        r = auth_client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer garbage.token.here"}
        )
        assert r.status_code == 401

    def test_level_patch_requires_valid_level_value(self, auth_client):
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel
        token = _create_token("user1", KnowledgeLevel.beginner)
        r = auth_client.patch(
            "/api/auth/level?level=superexpert",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 422
