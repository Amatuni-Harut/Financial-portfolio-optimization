"""
conftest.py — Фикстуры для всех тестов AssetAlpha (unit + E2E + Playwright)

Переменные окружения:
    BASE_URL   — адрес запущенного сервера (default: http://localhost:8000)
    TEST_USER  — имя тестового пользователя (default: e2e_test_user)
    TEST_PASS  — пароль тестового пользователя (default: e2epassword123)
"""
import os
import time
import pytest
import requests
from unittest.mock import patch, AsyncMock, MagicMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

BASE_URL  = os.environ.get("BASE_URL",  "http://localhost:8000")
TEST_USER = os.environ.get("TEST_USER", "e2e_test_user")
TEST_PASS = os.environ.get("TEST_PASS", "e2epassword123")


# ── FastAPI TestClient (для unit/integration тестов без живого сервера) ────────

@pytest.fixture(scope="module")
def client():
    """
    FastAPI TestClient с замоканными БД и data_service.
    Используется всеми unit-тестами (test_auth, test_health, test_history и т.д.).
    scope=module: один клиент на файл тестов — быстро, изолировано.
    """
    import pandas as pd
    import numpy as np

    tickers = ["AAPL", "MSFT", "GOOGL"]
    n = 36
    np.random.seed(42)
    data = np.random.randn(n, len(tickers)) * 0.04 + 0.01
    idx = pd.period_range("2021-01", periods=n, freq="M")
    fake_returns = pd.DataFrame(data, index=idx, columns=tickers)
    fake_prices  = {"AAPL": 150.0, "MSFT": 300.0, "GOOGL": 2800.0}

    # Фейковый DataFrame для load_ticker (нужен test_assets.py)
    dates  = pd.date_range("2022-01-01", periods=60, freq="ME")
    prices = np.linspace(140, 175, 60)
    fake_ticker_df = pd.DataFrame({"Date": dates, "Close": prices})

    # Фейковые детали актива (нужны test_assets.py TestAssetDetails)
    fake_asset_details = {
        "ticker":      "AAPL",
        "name":        "Apple Inc.",
        "price":       "$150.00",
        "priceRaw":    150.0,
        "change":      "+1.25%",
        "max_price":   "$175.00",
        "mean_return": "1.50%/мес",
        "risk":        "4.20%",
        "sharpe":      1.42,
        "history":     [{"date": "2024-01", "price": 150.0}],
        "asset_type":  "stock",
    }

    def fake_get_asset_details(ticker: str):
        ticker = ticker.upper()
        from app.constants import ALL_TICKERS
        if ticker not in ALL_TICKERS and ticker not in ("AAPL", "MSFT", "GOOGL"):
            raise ValueError(f"Тикер {ticker} не найден")
        return {
            **fake_asset_details,
            "ticker": ticker,
            "name":   ALL_TICKERS.get(ticker, (ticker, ""))[0] if hasattr(ALL_TICKERS, "get") else ticker,
        }

    with (
        patch("app.services.data_service.startup_preload",  AsyncMock()),
        patch("app.services.data_service.configure_cache",  MagicMock()),
        patch("app.services.data_service.build_returns_and_prices",
              return_value=(fake_returns, fake_prices, tickers)),
        patch("app.services.data_service.load_ticker",
              return_value=fake_ticker_df),
        patch("app.services.data_service.get_asset_details",
              side_effect=fake_get_asset_details),
        patch("app.database.init_engine",    return_value=None),
        patch("app.database.dispose_engine", return_value=None),
        patch("app.database.get_engine",     return_value=None),
    ):
        from config import get_settings
        get_settings.cache_clear()
        from main import app
        from fastapi.testclient import TestClient
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


@pytest.fixture
def auth_headers():
    """
    Возвращает заголовки с Bearer-токеном для unit-тестов.
    Username 'testuser' совпадает с mock-данными в test_history.py и test_user_router.py.
    """
    from app.routers.auth import _create_token
    from app.models import KnowledgeLevel

    token = _create_token("testuser", KnowledgeLevel.beginner)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def mock_db(client):
    """
    Общая фикстура mock_db для тестов аутентификации.
    Патчит _get_user и get_engine, эмулируя in-memory хранилище пользователей.
    Используется в test_auth.py, test_auth_extended.py и других.
    """
    users_store: dict = {}

    def fake_get_user(username):
        return users_store.get(username)

    def fake_execute(sql, params=None):
        if params and "u" in params and "h" in params:
            username = params["u"]
            users_store[username] = {
                "username":        params["u"],
                "email":           params.get("e"),
                "hashed_password": params["h"],
                "knowledge_level": "beginner",
                "created_at":      "2024-01-01 00:00:00",
            }
        mock_result = MagicMock()
        mock_result.fetchone.return_value = None
        return mock_result

    mock_conn = MagicMock()
    mock_conn.__enter__ = lambda s: mock_conn
    mock_conn.__exit__  = MagicMock(return_value=False)
    mock_conn.execute   = MagicMock(side_effect=fake_execute)
    mock_conn.commit    = MagicMock()

    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_conn

    with (
        patch("app.routers.auth._get_user",        side_effect=fake_get_user),
        patch("app.routers.auth.get_engine",        return_value=mock_engine),
        patch("app.routers.auth._check_rate_limit", return_value=None),
    ):
        yield users_store


