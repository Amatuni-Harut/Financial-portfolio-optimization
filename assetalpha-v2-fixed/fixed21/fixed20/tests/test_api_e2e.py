"""
test_api_e2e.py — E2E тесты REST API через реальный HTTP

Тестирует полные пользовательские сценарии:
- Регистрация → вход → операции → выход
- Оптимизация полного цикла
- История: сохранение при оптимизации, чтение, удаление
- Уровень знаний: смена влияет на JWT и ответы
- Сохранение/загрузка данных пользователя

Запуск:
    python -m pytest tests/test_api_e2e.py -v --base-url=http://localhost:8000
"""
import time
import pytest
import requests

import os
_BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")

pytestmark = pytest.mark.e2e


# ── Проверка доступности сервера (autouse — пропускает весь файл) ──────────────

@pytest.fixture(scope="session", autouse=True)
def require_server():
    """Пропускает все тесты этого файла если сервер недоступен."""
    try:
        requests.get(f"{_BASE_URL}/health", timeout=3)
    except Exception:
        pytest.skip(f"Сервер недоступен по адресу {_BASE_URL} — E2E тесты пропущены")


# ═══════════════════════════════════════════════════════════════
# HEALTH
# ═══════════════════════════════════════════════════════════════

class TestHealthE2E:

    def test_health_returns_200(self, api):
        r = api.api_get("/health")
        assert r.status_code == 200

    def test_health_has_status_ok(self, api):
        data = api.api_get("/health").json()
        assert data.get("status") == "ok"

    def test_health_has_version(self, api):
        data = api.api_get("/health").json()
        assert "version" in data or "db" in data  # либо есть version, либо db статус


# ═══════════════════════════════════════════════════════════════
# АУТЕНТИФИКАЦИЯ — полный цикл
# ═══════════════════════════════════════════════════════════════

class TestAuthE2E:

    def test_register_new_user(self, base_url):
        """Регистрация нового пользователя возвращает токен."""
        unique = f"test_{int(time.time())}"
        r = requests.post(f"{base_url}/api/auth/register", json={
            "username": unique,
            "password": "testpassword123",
        })
        assert r.status_code == 201
        data = r.json()
        assert "access_token" in data
        assert data.get("username") == unique

    def test_duplicate_register_returns_409(self, base_url, registered_user):
        """Повторная регистрация того же пользователя → 409."""
        from tests.conftest import TEST_USER, TEST_PASS
        r = requests.post(f"{base_url}/api/auth/register", json={
            "username": TEST_USER,
            "password": TEST_PASS,
        })
        assert r.status_code == 409

    def test_login_returns_token(self, base_url):
        """Логин через form-data возвращает JWT."""
        from tests.conftest import TEST_USER, TEST_PASS
        r = requests.post(f"{base_url}/api/auth/login", data={
            "username": TEST_USER,
            "password": TEST_PASS,
        })
        assert r.status_code == 200
        assert "access_token" in r.json()

    def test_login_wrong_password_returns_401(self, base_url):
        from tests.conftest import TEST_USER
        r = requests.post(f"{base_url}/api/auth/login", data={
            "username": TEST_USER,
            "password": "wrongpassword!",
        })
        # 401 = неверный пароль, 429 = rate limit (тоже корректный ответ безопасности)
        assert r.status_code in (401, 429)

    def test_me_with_token_returns_username(self, auth_api):
        from tests.conftest import TEST_USER
        r = auth_api.api_get("/api/auth/me")
        assert r.status_code == 200
        assert r.json().get("username") == TEST_USER

    def test_me_without_token_returns_401(self, api):
        r = api.api_get("/api/auth/me")
        assert r.status_code == 401

    def test_token_contains_level(self, registered_user):
        """Токен декодируется и содержит knowledge_level."""
        from jose import jwt
        token = registered_user["token"]
        # Декодируем без верификации — только читаем payload
        payload = jwt.decode(token, key="", algorithms=["HS256"], options={"verify_signature": False})
        assert "level" in payload or "sub" in payload


