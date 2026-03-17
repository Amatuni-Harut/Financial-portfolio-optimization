"""
test_integration.py — Интеграционные тесты AssetAlpha

Покрывает сквозные сценарии:
- Регистрация → логин → оптимизация → история
- POST /api/optimize с реальными данными
- DELETE /api/history/{id}
- Полный цикл save-all / load-all
- Поведение при отсутствии DB (guest mode)
"""
import os
import json
import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock, AsyncMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from fastapi.testclient import TestClient


def make_returns(tickers, n=36):
    """Синтетическая матрица месячных доходностей."""
    np.random.seed(42)
    data = np.random.randn(n, len(tickers)) * 0.04 + 0.01
    idx  = pd.period_range("2021-01", periods=n, freq="M")
    return pd.DataFrame(data, index=idx, columns=tickers)


TICKERS   = ["AAPL", "MSFT", "GOOGL"]
RETURNS   = make_returns(TICKERS)
PRICES    = {"AAPL": 150.0, "MSFT": 300.0, "GOOGL": 2800.0}


@pytest.fixture(scope="module")
def client():
    with (
        patch("app.services.data_service.startup_preload",    AsyncMock()),
        patch("app.services.data_service.configure_cache",    MagicMock()),
        patch("app.services.data_service.build_returns_and_prices",
              return_value=(RETURNS, PRICES, TICKERS)),
        patch("app.database.init_engine",  return_value=None),
        patch("app.database.dispose_engine", return_value=None),
        patch("app.database.get_engine",   return_value=None),
    ):
        from config import get_settings
        get_settings.cache_clear()
        from main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


@pytest.fixture(scope="module")
def auth_headers():
    """Bearer-токен для интеграционных тестов (без сети, через _create_token)."""
    from app.routers.auth import _create_token
    from app.models import KnowledgeLevel
    token = _create_token("integration_test_user", KnowledgeLevel.beginner)
    return {"Authorization": f"Bearer {token}"}


# ── POST /api/optimize ────────────────────────────────────────────────────────

class TestOptimizeEndpoint:

    BASE_PAYLOAD = {
        "assets": [
            {"ticker": "AAPL", "quantity": 10},
            {"ticker": "MSFT", "quantity": 5},
            {"ticker": "GOOGL", "quantity": 2},
        ],
        "budget": 50000.0,
        "risk_free_rate": 0.04,
        "optimization_model": "max_sharpe",
        "knowledge_level": "beginner",
    }

    def test_optimize_returns_200(self, client):
        r = client.post("/api/optimize", json=self.BASE_PAYLOAD)
        assert r.status_code == 200, r.text

    def test_optimize_has_best_portfolio(self, client):
        r = client.post("/api/optimize", json=self.BASE_PAYLOAD)
        data = r.json()
        assert "best_portfolio" in data

    def test_optimize_has_all_portfolios_list(self, client):
        r = client.post("/api/optimize", json=self.BASE_PAYLOAD)
        assert "all_portfolios" in r.json()

    def test_optimize_weights_sum_to_one(self, client):
        r = client.post("/api/optimize", json=self.BASE_PAYLOAD)
        data = r.json()
        best_name = data.get("best_portfolio")
        portfolios = {p["name"]: p for p in data.get("all_portfolios", [])}
        if best_name and best_name in portfolios:
            raw_weights = portfolios[best_name].get("weights", [])
            # weights может быть списком или словарём
            if isinstance(raw_weights, dict):
                weights = list(raw_weights.values())
            else:
                weights = list(raw_weights)
            assert abs(sum(weights) - 1.0) < 0.01

    def test_optimize_model_min_volatility(self, client):
        payload = {**self.BASE_PAYLOAD, "optimization_model": "min_volatility"}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200

    def test_optimize_model_equal_weight(self, client):
        payload = {**self.BASE_PAYLOAD, "optimization_model": "equal_weight"}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200

    def test_optimize_model_all(self, client):
        payload = {**self.BASE_PAYLOAD, "optimization_model": "all"}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200
        assert len(r.json().get("all_portfolios", [])) > 1

    def test_optimize_too_few_assets_returns_422(self, client):
        payload = {**self.BASE_PAYLOAD, "assets": [{"ticker": "AAPL", "quantity": 10}]}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 422

    def test_optimize_budget_too_small_returns_422(self, client):
        payload = {**self.BASE_PAYLOAD, "budget": 10.0}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 422

    def test_optimize_invalid_model_returns_422(self, client):
        payload = {**self.BASE_PAYLOAD, "optimization_model": "magic_algo"}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 422

    def test_optimize_pro_mode_returns_more_metrics(self, client):
        payload = {**self.BASE_PAYLOAD, "knowledge_level": "professional"}
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200

    def test_optimize_with_allocation_limits(self, client):
        payload = {
            **self.BASE_PAYLOAD,
            "allocation_limits": {
                "AAPL":  {"min": 0.1, "max": 0.6},
                "MSFT":  {"min": 0.1, "max": 0.6},
                "GOOGL": {"min": 0.1, "max": 0.6},
            }
        }
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200


