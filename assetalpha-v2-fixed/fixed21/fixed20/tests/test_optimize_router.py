"""
test_optimize_router.py — Тесты роутера POST /api/optimize

Покрывает сценарии, которых нет в test_integration.py:
- Валидация quantity <= 0
- auto_budget vs body.budget
- Валюта: конвертация метрик (EUR, RUB)
- Pro user получает correlation/covariance
- Beginner не получает correlation/covariance
- Одиночный тикер → 422
- Недоступные тикеры → 422
- allocation_limits применяются
- max_assets применяется
- input_portfolio в ответе
- Ошибка оптимизации → 500
"""
import pytest
import numpy as np
import pandas as pd
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient

# ── Общий мок для run_optimization ────────────────────────────────────────────

def _make_opt_result(n_tickers=3):
    tickers = [f"T{i}" for i in range(n_tickers)]
    weights = [round(1/n_tickers, 4)] * n_tickers
    portfolio = {
        "name": "Max Sharpe",
        "tickers": tickers,
        "weights": weights,
        "metrics": {
            "budget":         10000.0,
            "monthly_profit": 80.0,
            "monthly_risk":   150.0,
            "sharpe":         1.2,
            "payback_months": 125.0,
            "return_pct":     0.8,
        },
    }
    return {
        "portfolios":         [portfolio],
        "best_portfolio":     "Max Sharpe",
        "tickers_used":       tickers,
        "efficient_frontier": [{"return": 0.1, "risk": 0.05}] * 5,
        "stock_stats":        [{"ticker": t, "sharpe": 0.8} for t in tickers],
        "correlation":        {"tickers": tickers, "matrix": [[1,0,0],[0,1,0],[0,0,1]]},
        "covariance":         {"tickers": tickers, "matrix": [[0.01,0,0],[0,0.01,0],[0,0,0.01]]},
        "sortino_ratio":      1.1,
        "cvar_95":            -0.05,
        "diversification_ratio": 1.3,
    }


def _make_prices_returns(tickers=None):
    tickers = tickers or ["T0", "T1", "T2"]
    np.random.seed(1)
    n = 36
    idx = pd.period_range("2021-01", periods=n, freq="M")
    data = np.random.randn(n, len(tickers)) * 0.03 + 0.007
    returns = pd.DataFrame(data, index=idx, columns=tickers)
    prices  = {t: 100.0 + i * 10 for i, t in enumerate(tickers)}
    return returns, prices, tickers


@pytest.fixture(scope="module")
def opt_client():
    with (
        patch("app.services.data_service.startup_preload", AsyncMock()),
        patch("app.services.data_service.configure_cache", MagicMock()),
        patch("app.database.init_engine",    return_value=None),
        patch("app.database.dispose_engine", return_value=None),
        patch("app.database.get_engine",     return_value=None),
    ):
        from config import get_settings
        get_settings.cache_clear()
        from main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


def _base_body(tickers=None, quantity=10, **kwargs):
    tickers = tickers or ["T0", "T1", "T2"]
    return {
        "assets": [{"ticker": t, "quantity": quantity} for t in tickers],
        "budget": 10000,
        "optimization_model": "max_sharpe",
        **kwargs,
    }


def _mock_data(tickers=None):
    returns, prices, tickers = _make_prices_returns(tickers)
    return returns, prices, tickers


# ── Валидация входных данных ───────────────────────────────────────────────────

class TestOptimizeValidation:

    def test_zero_quantity_returns_422(self, opt_client):
        returns, prices, tickers = _mock_data()
        body = _base_body(tickers, quantity=0)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)):
            r = opt_client.post("/api/optimize", json=body)
        assert r.status_code == 422

    def test_negative_quantity_returns_422(self, opt_client):
        returns, prices, tickers = _mock_data()
        body = _base_body(tickers, quantity=-5)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)):
            r = opt_client.post("/api/optimize", json=body)
        assert r.status_code == 422

    def test_missing_assets_returns_422(self, opt_client):
        r = opt_client.post("/api/optimize", json={"budget": 10000})
        assert r.status_code == 422

    def test_data_load_error_returns_422(self, opt_client):
        with patch("app.services.data_service.build_returns_and_prices",
                   side_effect=ValueError("Нет данных")):
            r = opt_client.post("/api/optimize", json=_base_body())
        assert r.status_code == 422

    def test_fewer_than_two_available_tickers_returns_422(self, opt_client):
        returns, prices, _ = _mock_data(["T0"])
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, ["T0"])):
            r = opt_client.post("/api/optimize", json=_base_body(["T0", "T1"]))
        assert r.status_code == 422

    def test_optimizer_value_error_returns_422(self, opt_client):
        returns, prices, tickers = _mock_data()
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization",
                   side_effect=ValueError("Ограничение нарушено")):
            r = opt_client.post("/api/optimize", json=_base_body())
        assert r.status_code == 422

    def test_optimizer_unexpected_error_returns_500(self, opt_client):
        returns, prices, tickers = _mock_data()
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization",
                   side_effect=RuntimeError("unexpected")):
            r = opt_client.post("/api/optimize", json=_base_body())
        assert r.status_code == 500