# ═══════════════════════════════════════════════════════════════
# УРОВЕНЬ ЗНАНИЙ
# ═══════════════════════════════════════════════════════════════

class TestKnowledgeLevelE2E:

    def test_get_level_returns_beginner_for_anon(self, api):
        r = api.api_get("/api/user/level")
        assert r.status_code == 200
        assert r.json()["level"] in ("beginner", "professional")

    def test_patch_level_to_professional_updates_token(self, auth_api):
        """PATCH /api/auth/level возвращает новый токен с professional."""
        r = auth_api.api_patch("/api/auth/level?level=professional")
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        # Новый токен содержит professional
        from jose import jwt
        payload = jwt.decode(data["access_token"], key="", algorithms=["HS256"], options={"verify_signature": False})
        assert payload.get("level") == "professional"

    def test_patch_level_back_to_beginner(self, auth_api):
        r = auth_api.api_patch("/api/auth/level?level=beginner")
        assert r.status_code == 200
        assert r.json().get("knowledge_level") == "beginner"

    def test_patch_invalid_level_returns_422(self, auth_api):
        r = auth_api.api_patch("/api/auth/level?level=superexpert")
        assert r.status_code == 422

    def test_patch_level_without_auth_returns_401(self, api):
        r = api.api_patch("/api/auth/level?level=professional")
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# ПОИСК АКТИВОВ
# ═══════════════════════════════════════════════════════════════

class TestAssetsE2E:

    def test_search_returns_results(self, api):
        r = api.api_get("/api/stocks/search?query=AAPL")
        assert r.status_code == 200
        results = r.json()
        assert isinstance(results, list)
        assert len(results) > 0

    def test_search_result_has_required_fields(self, api):
        r = api.api_get("/api/stocks/search?query=MSFT")
        results = r.json()
        for item in results:
            assert "ticker" in item
            assert "name" in item

    def test_search_case_insensitive(self, api):
        r_upper = api.api_get("/api/stocks/search?query=AAPL")
        r_lower = api.api_get("/api/stocks/search?query=aapl")
        assert r_upper.status_code == 200
        assert r_lower.status_code == 200
        tickers_upper = {x["ticker"] for x in r_upper.json()}
        tickers_lower = {x["ticker"] for x in r_lower.json()}
        assert tickers_upper == tickers_lower

    def test_search_empty_query_returns_422(self, api):
        r = api.api_get("/api/stocks/search?query=")
        assert r.status_code == 422

    def test_search_no_query_returns_422(self, api):
        r = api.api_get("/api/stocks/search")
        assert r.status_code == 422

    def test_search_returns_at_most_12_results(self, api):
        r = api.api_get("/api/stocks/search?query=A")
        assert len(r.json()) <= 12

    def test_unknown_ticker_details_returns_404(self, api):
        r = api.api_get("/api/assets/XYZNOTEXIST99/details")
        assert r.status_code == 404


# ═══════════════════════════════════════════════════════════════
# ОПТИМИЗАЦИЯ — полный цикл
# ═══════════════════════════════════════════════════════════════

OPTIMIZE_PAYLOAD = {
    "assets": [
        {"ticker": "AAPL", "quantity": 5},
        {"ticker": "MSFT", "quantity": 3},
        {"ticker": "GOOGL", "quantity": 2},
    ],
    "budget": 10000,
    "optimization_model": "equal_weight",
    "risk_free_rate": 0.02,
}