# ── REST сессия ────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


def _check_server_available(url: str) -> bool:
    """Проверяет доступность сервера без исключений."""
    try:
        requests.get(f"{url}/health", timeout=3)
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def api(base_url):
    """requests.Session с базовым URL. Не хранит токен — для анонимных запросов.
    Пропускает все E2E тесты если сервер недоступен.
    """
    if not _check_server_available(base_url):
        pytest.skip(f"Сервер недоступен по адресу {base_url} — E2E тесты пропущены")

    s = requests.Session()
    s.base_url = base_url
    def get(path, **kw):    return s.get(base_url + path, **kw)
    def post(path, **kw):   return s.post(base_url + path, **kw)
    def patch(path, **kw):  return s.patch(base_url + path, **kw)
    def delete(path, **kw): return s.delete(base_url + path, **kw)
    s.api_get    = get
    s.api_post   = post
    s.api_patch  = patch
    s.api_delete = delete
    return s


@pytest.fixture(scope="session")
def registered_user(base_url):
    """Регистрирует тестового пользователя и возвращает токен.
    При 429 (rate limit) — ждёт и повторяет попытку.
    Пропускает если сервер недоступен.
    """
    if not _check_server_available(base_url):
        pytest.skip(f"Сервер недоступен по адресу {base_url} — E2E тесты пропущены")

    r = requests.post(f"{base_url}/api/auth/register", json={
        "username": TEST_USER,
        "password": TEST_PASS,
    })
    if r.status_code not in (201, 409):
        r.raise_for_status()

    # Логин с retry при rate limit 429
    for attempt in range(5):
        r = requests.post(f"{base_url}/api/auth/login", data={
            "username": TEST_USER,
            "password": TEST_PASS,
        })
        if r.status_code == 200:
            break
        if r.status_code == 429:
            # Ждём секунду дольше чем требует сервер
            retry_after = int(r.headers.get("Retry-After", 10)) + 1
            time.sleep(retry_after)
        else:
            break

    assert r.status_code == 200, f"Login failed after retries: {r.text}"
    data = r.json()
    return {
        "token":    data["access_token"],
        "username": data.get("username", TEST_USER),
        "level":    data.get("knowledge_level", "beginner"),
    }


@pytest.fixture(scope="session")
def auth_api(base_url, registered_user):
    """requests.Session с Bearer-токеном авторизованного пользователя."""
    s = requests.Session()
    token = registered_user["token"]
    s.base_url = base_url
    s.headers.update({"Authorization": f"Bearer {token}"})

    def get(path, **kw):    return s.get(base_url + path, **kw)
    def post(path, **kw):   return s.post(base_url + path, **kw)
    def patch(path, **kw):  return s.patch(base_url + path, **kw)
    def delete(path, **kw): return s.delete(base_url + path, **kw)
    s.api_get    = get
    s.api_post   = post
    s.api_patch  = patch
    s.api_delete = delete
    return s


# ── Playwright browser ─────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def browser_context_args():
    return {
        "viewport":           {"width": 1280, "height": 800},
        "ignore_https_errors": True,
        "locale":             "ru-RU",
    }


@pytest.fixture
def page_anon(page, base_url):
    """Playwright page без авторизации."""
    page.goto(f"{base_url}/login.html")
    page.wait_for_load_state("domcontentloaded")
    return page


@pytest.fixture
def page_auth(page, base_url, registered_user):
    """Playwright page с авторизацией через localStorage.
    Ждёт появления ключевых элементов дашборда после загрузки JS.
    """
    page.goto(f"{base_url}/login.html")
    page.wait_for_load_state("domcontentloaded")
    page.evaluate("""
        ({ token, username, level }) => {
            localStorage.setItem('auth_token', token);
            localStorage.setItem('auth_username', username);
            localStorage.setItem('auth_level', level);
        }
    """, registered_user)
    page.goto(f"{base_url}/")
    page.wait_for_load_state("networkidle")
    # Ждём появления хотя бы одного ключевого элемента дашборда
    try:
        page.wait_for_selector("#optimizeBtn, #searchInput, #sidebar", timeout=10000)
    except Exception:
        pass  # тесты сами проверят видимость
    return page
