"""
test_user_router.py — Расширенные тесты роутера user.py

Использует conftest fixtures: client, auth_headers, mock_db
Патчит app.routers.user.get_engine (не app.database.get_engine)

Покрывает:
- GET /api/user/level: beginner по умолчанию, pro токен
- POST /api/user/level: DB запись, нет DB, DB error
- POST /api/user/save-all: favorites + last_params, DB error, пустые данные
- GET /api/user/load-all: favorites и last_params, user not found, invalid JSON
- POST/GET /api/user/portfolio (legacy): 503 нет DB, 500 DB error, данные
"""
import json
import pytest
from unittest.mock import patch, MagicMock


# ── Вспомогательные функции ───────────────────────────────────────────────────

def _make_engine(fetchone_row=None):
    engine = MagicMock()
    conn   = MagicMock()
    result = MagicMock()
    result.fetchone.return_value = fetchone_row
    conn.execute.return_value    = result
    conn.commit                  = MagicMock()
    conn.__enter__ = MagicMock(return_value=conn)
    conn.__exit__  = MagicMock(return_value=False)
    engine.connect.return_value  = conn
    return engine


def _make_load_row(portfolio=None, favorites=None, last_params=None):
    """Row для load-all / load-portfolio: поддерживает row[0], row[1], row[2]."""
    values = [portfolio, favorites, last_params]
    row = MagicMock()
    row.__getitem__ = lambda self, i: values[i]
    row.__bool__    = lambda self: True
    return row


def _pro_token(username="prouser"):
    from app.routers.auth import _create_token
    from app.models import KnowledgeLevel
    return _create_token(username, KnowledgeLevel.professional)


# ── GET /api/user/level ────────────────────────────────────────────────────────