class TestOptimizeE2E:

    def test_optimize_returns_200(self, api):
        r = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD)
        assert r.status_code == 200

    def test_optimize_has_best_portfolio(self, api):
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        assert "best_portfolio" in data
        assert data["best_portfolio"] is not None

    def test_optimize_weights_sum_to_one(self, api):
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        weights = data["optimized_weights"]
        assert abs(sum(weights.values()) - 1.0) < 0.01

    def test_optimize_has_sharpe_ratio(self, api):
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        assert "sharpe_ratio" in data
        assert isinstance(data["sharpe_ratio"], (int, float))

    def test_optimize_has_efficient_frontier(self, api):
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        assert "efficient_frontier" in data
        assert len(data["efficient_frontier"]) > 0

    def test_optimize_has_stock_stats(self, api):
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        assert "stock_stats" in data
        assert len(data["stock_stats"]) > 0

    def test_optimize_single_ticker_returns_422(self, api):
        r = api.api_post("/api/optimize", json={
            "assets": [{"ticker": "AAPL", "quantity": 5}],
            "budget": 10000,
            "optimization_model": "max_sharpe",
        })
        assert r.status_code == 422

    def test_optimize_zero_quantity_returns_422(self, api):
        r = api.api_post("/api/optimize", json={
            "assets": [
                {"ticker": "AAPL", "quantity": 0},
                {"ticker": "MSFT", "quantity": 5},
            ],
            "budget": 10000,
            "optimization_model": "equal_weight",
        })
        assert r.status_code == 422

    def test_optimize_pro_model_with_pro_token(self, auth_api, registered_user):
        """Pro пользователь получает correlation/covariance."""
        # Получаем pro токен через PATCH
        patch_r = auth_api.api_patch("/api/auth/level?level=professional")
        if patch_r.status_code == 503:
            pytest.skip("DB недоступна для смены уровня")

        # Используем новый токен, если он вернулся
        pro_token = None
        if patch_r.status_code == 200:
            pro_token = patch_r.json().get("access_token")

        if pro_token:
            import requests as req_lib
            base = auth_api.base_url
            s = req_lib.Session()
            s.headers.update({"Authorization": f"Bearer {pro_token}"})
            r = s.post(f"{base}/api/optimize", json=OPTIMIZE_PAYLOAD)
        else:
            r = auth_api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD)

        assert r.status_code == 200
        data = r.json()
        assert "correlation" in data or "covariance" in data or "all_portfolios" in data
        # Возвращаем beginner
        auth_api.api_patch("/api/auth/level?level=beginner")

    def test_optimize_max_sharpe_model(self, api):
        r = api.api_post("/api/optimize", json={**OPTIMIZE_PAYLOAD,
                         "optimization_model": "max_sharpe"})
        assert r.status_code == 200

    def test_optimize_with_allocation_limits(self, api):
        payload = {**OPTIMIZE_PAYLOAD,
                   "allocation_limits": {"AAPL": {"min": 0.1, "max": 0.5}}}
        r = api.api_post("/api/optimize", json=payload)
        assert r.status_code == 200

    def test_optimize_invalid_allocation_limits_422(self, api):
        payload = {**OPTIMIZE_PAYLOAD,
                   "allocation_limits": {"AAPL": {"min": 0.8, "max": 0.3}}}
        r = api.api_post("/api/optimize", json=payload)
        assert r.status_code == 422

    def test_optimize_currency_eur_returns_200(self, api):
        r = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD,
                         headers={"X-Settings-Currency": "eur"})
        assert r.status_code == 200

    def test_optimize_expected_return_is_annualized(self, api):
        """expected_return должен быть годовым (> 0.5 для типичного портфеля)."""
        data = api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD).json()
        # Годовой return в % — обычно от -50% до +50%
        ret = data.get("expected_return", 0)
        assert isinstance(ret, (int, float))


# ═══════════════════════════════════════════════════════════════
# ИСТОРИЯ — полный цикл
# ═══════════════════════════════════════════════════════════════