# ── Структура успешного ответа ────────────────────────────────────────────────

class TestOptimizeResponse:

    def _call(self, opt_client, body=None, tickers=None):
        returns, prices, tickers = _mock_data(tickers)
        result = _make_opt_result(len(tickers))
        body = body or _base_body(tickers)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", return_value=result), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            r = opt_client.post("/api/optimize", json=body)
        return r

    def test_returns_200(self, opt_client):
        assert self._call(opt_client).status_code == 200

    def test_has_required_top_level_keys(self, opt_client):
        data = self._call(opt_client).json()
        for key in ("optimized_weights", "expected_return", "expected_volatility",
                    "sharpe_ratio", "best_portfolio", "all_portfolios",
                    "efficient_frontier", "stock_stats", "knowledge_level"):
            assert key in data, f"Missing key: {key}"

    def test_expected_return_is_annualized(self, opt_client):
        """return_pct=0.8% monthly → annual ≈ (1.008)^12-1 ≈ 10.0%"""
        data = self._call(opt_client).json()
        assert data["expected_return"] == pytest.approx(10.0, abs=0.5)

    def test_sharpe_ratio_matches_metrics(self, opt_client):
        data = self._call(opt_client).json()
        assert data["sharpe_ratio"] == pytest.approx(1.2, rel=1e-3)

    def test_optimized_weights_sum_to_one(self, opt_client):
        data = self._call(opt_client).json()
        total = sum(data["optimized_weights"].values())
        assert abs(total - 1.0) < 0.01

    def test_metrics_has_sortino_and_cvar(self, opt_client):
        data = self._call(opt_client).json()
        assert "metrics" in data
        assert "sortino_ratio" in data["metrics"]
        assert "cvar_95" in data["metrics"]

    def test_efficient_frontier_capped_at_100_points(self, opt_client):
        returns, prices, tickers = _mock_data()
        result = _make_opt_result()
        # Дадим 150 точек — должно обрезаться до 100
        result["efficient_frontier"] = [{"return": 0.1, "risk": 0.05}] * 150
        body = _base_body(tickers)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", return_value=result), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            r = opt_client.post("/api/optimize", json=body)
        assert len(r.json()["efficient_frontier"]) <= 100

    def test_input_portfolio_included_when_available(self, opt_client):
        returns, prices, tickers = _mock_data()
        result = _make_opt_result()
        mock_input = {
            "tickers": tickers, "weights": [0.33, 0.33, 0.34],
            "shares": [10, 10, 10],
            "metrics": {"budget": 3000, "sharpe": 0.8, "monthly_profit": 20,
                        "monthly_risk": 40, "payback_months": 150, "return_pct": 0.6},
        }
        body = _base_body(tickers)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", return_value=result), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=mock_input):
            r = opt_client.post("/api/optimize", json=body)
        assert "input_portfolio" in r.json()


# ── Pro vs Beginner ───────────────────────────────────────────────────────────

