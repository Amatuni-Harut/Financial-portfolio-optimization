"""
test_history_advanced.py — Расширенные тесты роутера history

Покрывает непокрытые сценарии:
- DELETE /api/history/{id}: успех, нет auth, нет DB, ошибка DB, проверка username
- GET /api/history/{id}: 403 при чужой записи, 503 нет DB, 404, result_json
- POST /api/history/_save: нет DB → skipped, result_json > 200кб → NULL
- _row_to_dict: invalid JSON tickers
"""
import json
import pytest
from unittest.mock import patch, MagicMock


# ── Вспомогательные функции ───────────────────────────────────────────────────

def _make_engine(rows=None, fetchone_row=None):
    engine = MagicMock()
    conn   = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__  = MagicMock(return_value=False)
    result = MagicMock()
    result.fetchall.return_value  = rows or []
    result.fetchone.return_value  = fetchone_row
    conn.execute.return_value     = result
    engine.connect.return_value   = conn
    return engine


def _make_history_row(username="testuser", result_json=None):
    row = MagicMock()
    row._mapping = {
        "id":                  1,
        "username":            username,
        "tickers":             '["AAPL","MSFT"]',
        "model":               "max_sharpe",
        "best_portfolio":      "Max Sharpe",
        "sharpe":              1.1,
        "expected_return":     10.5,
        "expected_volatility": 15.2,
        "budget":              10000.0,
        "result_json":         json.dumps(result_json) if result_json else None,
        "created_at":          "2024-06-01 12:00:00",
    }
    return row


def _token(username="testuser", level="beginner"):
    from app.routers.auth import _create_token
    from app.models import KnowledgeLevel
    lvl = KnowledgeLevel.professional if level == "professional" else KnowledgeLevel.beginner
    return _create_token(username, lvl)


def _auth(username="testuser"):
    return {"Authorization": f"Bearer {_token(username)}"}


# ── _row_to_dict ──────────────────────────────────────────────────────────────

class TestRowToDict:

    def test_valid_tickers_json(self):
        from app.routers.history import _row_to_dict
        row = MagicMock()
        row._mapping = {
            "id": 1, "tickers": '["AAPL","MSFT"]',
            "model": "max_sharpe", "created_at": "2024-01-01",
        }
        d = _row_to_dict(row)
        assert d["tickers"] == ["AAPL", "MSFT"]

    def test_invalid_tickers_json_returns_empty_list(self):
        from app.routers.history import _row_to_dict
        row = MagicMock()
        row._mapping = {
            "id": 1, "tickers": "not valid json!!",
            "model": "max_sharpe", "created_at": "2024-01-01",
        }
        d = _row_to_dict(row)
        assert d["tickers"] == []

    def test_created_at_is_string(self):
        from app.routers.history import _row_to_dict
        row = MagicMock()
        row._mapping = {
            "id": 1, "tickers": "[]",
            "model": "max_sharpe", "created_at": "2024-01-01 10:00:00",
        }
        d = _row_to_dict(row)
        assert isinstance(d["created_at"], str)

    def test_empty_tickers_json_returns_empty_list(self):
        from app.routers.history import _row_to_dict
        row = MagicMock()
        row._mapping = {"id": 1, "tickers": "[]", "model": "x", "created_at": "2024"}
        d = _row_to_dict(row)
        assert d["tickers"] == []


# ── DELETE /api/history/{id} ──────────────────────────────────────────────────