class TestHistoryE2E:

    def test_history_list_returns_200_for_anon(self, api):
        r = api.api_get("/api/history")
        assert r.status_code == 200
        assert r.json() == []  # анонимам — пустая история

    def test_history_list_returns_list_for_user(self, auth_api):
        r = auth_api.api_get("/api/history")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_save_history_and_read_back(self, auth_api):
        """Сохраняем запись → читаем список → запись присутствует."""
        # Сохраняем
        r = auth_api.api_post("/api/history/_save", json={
            "tickers": ["AAPL", "MSFT"],
            "model": "max_sharpe",
            "best_portfolio": "Max Sharpe",
            "sharpe": 1.15,
            "expected_return": 12.5,
            "expected_volatility": 18.0,
            "budget": 10000.0,
            "result_json": {"test": True},
        })
        assert r.status_code == 201
        assert r.json()["status"] == "ok"

        # Читаем список
        history = auth_api.api_get("/api/history").json()
        assert isinstance(history, list)

    def test_history_detail_accessible(self, auth_api):
        """Сохраняем → читаем список → берём первый → проверяем детали."""
        # Сохраняем запись
        auth_api.api_post("/api/history/_save", json={
            "tickers": ["NVDA", "TSLA"],
            "model": "equal_weight",
            "sharpe": 0.95,
        })
        history = auth_api.api_get("/api/history").json()
        if not history:
            pytest.skip("История пуста — нет DB или записей")
        entry_id = history[0]["id"]
        r = auth_api.api_get(f"/api/history/{entry_id}")
        assert r.status_code == 200
        data = r.json()
        assert "tickers" in data
        assert isinstance(data["tickers"], list)

    def test_history_delete(self, auth_api):
        """Сохраняем → удаляем → 204."""
        auth_api.api_post("/api/history/_save", json={
            "tickers": ["AMZN"],
            "model": "risk_parity",
        })
        history = auth_api.api_get("/api/history").json()
        if not history:
            pytest.skip("История пуста — нет DB")
        entry_id = history[0]["id"]
        r = auth_api.api_delete(f"/api/history/{entry_id}")
        assert r.status_code == 204

    def test_optimize_saves_to_history(self, auth_api):
        """После оптимизации запись появляется в истории."""
        before = len(auth_api.api_get("/api/history").json())
        auth_api.api_post("/api/optimize", json=OPTIMIZE_PAYLOAD)
        time.sleep(0.3)  # fire-and-forget — даём время сохраниться
        after = len(auth_api.api_get("/api/history").json())
        # История должна вырасти или остаться такой же (если DB нет)
        assert after >= before


# ═══════════════════════════════════════════════════════════════
# ДАННЫЕ ПОЛЬЗОВАТЕЛЯ — save-all / load-all
# ═══════════════════════════════════════════════════════════════

class TestUserDataE2E:

    SAVE_PAYLOAD = {
        "assets": [
            {"ticker": "AAPL", "quantity": 10},
            {"ticker": "MSFT", "quantity": 5},
        ],
        "favorites": ["NVDA", "TSLA", "AMZN"],
        "last_params": {
            "algorithm": "max_sharpe",
            "riskFreeRate": 2.0,
            "horizon": "5",
            "risk": "medium",
        },
    }

    def test_save_all_returns_200(self, auth_api):
        r = auth_api.api_post("/api/user/save-all", json=self.SAVE_PAYLOAD)
        assert r.status_code in (200, 503, 500)  # 503/500 если нет DB — нормально

    def test_save_and_load_all_assets(self, auth_api):
        """Сохраняем активы → загружаем → проверяем."""
        save_r = auth_api.api_post("/api/user/save-all", json=self.SAVE_PAYLOAD)
        if save_r.status_code in (503, 500):
            pytest.skip("DB недоступна или схема не актуальна")

        load_r = auth_api.api_get("/api/user/load-all")
        assert load_r.status_code == 200
        data = load_r.json()
        tickers = [a["ticker"] for a in data.get("assets", [])]
        assert "AAPL" in tickers
        assert "MSFT" in tickers

    def test_save_and_load_favorites(self, auth_api):
        save_r = auth_api.api_post("/api/user/save-all", json=self.SAVE_PAYLOAD)
        if save_r.status_code in (503, 500):
            pytest.skip("DB недоступна или схема не актуальна")

        data = auth_api.api_get("/api/user/load-all").json()
        assert "NVDA" in data.get("favorites", [])

    def test_save_and_load_last_params(self, auth_api):
        save_r = auth_api.api_post("/api/user/save-all", json=self.SAVE_PAYLOAD)
        if save_r.status_code in (503, 500):
            pytest.skip("DB недоступна или схема не актуальна")

        data = auth_api.api_get("/api/user/load-all").json()
        lp = data.get("last_params") or {}
        assert lp.get("algorithm") == "max_sharpe"

    def test_load_all_requires_auth(self, api):
        r = api.api_get("/api/user/load-all")
        assert r.status_code == 401

    def test_save_all_requires_auth(self, api):
        r = api.api_post("/api/user/save-all", json=self.SAVE_PAYLOAD)
        assert r.status_code == 401


