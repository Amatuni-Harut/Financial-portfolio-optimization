"""
tests/e2e/conftest.py — алиас для обратной совместимости.
Реальные фикстуры живут в tests/conftest.py.
"""
from tests.conftest import (
    BASE_URL,
    TEST_USER,
    TEST_PASS,
    base_url,
    api,
    registered_user,
    auth_api,
    browser_context_args,
    page_anon,
    page_auth,
)

__all__ = [
    "BASE_URL", "TEST_USER", "TEST_PASS",
    "base_url", "api", "registered_user", "auth_api",
    "browser_context_args", "page_anon", "page_auth",
]
