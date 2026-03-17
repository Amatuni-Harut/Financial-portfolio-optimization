"""
test_config.py — Тесты конфигурации (config.py)

Покрывает: валидацию SECRET_KEY (длина, запрещённые значения),
           валидацию LOG_LEVEL, парсинг CORS_ORIGINS, Settings defaults.
"""
import os
import pytest
from pydantic import ValidationError


# ── SECRET_KEY validator ──────────────────────────────────────────────────────

class TestSecretKeyValidator:

    def _make_settings(self, secret_key, **kwargs):
        # Создаём Settings напрямую минуя .env файл
        from pydantic_settings import BaseSettings
        from config import Settings
        return Settings(
            secret_key=secret_key,
            db_url=kwargs.get("db_url", ""),
            cors_origins=kwargs.get("cors_origins", "http://localhost:8000"),
            log_level=kwargs.get("log_level", "INFO"),
        )

    def test_valid_32_char_key_accepted(self):
        key = "a" * 32
        s = self._make_settings(key)
        assert s.secret_key == key

    def test_valid_64_char_key_accepted(self):
        key = "x" * 64
        s = self._make_settings(key)
        assert s.secret_key == key

    def test_short_key_raises(self):
        with pytest.raises(ValidationError, match="32"):
            self._make_settings("short")

    def test_31_char_key_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("a" * 31)

    def test_forbidden_placeholder_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("secret")

    def test_forbidden_changeme_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("changeme")

    def test_forbidden_your_secret_key_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("your_secret_key")

    def test_forbidden_mysecretkey_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("mysecretkey")

    def test_empty_key_raises(self):
        with pytest.raises(ValidationError):
            self._make_settings("")


# ── LOG_LEVEL validator ───────────────────────────────────────────────────────

class TestLogLevelValidator:

    def _make(self, level):
        from config import Settings
        return Settings(
            secret_key="a" * 32,
            db_url="",
            cors_origins="http://localhost",
            log_level=level,
        )

    def test_info_accepted(self):
        assert self._make("INFO").log_level == "INFO"

    def test_debug_accepted(self):
        assert self._make("DEBUG").log_level == "DEBUG"

    def test_lowercase_normalized_to_upper(self):
        assert self._make("debug").log_level == "DEBUG"

    def test_warning_accepted(self):
        assert self._make("WARNING").log_level == "WARNING"

    def test_error_accepted(self):
        assert self._make("ERROR").log_level == "ERROR"

    def test_critical_accepted(self):
        assert self._make("CRITICAL").log_level == "CRITICAL"

    def test_invalid_level_raises(self):
        with pytest.raises(ValidationError):
            self._make("VERBOSE")

    def test_typo_raises(self):
        with pytest.raises(ValidationError):
            self._make("INFOO")


# ── cors_origins_list property ────────────────────────────────────────────────

class TestCorsOriginsParsing:

    def _make(self, cors):
        from config import Settings
        return Settings(secret_key="a" * 32, db_url="", cors_origins=cors)

    def test_single_origin(self):
        s = self._make("http://localhost:8000")
        assert s.cors_origins_list == ["http://localhost:8000"]

    def test_comma_separated(self):
        s = self._make("http://localhost:8000,https://example.com")
        assert "http://localhost:8000" in s.cors_origins_list
        assert "https://example.com"  in s.cors_origins_list

    def test_json_array_format(self):
        s = self._make('["http://localhost:8000","https://example.com"]')
        assert "http://localhost:8000" in s.cors_origins_list
        assert "https://example.com"  in s.cors_origins_list

    def test_spaces_stripped_from_csv(self):
        s = self._make("http://a.com , http://b.com")
        assert "http://a.com" in s.cors_origins_list
        assert "http://b.com" in s.cors_origins_list


# ── Settings defaults ─────────────────────────────────────────────────────────

class TestSettingsDefaults:

    @pytest.fixture
    def settings(self):
        import os
        from config import Settings
        # Temporarily remove LOG_LEVEL env so default kicks in
        old = os.environ.pop("LOG_LEVEL", None)
        try:
            return Settings(secret_key="a" * 32, db_url="")
        finally:
            if old is not None:
                os.environ["LOG_LEVEL"] = old

    def test_default_cache_ttl(self, settings):
        assert settings.cache_ttl_hours == 4

    def test_default_token_expire(self, settings):
        assert settings.access_token_expire_minutes == 60

    def test_default_rate_limit_auth(self, settings):
        assert settings.rate_limit_auth == 5

    def test_default_log_level(self, settings):
        assert settings.log_level == "INFO"