class TestGetUserLevel:

    def test_no_token_returns_beginner(self, client):
        r = client.get("/api/user/level")
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"

    def test_beginner_token_returns_beginner(self, client, auth_headers):
        r = client.get("/api/user/level", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"

    def test_pro_token_returns_professional(self, client):
        headers = {"Authorization": f"Bearer {_pro_token()}"}
        r = client.get("/api/user/level", headers=headers)
        assert r.status_code == 200
        assert r.json()["level"] == "professional"

    def test_response_has_message(self, client):
        r = client.get("/api/user/level")
        assert "message" in r.json()

    def test_invalid_token_falls_back_to_beginner(self, client):
        r = client.get("/api/user/level",
                       headers={"Authorization": "Bearer garbage.token"})
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"


# ── POST /api/user/level ──────────────────────────────────────────────────────

class TestSetUserLevel:

    def test_set_beginner_returns_beginner(self, client, auth_headers):
        r = client.post("/api/user/level", json={"level": "beginner"},
                        headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["level"] == "beginner"

    def test_set_professional_returns_professional(self, client, auth_headers):
        r = client.post("/api/user/level", json={"level": "professional"},
                        headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["level"] == "professional"

    def test_invalid_level_returns_422(self, client, auth_headers):
        r = client.post("/api/user/level", json={"level": "expert"},
                        headers=auth_headers)
        assert r.status_code == 422

    def test_no_auth_returns_401(self, client):
        r = client.post("/api/user/level", json={"level": "beginner"})
        assert r.status_code == 401

    def test_no_db_still_returns_200(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.post("/api/user/level", json={"level": "professional"},
                            headers=auth_headers)
        assert r.status_code == 200

    def test_db_error_still_returns_200(self, client, auth_headers):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("DB error")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/level", json={"level": "beginner"},
                            headers=auth_headers)
        assert r.status_code == 200

    def test_level_saved_to_db(self, client, auth_headers):
        captured = {}
        engine = MagicMock()
        conn   = MagicMock()

        def capture(sql, params=None):
            if params:
                captured.update(params)
            return MagicMock()

        conn.execute   = capture
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.routers.user.get_engine", return_value=engine):
            client.post("/api/user/level", json={"level": "professional"},
                        headers=auth_headers)

        assert captured.get("l") == "professional"

    def test_response_has_message(self, client, auth_headers):
        r = client.post("/api/user/level", json={"level": "beginner"},
                        headers=auth_headers)
        assert "message" in r.json()


# ── POST /api/user/save-all ───────────────────────────────────────────────────

class TestSaveAllAdvanced:

    def _body(self, **kwargs):
        base = {
            "assets":    [{"ticker": "AAPL", "quantity": 10}],
            "favorites": ["MSFT", "GOOGL"],
            "last_params": {
                "algorithm": "max_sharpe",
                "riskFreeRate": 0.02,
                "horizon": "1y",
                "risk": "medium",
            },
        }
        base.update(kwargs)
        return base

    def test_no_auth_returns_401(self, client):
        r = client.post("/api/user/save-all", json=self._body())
        assert r.status_code == 401

    def test_no_db_returns_503(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.post("/api/user/save-all", json=self._body(),
                            headers=auth_headers)
        assert r.status_code == 503

    def test_success_returns_200_with_counts(self, client, auth_headers):
        engine = _make_engine()
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/save-all", json=self._body(),
                            headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert data["assets"] == 1
        assert data["favorites"] == 2

    def test_favorites_saved_to_db(self, client, auth_headers):
        captured = {}
        engine = MagicMock()
        conn   = MagicMock()

        def capture(sql, params=None):
            if params:
                captured.update(params)
            return MagicMock()

        conn.execute   = capture
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.routers.user.get_engine", return_value=engine):
            client.post("/api/user/save-all",
                        json=self._body(favorites=["AAPL", "TSLA"]),
                        headers=auth_headers)

        favs = json.loads(captured.get("f", "[]"))
        assert "AAPL" in favs
        assert "TSLA" in favs

    def test_last_params_saved_to_db(self, client, auth_headers):
        captured = {}
        engine = MagicMock()
        conn   = MagicMock()

        def capture(sql, params=None):
            if params:
                captured.update(params)
            return MagicMock()

        conn.execute   = capture
        conn.commit    = MagicMock()
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn

        with patch("app.routers.user.get_engine", return_value=engine):
            client.post("/api/user/save-all", json=self._body(), headers=auth_headers)

        lp = json.loads(captured.get("lp", "{}"))
        assert lp.get("algorithm") == "max_sharpe"

    def test_db_error_returns_500(self, client, auth_headers):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("write failed")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/save-all", json=self._body(),
                            headers=auth_headers)
        assert r.status_code == 500

    def test_empty_assets_and_favorites(self, client, auth_headers):
        engine = _make_engine()
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/save-all",
                            json={"assets": [], "favorites": []},
                            headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == 0
        assert r.json()["favorites"] == 0


# ── GET /api/user/load-all ────────────────────────────────────────────────────

class TestLoadAllAdvanced:

    def test_no_auth_returns_401(self, client):
        r = client.get("/api/user/load-all")
        assert r.status_code == 401

    def test_no_db_returns_empty(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []
        assert r.json()["favorites"] == []

    def test_user_not_found_returns_empty(self, client, auth_headers):
        engine = _make_engine(fetchone_row=None)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []

    def test_returns_favorites(self, client, auth_headers):
        row = _make_load_row(
            portfolio=json.dumps([{"ticker": "AAPL", "quantity": 5}]),
            favorites=json.dumps(["MSFT", "TSLA"]),
            last_params=json.dumps({"algorithm": "max_sharpe"}),
        )
        engine = _make_engine(fetchone_row=row)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert "MSFT" in r.json()["favorites"]
        assert "TSLA" in r.json()["favorites"]

    def test_returns_last_params(self, client, auth_headers):
        row = _make_load_row(
            portfolio=json.dumps([]),
            favorites=json.dumps([]),
            last_params=json.dumps({"algorithm": "risk_parity", "riskFreeRate": 0.03}),
        )
        engine = _make_engine(fetchone_row=row)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        lp = r.json()["last_params"]
        assert lp["algorithm"] == "risk_parity"

    def test_invalid_json_fields_return_empty(self, client, auth_headers):
        row = _make_load_row(
            portfolio="not-json",
            favorites="also-bad",
            last_params="broken",
        )
        engine = _make_engine(fetchone_row=row)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []
        assert r.json()["favorites"] == []

    def test_db_error_returns_empty(self, client, auth_headers):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("read error")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/load-all", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []


# ── Legacy /api/user/portfolio ─────────────────────────────────────────────────

class TestLegacyPortfolio:

    def test_save_no_db_returns_503(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.post("/api/user/portfolio",
                            json={"assets": [{"ticker": "AAPL", "quantity": 5}]},
                            headers=auth_headers)
        assert r.status_code == 503

    def test_save_db_error_returns_500(self, client, auth_headers):
        engine = MagicMock()
        conn   = MagicMock()
        conn.execute.side_effect = Exception("write fail")
        conn.__enter__ = MagicMock(return_value=conn)
        conn.__exit__  = MagicMock(return_value=False)
        engine.connect.return_value = conn
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/portfolio",
                            json={"assets": [{"ticker": "AAPL", "quantity": 5}]},
                            headers=auth_headers)
        assert r.status_code == 500

    def test_save_success_returns_saved_count(self, client, auth_headers):
        engine = _make_engine()
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.post("/api/user/portfolio",
                            json={"assets": [
                                {"ticker": "AAPL", "quantity": 5},
                                {"ticker": "MSFT", "quantity": 3},
                            ]},
                            headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["saved"] == 2

    def test_load_no_db_returns_empty(self, client, auth_headers):
        with patch("app.routers.user.get_engine", return_value=None):
            r = client.get("/api/user/portfolio", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []

    def test_load_user_not_found_returns_empty(self, client, auth_headers):
        engine = _make_engine(fetchone_row=None)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/portfolio", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["assets"] == []

    def test_load_returns_saved_assets(self, client, auth_headers):
        portfolio = json.dumps([{"ticker": "AAPL", "quantity": 10,
                                 "minWeight": None, "maxWeight": None}])
        row = _make_load_row(portfolio=portfolio)
        engine = _make_engine(fetchone_row=row)
        with patch("app.routers.user.get_engine", return_value=engine):
            r = client.get("/api/user/portfolio", headers=auth_headers)
        assert r.status_code == 200
        assets = r.json()["assets"]
        assert len(assets) == 1
        assert assets[0]["ticker"] == "AAPL"