class TestHistoryDelete:

    def test_delete_requires_auth(self, client):
        r = client.delete("/api/history/1")
        assert r.status_code == 401

    def test_delete_no_db_returns_503(self, client, auth_headers):
        with patch("app.routers.history.get_engine", return_value=None):
            r = client.delete("/api/history/1", headers=auth_headers)
        assert r.status_code == 503

    def test_delete_success_returns_204(self, client, auth_headers):
        engine = _make_engine()
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.delete("/api/history/42", headers=auth_headers)
        assert r.status_code == 204

    def test_delete_db_error_returns_500(self, client, auth_headers):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("DB gone")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.delete("/api/history/99", headers=auth_headers)
        assert r.status_code == 500

    def test_delete_passes_username_and_id_to_query(self, client):
        """DELETE передаёт username = :u и id = :id в запрос."""
        captured = {}
        engine = MagicMock()
        conn   = MagicMock()

        def capture_execute(sql, params=None):
            if params:
                captured.update(params)
            return MagicMock()

        conn.execute   = capture_execute
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        token = _token("alice")
        headers = {"Authorization": f"Bearer {token}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            client.delete("/api/history/7", headers=headers)

        assert captured.get("u") == "alice"
        assert captured.get("id") == 7


# ── GET /api/history/{id} — дополнительные сценарии ──────────────────────────

class TestHistoryDetailAdvanced:

    def test_no_db_returns_503(self, client):
        with patch("app.routers.history.get_engine", return_value=None):
            r = client.get("/api/history/1")
        assert r.status_code == 503

    def test_not_found_returns_404(self, client):
        engine = _make_engine(fetchone_row=None)
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/9999")
        assert r.status_code == 404

    def test_wrong_owner_returns_403(self, client):
        """Запись принадлежит alice, запрашивает bob → 403."""
        row = _make_history_row(username="alice")
        engine = _make_engine(fetchone_row=row)
        bob_headers = {"Authorization": f"Bearer {_token('bob')}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1", headers=bob_headers)
        assert r.status_code == 403

    def test_owner_gets_200(self, client):
        row = _make_history_row(username="alice")
        engine = _make_engine(fetchone_row=row)
        alice_headers = {"Authorization": f"Bearer {_token('alice')}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1", headers=alice_headers)
        assert r.status_code == 200

    def test_result_json_parsed_as_dict(self, client):
        row = _make_history_row(username="alice", result_json={"key": "value"})
        engine = _make_engine(fetchone_row=row)
        alice_headers = {"Authorization": f"Bearer {_token('alice')}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1", headers=alice_headers)
        assert r.status_code == 200
        assert isinstance(r.json().get("result_json"), dict)
        assert r.json()["result_json"]["key"] == "value"

    def test_invalid_result_json_becomes_none(self, client):
        row = _make_history_row(username="alice")
        row._mapping = dict(row._mapping)
        row._mapping["result_json"] = "invalid{json"
        engine = _make_engine(fetchone_row=row)
        alice_headers = {"Authorization": f"Bearer {_token('alice')}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1", headers=alice_headers)
        assert r.status_code == 200
        assert r.json().get("result_json") is None

    def test_anon_can_access_public_entry(self, client):
        """Запись с username=None — доступна анонимам."""
        row = _make_history_row(username=None)
        row._mapping = dict(row._mapping)
        row._mapping["username"] = None
        engine = _make_engine(fetchone_row=row)
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1")
        assert r.status_code == 200

    def test_tickers_is_list_in_detail(self, client):
        row = _make_history_row(username="alice")
        engine = _make_engine(fetchone_row=row)
        alice_headers = {"Authorization": f"Bearer {_token('alice')}"}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.get("/api/history/1", headers=alice_headers)
        assert isinstance(r.json()["tickers"], list)


# ── POST /api/history/_save — граничные случаи ───────────────────────────────

class TestSaveHistoryAdvanced:

    def _body(self, **kwargs):
        base = {
            "tickers":     ["AAPL", "MSFT"],
            "model":       "max_sharpe",
            "result_json": {"sharpe": 1.1},
        }
        base.update(kwargs)
        return base

    def test_no_db_returns_skipped(self, client):
        with patch("app.routers.history.get_engine", return_value=None):
            r = client.post("/api/history/_save", json=self._body())
        assert r.status_code == 201
        assert r.json()["status"] == "skipped"

    def test_large_result_json_gets_dropped(self, client):
        """result_json > 200кб → rj=NULL в INSERT."""
        captured_params = {}
        engine = MagicMock()
        conn   = MagicMock()

        def capture(sql, params=None):
            if params:
                captured_params.update(params)
            return MagicMock()

        conn.execute   = capture
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        big_json = {"data": "x" * 210_000}
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.post("/api/history/_save", json=self._body(result_json=big_json))
        assert r.status_code == 201
        assert captured_params.get("rj") is None

    def test_save_with_all_fields(self, client):
        engine = _make_engine()
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.post("/api/history/_save", json=self._body(
                best_portfolio="Max Sharpe",
                sharpe=1.2,
                expected_return=10.5,
                expected_volatility=15.0,
                budget=10000.0,
            ))
        assert r.status_code == 201
        assert r.json()["status"] == "ok"

    def test_save_with_none_result_json(self, client):
        engine = _make_engine()
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.post("/api/history/_save", json=self._body(result_json=None))
        assert r.status_code == 201

    def test_db_error_returns_error_status(self, client):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("insert failed")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.history.get_engine", return_value=engine):
            r = client.post("/api/history/_save", json=self._body())
        assert r.status_code == 201
        assert r.json()["status"] == "error"

    def test_save_tickers_stored_as_json_string(self, client):
        """tickers сохраняются как JSON-строка."""
        captured = {}
        engine   = MagicMock()
        conn     = MagicMock()

        def capture(sql, params=None):
            if params:
                captured.update(params)
            return MagicMock()

        conn.execute   = capture
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.routers.history.get_engine", return_value=engine):
            client.post("/api/history/_save",
                        json=self._body(tickers=["AAPL", "TSLA", "NVDA"]))

        stored = json.loads(captured.get("t", "[]"))
        assert stored == ["AAPL", "TSLA", "NVDA"]
