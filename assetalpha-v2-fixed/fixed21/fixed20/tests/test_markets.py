
"""
test_markets.py — Тесты роутера /api/markets и /api/currency

Покрывает: /api/markets/all, /api/currency/rates, /api/market/refresh
           — структуру ответов, валюты, поведение при ошибках yfinance.
"""
import os
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    with (
        patch("app.services.data_service.startup_preload",    AsyncMock()),
        patch("app.services.data_service.configure_cache",    MagicMock()),
        patch("app.database.init_engine",                     return_value=None),
        patch("app.database.dispose_engine",                  return_value=None),
        patch("app.database.get_engine",                      return_value=None),
    ):
        from config import get_settings
        get_settings.cache_clear()
        from main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


# ── /api/currency/rates ───────────────────────────────────────────────────────

class TestCurrencyRates:

    def test_returns_200(self, client):
        r = client.get("/api/currency/rates")
        assert r.status_code == 200

    def test_response_is_dict(self, client):
        r = client.get("/api/currency/rates")
        assert isinstance(r.json(), dict)

    def test_contains_usd(self, client):
        r = client.get("/api/currency/rates")
        data = r.json()
        # API возвращает {base, rates: {usd:1.0, ...}, symbols}
        rates = data.get("rates", data)
        assert "usd" in rates

    def test_usd_rate_is_one(self, client):
        r = client.get("/api/currency/rates")
        data = r.json()
        rates = data.get("rates", data)
        assert rates["usd"] == 1.0

    def test_contains_eur(self, client):
        data = client.get("/api/currency/rates").json()
        rates = data.get("rates", data)
        assert "eur" in rates

    def test_contains_rub(self, client):
        data = client.get("/api/currency/rates").json()
        rates = data.get("rates", data)
        assert "rub" in rates

    def test_all_rates_positive(self, client):
        data = client.get("/api/currency/rates").json()
        rates = data.get("rates", data)
        for currency, rate in rates.items():
            assert rate > 0, f"{currency} rate должен быть > 0"


# ── /api/markets/all ─────────────────────────────────────────────────────────

class TestMarketsAll:

    def _mock_markets(self):
        """Хелпер: мокает build_returns_and_prices и analyze_stocks для /api/markets/all."""
        import pandas as pd
        import numpy as np
        returns = pd.DataFrame({"AAPL": [0.01, 0.02, -0.01]})
        prices  = {"AAPL": 150.0}

        def mock_analyze(rw, lp, **kw):
            return [{"ticker": "AAPL", "price": 150.0, "mean_ret_pct": 1.5, "sharpe": 1.2}]

        return (
            patch("app.services.data_service.get_available_tickers", return_value=["AAPL"]),
            patch("app.services.data_service.build_returns_and_prices",
                  return_value=(returns, prices, ["AAPL"])),
            patch("app.services.optimizer.analyze_stocks", side_effect=mock_analyze),
        )

    def _get_items(self, r):
        """Извлекает список из ответа (поддерживает как список, так и {data: [...]})."""
        body = r.json()
        if isinstance(body, list):
            return body
        return body.get("data", [])

    def test_returns_200(self, client):
        p1, p2, p3 = self._mock_markets()
        with p1, p2, p3:
            r = client.get("/api/markets/all")
        assert r.status_code == 200

    def test_returns_list(self, client):
        p1, p2, p3 = self._mock_markets()
        with p1, p2, p3:
            r = client.get("/api/markets/all")
        items = self._get_items(r)
        assert isinstance(items, list)

    def test_item_has_required_fields(self, client):
        p1, p2, p3 = self._mock_markets()
        with p1, p2, p3:
            r = client.get("/api/markets/all")
        items = self._get_items(r)
        if items:
            item = items[0]
            for field in ("symbol", "name", "price"):
                assert field in item, f"Поле {field} отсутствует"

    def test_currency_header_rub(self, client):
        p1, p2, p3 = self._mock_markets()
        with p1, p2, p3:
            r = client.get("/api/markets/all", headers={"x-settings-currency": "rub"})
        assert r.status_code == 200

    def test_empty_tickers_returns_empty_list(self, client):
        with patch("app.services.data_service.get_available_tickers", return_value=[]), \
             patch("app.services.data_service.build_returns_and_prices",
                   side_effect=ValueError("Нет данных ни для одного тикера")):
            r = client.get("/api/markets/all")
        # При пустом списке либо 200+[], либо 4xx/5xx
        body = r.json()
        if r.status_code == 200:
            items = self._get_items(r)
            assert items == []
        else:
            assert r.status_code in (400, 404, 422, 500)

    def test_error_in_one_ticker_does_not_crash_all(self, client):
        import pandas as pd
        returns = pd.DataFrame({"AAPL": [0.01, 0.02]})
        prices  = {"AAPL": 150.0}

        def mock_analyze(rw, lp, **kw):
            return [{"ticker": "AAPL", "price": 150.0, "mean_ret_pct": 1.5, "sharpe": 1.2}]

        with patch("app.services.data_service.get_available_tickers", return_value=["AAPL", "BAD"]), \
             patch("app.services.data_service.build_returns_and_prices",
                   return_value=(returns, prices, ["AAPL"])), \
             patch("app.services.optimizer.analyze_stocks", side_effect=mock_analyze):
            r = client.get("/api/markets/all")
        assert r.status_code == 200
        items = self._get_items(r)
        symbols = [item["symbol"] for item in items]
        assert "BAD" not in symbols


# ── /api/market/refresh ───────────────────────────────────────────────────────

class TestMarketRefresh:

    def test_refresh_success_returns_200(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(return_value={"updated": 100, "failed": 0, "failed_tickers": []})):
            r = client.get("/api/market/refresh")
        assert r.status_code == 200

    def test_refresh_success_response_structure(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(return_value={"updated": 100, "failed": 0, "failed_tickers": []})):
            r = client.get("/api/market/refresh")
        data = r.json()
        assert "status"  in data
        assert "updated" in data
        assert "failed"  in data

    def test_refresh_blocked_returns_503(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(return_value={
                       "updated": 0, "failed": 100, "failed_tickers": [],
                       "error": "Yahoo Finance недоступен"
                   })):
            r = client.get("/api/market/refresh")
        assert r.status_code == 503

    def test_refresh_blocked_detail_message(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(return_value={
                       "updated": 0, "failed": 100, "failed_tickers": [],
                       "error": "Yahoo Finance недоступен"
                   })):
            r = client.get("/api/market/refresh")
        assert "Yahoo" in r.json()["detail"] or "недоступен" in r.json()["detail"]

    def test_refresh_partial_success_still_200(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(return_value={"updated": 80, "failed": 20, "failed_tickers": []})):
            r = client.get("/api/market/refresh")
        assert r.status_code == 200

    def test_refresh_exception_returns_500(self, client):
        with patch("app.routers.markets.force_refresh_from_yfinance",
                   AsyncMock(side_effect=RuntimeError("unexpected"))):
            r = client.get("/api/market/refresh")
        assert r.status_code == 500
