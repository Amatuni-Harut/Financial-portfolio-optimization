"""
test_history.py — Тесты истории оптимизаций (П.4). AssetAlpha v2.0
"""
import json
import pytest
from unittest.mock import patch, MagicMock


def _history_engine(rows=None):
    engine = MagicMock()
    conn   = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__  = MagicMock(return_value=False)

    if rows is not None:
        result = MagicMock()
        result.fetchall.return_value = [_make_row(r) for r in rows]
        result.fetchone.return_value = _make_row(rows[0]) if rows else None
        conn.execute.return_value = result
    else:
        conn.execute.return_value.fetchall.return_value = []
        conn.execute.return_value.fetchone.return_value = None

    engine.connect.return_value = conn
    return engine


def _make_row(data: dict):
    row = MagicMock()
    row._mapping = data
    return row


SAMPLE_ROWS = [
    {
        "id": 1, "username": "testuser",
        "tickers": json.dumps(["AAPL", "MSFT"]),
        "model": "max_sharpe", "best_portfolio": "max_sharpe",
        "sharpe": 1.42, "expected_return": 18.5, "expected_volatility": 14.2,
        "budget": 10000.0, "created_at": "2026-01-01 12:00:00+00",
    },
    {
        "id": 2, "username": "testuser",
        "tickers": json.dumps(["NVDA", "TSLA", "AMZN"]),
        "model": "min_volatility", "best_portfolio": "min_volatility",
        "sharpe": 0.95, "expected_return": 10.2, "expected_volatility": 8.1,
        "budget": 5000.0, "created_at": "2026-01-02 09:00:00+00",
    },
]


class TestHistoryList:

    def test_history_requires_auth(self, client):
        r = client.get("/api/history")
        # анонимам возвращается пустой список, не 401
        assert r.status_code == 200
        assert r.json() == []

    def test_history_returns_list(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine(SAMPLE_ROWS)):
            r = client.get("/api/history", headers=auth_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)
        assert len(r.json()) == 2

    def test_history_row_has_required_fields(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine(SAMPLE_ROWS)):
            r = client.get("/api/history", headers=auth_headers)
        row = r.json()[0]
        for field in ("id", "tickers", "model", "sharpe", "created_at"):
            assert field in row, f"Missing field: {field}"

    def test_history_tickers_is_list(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine(SAMPLE_ROWS)):
            r = client.get("/api/history", headers=auth_headers)
        assert isinstance(r.json()[0]["tickers"], list)

    def test_history_empty_db(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine([])):
            r = client.get("/api/history", headers=auth_headers)
        assert r.status_code == 200
        assert r.json() == []

    def test_history_no_db(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=None):
            r = client.get("/api/history", headers=auth_headers)
        assert r.status_code == 200
        assert r.json() == []


class TestHistoryDetail:

    DETAIL_ROW = {
        **SAMPLE_ROWS[0],
        "result_json": json.dumps({"sharpe_ratio": 1.42, "optimized_weights": {"AAPL": 0.6, "MSFT": 0.4}}),
    }

    def test_detail_returns_result_json(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine([self.DETAIL_ROW])):
            r = client.get("/api/history/1", headers=auth_headers)
        assert r.status_code == 200
        body = r.json()
        assert "result_json" in body

    def test_detail_not_found(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=_history_engine([])):
            r = client.get("/api/history/9999", headers=auth_headers)
        assert r.status_code == 404


class TestHistorySave:

    def test_save_history_anonymous(self, client):
        payload = {
            "tickers": ["AAPL", "MSFT"],
            "model": "max_sharpe",
            "sharpe": 1.42,
        }
        with patch("app.routers.history.get_engine", return_value=_history_engine()):
            r = client.post("/api/history/_save", json=payload)
        # anon save should succeed
        assert r.status_code == 201

    def test_save_history_with_result_json(self, client):
        payload = {
            "tickers": ["AAPL"],
            "model": "equal_weight",
            "result_json": {"sharpe_ratio": 0.8},
        }
        with patch("app.routers.history.get_engine", return_value=_history_engine()):
            r = client.post("/api/history/_save", json=payload)
        assert r.status_code == 201
        assert r.json()["status"] == "ok"
