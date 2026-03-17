"""
test_user_save.py — Тесты сохранения/загрузки данных пользователя (П.6, П.7). AssetAlpha v2.0
"""
import pytest
from unittest.mock import patch, MagicMock


SAVE_PAYLOAD = {
    "assets": [
        {"ticker": "AAPL", "quantity": 10, "minWeight": None, "maxWeight": None},
        {"ticker": "MSFT", "quantity": 5,  "minWeight": 0.1,  "maxWeight": 0.5},
    ],
    "favorites": ["NVDA", "TSLA", "AMZN"],
    "last_params": {
        "algorithm":    "max_sharpe",
        "riskFreeRate": 3.0,
        "horizon":      "5",
        "risk":         "medium",
    },
    "saved_at": "2026-01-01T12:00:00Z",
}


def _make_engine_mock(has_data=False):
    """Creates a SQLAlchemy engine mock."""
    import json
    engine = MagicMock()
    conn   = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__  = MagicMock(return_value=False)

    if has_data:
        row = MagicMock()
        row.__getitem__ = lambda self, i: [
            json.dumps([{"ticker":"AAPL","quantity":10,"minWeight":None,"maxWeight":None}]),
            json.dumps(["NVDA","TSLA"]),
            json.dumps({"algorithm":"max_sharpe","riskFreeRate":3.0,"horizon":"5","risk":"medium"}),
        ][i]
        conn.execute.return_value.fetchone.return_value = row
    else:
        conn.execute.return_value.fetchone.return_value = None

    engine.connect.return_value = conn
    return engine


class TestSaveAll:

    def test_save_all_requires_auth(self, client):
        r = client.post("/api/user/save-all", json=SAVE_PAYLOAD)
        assert r.status_code == 401

    def test_save_all_success(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock()):
            r = client.post("/api/user/save-all", json=SAVE_PAYLOAD, headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["assets"]    == 2
        assert body["favorites"] == 3

    def test_save_all_empty_assets(self, client, auth_headers):
        payload = {**SAVE_PAYLOAD, "assets": [], "favorites": []}
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock()):
            r = client.post("/api/user/save-all", json=payload, headers=auth_headers)
        assert r.status_code == 200

    def test_save_all_no_last_params(self, client, auth_headers):
        payload = {**SAVE_PAYLOAD, "last_params": None}
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock()):
            r = client.post("/api/user/save-all", json=payload, headers=auth_headers)
        assert r.status_code == 200

    def test_save_all_db_unavailable(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.post("/api/user/save-all", json=SAVE_PAYLOAD, headers=auth_headers)
        assert r.status_code == 503


class TestLoadAll:

    def test_load_all_requires_auth(self, client):
        r = client.get("/api/user/load-all")
        assert r.status_code == 401

    def test_load_all_returns_structure(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock(has_data=True)):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert "assets"      in body
        assert "favorites"   in body
        assert "last_params" in body

    def test_load_all_empty_when_no_data(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock(has_data=False)):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert body["assets"]    == []
        assert body["favorites"] == []

    def test_load_all_db_unavailable_returns_empty(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []


class TestLegacyPortfolio:
    """Backward-compat: старые /portfolio эндпоинты должны работать."""

    def test_legacy_save_portfolio(self, client, auth_headers):
        payload = {"assets": [{"ticker": "AAPL", "quantity": 10}]}
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock()):
            r = client.post("/api/user/portfolio", json=payload, headers=auth_headers)
        assert r.status_code == 200

    def test_legacy_load_portfolio(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=_make_engine_mock()):
            r = client.get("/api/user/portfolio", headers=auth_headers)
        assert r.status_code == 200
        assert "assets" in r.json()