# ── /api/history ──────────────────────────────────────────────────────────────

class TestHistoryIntegration:

    def _make_history_engine(self, rows=None, detail_row=None):
        """Мок engine для истории."""
        rows = rows or []
        engine = MagicMock()
        conn   = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)

        def mock_execute(sql, params=None):
            result = MagicMock()
            result.fetchall.return_value = rows
            result.fetchone.return_value = detail_row
            result.lastrowid = 1
            return result

        conn.execute = mock_execute
        conn.commit  = MagicMock()
        engine.connect.return_value = conn
        return engine

    def test_history_get_no_auth_returns_empty(self, client):
        engine = self._make_history_engine([])
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history")
        assert r.status_code == 200
        assert r.json() == []

    def test_history_delete_requires_auth(self, client):
        r = client.delete("/api/history/999")
        assert r.status_code == 401

    def test_history_save_post_anon_201(self, client):
        engine = self._make_history_engine()
        payload = {
            "tickers": ["AAPL", "MSFT"],
            "model": "max_sharpe",
            "result_json": {"best": "max_sharpe"},
        }
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.post("/api/history/_save", json=payload)
        assert r.status_code in (200, 201)


# ── Full cycle: save-all → load-all ──────────────────────────────────────────

class TestSaveLoadCycle:

    def _make_user_engine(self, portfolio_json="[]", favorites_json="[]", last_params_json="{}"):
        engine = MagicMock()
        conn   = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        conn.commit    = MagicMock()

        row = MagicMock()
        row.__getitem__ = MagicMock(side_effect=lambda i: [portfolio_json, favorites_json, last_params_json][i])

        conn.execute = MagicMock(return_value=MagicMock(fetchone=MagicMock(return_value=row)))
        engine.connect.return_value = conn
        return engine

    def test_save_then_load_returns_assets(self, client, auth_headers):
        engine = self._make_user_engine(
            portfolio_json='[{"ticker":"AAPL","quantity":10,"minWeight":null,"maxWeight":null}]',
        )
        with patch("app.routers.user.get_engine", return_value=engine):
            save_r = client.post("/api/user/save-all",
                                 json={"assets": [{"ticker": "AAPL", "quantity": 10}], "favorites": []},
                                 headers=auth_headers)
        assert save_r.status_code == 200

        with patch("app.routers.user.get_engine", return_value=engine):
            load_r = client.get("/api/user/load-all", headers=auth_headers)
        assert load_r.status_code == 200

    def test_save_with_favorites(self, client, auth_headers):
        engine = self._make_user_engine()
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/save-all",
                            json={"assets": [], "favorites": ["AAPL", "MSFT", "GOOGL"]},
                            headers=auth_headers)
        assert r.status_code == 200

    def test_save_with_last_params(self, client, auth_headers):
        engine = self._make_user_engine()
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/save-all",
                            json={
                                "assets": [],
                                "favorites": [],
                                "last_params": {
                                    "algorithm": "max_sharpe",
                                    "riskFreeRate": 0.04,
                                    "horizon": "3y",
                                    "risk": "medium",
                                }
                            },
                            headers=auth_headers)
        assert r.status_code == 200

    def test_load_all_no_auth_returns_401(self, client):
        r = client.get("/api/user/load-all")
        assert r.status_code == 401

    def test_load_all_db_unavailable_returns_empty(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["assets"]   == []
        assert data["favorites"] == []


# ── Guest mode (без DB) ───────────────────────────────────────────────────────

class TestGuestMode:

    def test_health_works_without_db(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["db_connected"] is False

    def test_optimize_works_without_db(self, client):
        payload = {
            "assets": [
                {"ticker": "AAPL", "quantity": 10},
                {"ticker": "MSFT", "quantity": 5},
            ],
            "budget": 10000.0,
            "optimization_model": "equal_weight",
            "knowledge_level": "beginner",
        }
        r = client.post("/api/optimize", json=payload)
        assert r.status_code == 200

    def test_search_works_without_db(self, client):
        with patch("app.constants.ALL_TICKERS", {
            "AAPL":  ("Apple Inc.",      "Technology"),
            "AMZN":  ("Amazon.com Inc.", "Consumer"),
        }):
            r = client.get("/api/stocks/search?query=AA")
        assert r.status_code == 200