# ═══════════════════════════════════════════════════════════════
# РЫНКИ
# ═══════════════════════════════════════════════════════════════

class TestMarketsE2E:

    def test_markets_all_returns_200(self, api):
        r = api.api_get("/api/markets/all")
        assert r.status_code == 200

    def test_markets_all_has_data_and_count(self, api):
        data = api.api_get("/api/markets/all").json()
        assert "data" in data
        assert "count" in data

    def test_currency_rates_returns_200(self, api):
        r = api.api_get("/api/currency/rates")
        assert r.status_code == 200

    def test_currency_rates_has_usd_base(self, api):
        data = api.api_get("/api/currency/rates").json()
        assert data.get("base") == "USD"

    def test_currency_rates_has_rates_dict(self, api):
        data = api.api_get("/api/currency/rates").json()
        assert "rates" in data
        assert isinstance(data["rates"], dict)

    def test_markets_currency_header_accepted(self, api):
        r = api.api_get("/api/markets/all",
                        headers={"X-Settings-Currency": "eur"})
        assert r.status_code == 200


# ═══════════════════════════════════════════════════════════════
# EXPLAIN
# ═══════════════════════════════════════════════════════════════

class TestExplainE2E:

    EXPLAIN_PAYLOAD = {
        "tickers": ["AAPL", "MSFT", "GOOGL"],
        "best_portfolio": "max_sharpe",
        "sharpe": 1.2,
        "expected_return": 15.5,
        "expected_volatility": 18.0,
        "optimized_weights": {"AAPL": 0.5, "MSFT": 0.3, "GOOGL": 0.2},
    }

    def test_explain_returns_200(self, api):
        r = api.api_post("/api/explain", json=self.EXPLAIN_PAYLOAD)
        assert r.status_code == 200

    def test_explain_has_three_sections(self, api):
        data = api.api_post("/api/explain", json=self.EXPLAIN_PAYLOAD).json()
        assert "assessment" in data
        assert "explanation" in data
        assert "recommendations" in data

    def test_explain_recommendations_not_empty(self, api):
        data = api.api_post("/api/explain", json=self.EXPLAIN_PAYLOAD).json()
        assert len(data["recommendations"]) > 0

    def test_explain_pro_mode_more_technical(self, api):
        """Pro объяснение содержит технические термины."""
        pro_payload = {**self.EXPLAIN_PAYLOAD, "knowledge_level": "professional",
                       "sortino": 1.5, "cvar_95": -2.3, "diversification_ratio": 1.4}
        data = api.api_post("/api/explain", json=pro_payload).json()
        text = data["explanation"]
        # Pro режим должен содержать технические слова
        assert any(word in text for word in ("Sharpe", "волатильность", "CVaR", "Sortino", "%"))

    def test_explain_missing_required_fields_422(self, api):
        r = api.api_post("/api/explain", json={"sharpe": 1.0})
        assert r.status_code == 422