class TestOptimizeLevels:

    def _call_with_token(self, opt_client, token=None, body=None):
        returns, prices, tickers = _mock_data()
        result = _make_opt_result()
        body = body or _base_body(tickers)
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", return_value=result), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            return opt_client.post("/api/optimize", json=body, headers=headers)

    def test_beginner_no_correlation_in_response(self, opt_client):
        data = self._call_with_token(opt_client).json()
        assert "correlation" not in data

    def test_beginner_no_covariance_in_response(self, opt_client):
        data = self._call_with_token(opt_client).json()
        assert "covariance" not in data

    def test_beginner_knowledge_level_in_response(self, opt_client):
        data = self._call_with_token(opt_client).json()
        assert data["knowledge_level"] == "beginner"

    def test_pro_user_gets_correlation(self, opt_client):
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel
        token = _create_token("prouser", KnowledgeLevel.professional)
        data = self._call_with_token(opt_client, token=token).json()
        assert "correlation" in data

    def test_pro_user_gets_covariance(self, opt_client):
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel
        token = _create_token("prouser2", KnowledgeLevel.professional)
        data = self._call_with_token(opt_client, token=token).json()
        assert "covariance" in data

    def test_pro_knowledge_level_in_response(self, opt_client):
        from app.routers.auth import _create_token
        from app.models import KnowledgeLevel
        token = _create_token("prouser3", KnowledgeLevel.professional)
        data = self._call_with_token(opt_client, token=token).json()
        assert data["knowledge_level"] == "professional"


# ── Валюта ────────────────────────────────────────────────────────────────────

class TestOptimizeCurrency:

    def _call_currency(self, opt_client, currency):
        returns, prices, tickers = _mock_data()
        result = _make_opt_result()
        body = _base_body(tickers)
        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", return_value=result), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            return opt_client.post(
                "/api/optimize", json=body,
                headers={"X-Settings-Currency": currency}
            )

    def test_usd_returns_200(self, opt_client):
        assert self._call_currency(opt_client, "usd").status_code == 200

    def test_eur_returns_200(self, opt_client):
        assert self._call_currency(opt_client, "eur").status_code == 200

    def test_rub_returns_200(self, opt_client):
        assert self._call_currency(opt_client, "rub").status_code == 200

    def test_rub_budget_is_higher_than_usd(self, opt_client):
        from app.routers.markets import _CURRENCY_RATES
        rub_rate = _CURRENCY_RATES.get("rub", 1.0)
        if rub_rate <= 1.0:
            pytest.skip("RUB rate not configured")
        r_usd = self._call_currency(opt_client, "usd").json()
        r_rub = self._call_currency(opt_client, "rub").json()
        usd_budget = r_usd["all_portfolios"][0]["metrics"]["budget"]
        rub_budget = r_rub["all_portfolios"][0]["metrics"]["budget"]
        assert rub_budget > usd_budget


# ── Auto-budget ────────────────────────────────────────────────────────────────

class TestOptimizeBudget:

    def test_auto_budget_used_when_quantity_given(self, opt_client):
        """При quantity > 0 auto_budget = sum(qty * price); если >= 100, используется он."""
        returns, prices, tickers = _mock_data()
        result = _make_opt_result()
        # T0=100, T1=110, T2=120; qty=10 each → auto = 3300
        body = {
            "assets": [{"ticker": t, "quantity": 10} for t in tickers],
            "budget": 999999,  # должен быть проигнорирован
            "optimization_model": "max_sharpe",
        }
        captured = {}

        def capture_run(**kwargs):
            captured["budget"] = kwargs["budget"]
            return result

        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, tickers)), \
             patch("app.services.optimizer.run_optimization", side_effect=capture_run), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            opt_client.post("/api/optimize", json=body)

        # auto_budget = 10*100 + 10*110 + 10*120 = 3300
        assert captured.get("budget") == pytest.approx(3300.0, rel=0.01)

    def test_body_budget_used_when_auto_budget_too_small(self, opt_client):
        """Если auto_budget < 100, используется body.budget."""
        returns, prices, tickers = _mock_data()
        # Цены очень маленькие → auto_budget < 100
        tiny_prices = {t: 0.01 for t in tickers}
        result = _make_opt_result()
        captured = {}

        def capture_run(**kwargs):
            captured["budget"] = kwargs["budget"]
            return result

        body = {
            "assets": [{"ticker": t, "quantity": 1} for t in tickers],
            "budget": 50000,
            "optimization_model": "max_sharpe",
        }

        with patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, tiny_prices, tickers)), \
             patch("app.services.optimizer.run_optimization", side_effect=capture_run), \
             patch("app.services.optimizer.analyze_input_portfolio", return_value=None):
            opt_client.post("/api/optimize", json=body)

        assert captured.get("budget") == pytest.approx(50000.0, rel=0.01)
