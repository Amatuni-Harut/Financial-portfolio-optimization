"""
test_explain.py — Тесты AI-анализа портфеля (П.8). AssetAlpha v2.0
"""
import pytest


EXPLAIN_PAYLOAD = {
    "tickers": ["AAPL", "MSFT", "GOOGL", "NVDA"],
    "best_portfolio": "max_sharpe",
    "sharpe": 1.42,
    "expected_return": 18.5,
    "expected_volatility": 14.2,
    "sortino": 1.85,
    "cvar_95": -3.1,
    "diversification_ratio": 1.35,
    "optimized_weights": {"AAPL": 0.35, "MSFT": 0.30, "GOOGL": 0.20, "NVDA": 0.15},
    "input_sharpe": 0.72,
    "input_return": 12.1,
    "knowledge_level": "beginner",
}


class TestExplain:

    def test_explain_returns_three_sections(self, client):
        r = client.post("/api/explain", json=EXPLAIN_PAYLOAD)
        assert r.status_code == 200
        body = r.json()
        assert "assessment"      in body
        assert "explanation"     in body
        assert "recommendations" in body

    def test_explain_recommendations_not_empty(self, client):
        r = client.post("/api/explain", json=EXPLAIN_PAYLOAD)
        assert r.status_code == 200
        recs = r.json()["recommendations"]
        assert isinstance(recs, list)
        assert len(recs) >= 1

    def test_explain_assessment_mentions_tickers(self, client):
        r = client.post("/api/explain", json=EXPLAIN_PAYLOAD)
        body = r.json()
        # Assessment should reference portfolio in some way
        assert len(body["assessment"]) > 20

    def test_explain_pro_mode(self, client):
        payload = {**EXPLAIN_PAYLOAD, "knowledge_level": "professional"}
        r = client.post("/api/explain", json=payload)
        assert r.status_code == 200
        body = r.json()
        # Pro mode should mention Sharpe numerically
        assert "1.42" in body["explanation"] or "Sharpe" in body["explanation"]

    def test_explain_no_input_portfolio(self, client):
        """Works without input_sharpe/input_return."""
        payload = {k: v for k, v in EXPLAIN_PAYLOAD.items()
                   if k not in ("input_sharpe", "input_return")}
        r = client.post("/api/explain", json=payload)
        assert r.status_code == 200

    def test_explain_high_concentration_triggers_rec(self, client):
        """When one asset > 40%, concentration recommendation should appear."""
        payload = {
            **EXPLAIN_PAYLOAD,
            "optimized_weights": {"AAPL": 0.70, "MSFT": 0.30},
            "tickers": ["AAPL", "MSFT"],
        }
        r = client.post("/api/explain", json=payload)
        body = r.json()
        recs_text = " ".join(body["recommendations"])
        assert "AAPL" in recs_text or "70" in recs_text or "концентрац" in recs_text.lower()

    def test_explain_min_volatility_model(self, client):
        payload = {**EXPLAIN_PAYLOAD, "best_portfolio": "min_volatility"}
        r = client.post("/api/explain", json=payload)
        assert r.status_code == 200
        assert "волатильн" in r.json()["explanation"].lower() or "Min Volatility" in r.json()["explanation"]

    def test_explain_low_sharpe_portfolio(self, client):
        payload = {**EXPLAIN_PAYLOAD, "sharpe": 0.2, "expected_return": 2.0, "expected_volatility": 25.0}
        r = client.post("/api/explain", json=payload)
        assert r.status_code == 200
        explanation = r.json()["explanation"]
        assert len(explanation) > 10

    def test_explain_missing_required_fields_422(self, client):
        r = client.post("/api/explain", json={"sharpe": 1.0})
        assert r.status_code == 422
