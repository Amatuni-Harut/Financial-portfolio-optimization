"""
test_optimizer_v2.py — Расширенные тесты оптимизатора. AssetAlpha v2.0

validate_constraints(tickers, limits, max_assets) возвращает Tuple[bool, str],
НЕ выбрасывает исключения.
"""
import numpy as np
import pytest
from app.services.optimizer import (
    _sortino_ratio,
    _cvar_95,
    _diversification_ratio,
    validate_constraints,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_returns():
    np.random.seed(42)
    return np.random.randn(60, 3) * 0.04 + 0.008

@pytest.fixture
def sample_prices():
    return {"AAPL": 150.0, "MSFT": 300.0, "GOOGL": 140.0}

@pytest.fixture
def sample_tickers():
    return ["AAPL", "MSFT", "GOOGL"]


# ── Metric functions ──────────────────────────────────────────────────────────

class TestMetrics:

    def test_sortino_positive_returns(self):
        returns = np.array([0.05, 0.03, -0.01, 0.04, -0.02, 0.06])
        ratio = _sortino_ratio(returns, risk_free_monthly=0.002)
        assert isinstance(ratio, float)
        assert not np.isnan(ratio)

    def test_sortino_all_positive_returns(self):
        returns = np.array([0.05, 0.03, 0.04, 0.06])
        ratio = _sortino_ratio(returns, risk_free_monthly=0.002)
        assert ratio > 0

    def test_cvar_95_is_negative(self):
        np.random.seed(0)
        returns = np.random.randn(100) * 0.05
        cvar = _cvar_95(returns)
        assert cvar < 0, "CVaR должен быть отрицательным (убыток)"

    def test_cvar_95_worse_than_var(self):
        np.random.seed(0)
        returns = np.random.randn(200) * 0.05
        cvar = _cvar_95(returns)
        var  = np.percentile(returns, 5)
        assert cvar <= var

    def test_diversification_ratio_single_asset(self):
        cov = np.array([[0.04]])
        dr  = _diversification_ratio(np.array([1.0]), cov)
        assert abs(dr - 1.0) < 1e-9

    def test_diversification_ratio_uncorrelated(self):
        cov = np.diag([0.04, 0.04])
        w   = np.array([0.5, 0.5])
        dr  = _diversification_ratio(w, cov)
        assert dr >= 1.0


# ── validate_constraints ──────────────────────────────────────────────────────
# Функция возвращает Tuple[bool, str], НЕ кидает исключения

class TestConstraints:

    def test_valid_limits_pass(self, sample_tickers):
        limits = {t: {"min": 0.0, "max": 1.0} for t in sample_tickers}
        ok, msg = validate_constraints(sample_tickers, limits, max_assets=None)
        assert ok is True
        assert msg == ""

    def test_no_limits_pass(self, sample_tickers):
        ok, msg = validate_constraints(sample_tickers, None, max_assets=None)
        assert ok is True

    def test_min_exceeds_max_returns_error(self, sample_tickers):
        limits = {"AAPL": {"min": 0.6, "max": 0.3}}
        ok, msg = validate_constraints(sample_tickers, limits, max_assets=None)
        assert ok is False
        assert "AAPL" in msg

    def test_min_sum_exceeds_one_returns_error(self, sample_tickers):
        # 3 tickers × 0.5 min = 1.5 > 1.0
        limits = {t: {"min": 0.5, "max": 1.0} for t in sample_tickers}
        ok, msg = validate_constraints(sample_tickers, limits, max_assets=None)
        assert ok is False
        assert len(msg) > 0

    def test_max_assets_none_passes(self, sample_tickers):
        limits = {t: {"min": 0.1, "max": 0.5} for t in sample_tickers}
        ok, msg = validate_constraints(sample_tickers, limits, max_assets=None)
        assert ok is True

    def test_single_asset_valid_limits(self):
        ok, msg = validate_constraints(["AAPL"], {"AAPL": {"min": 0.0, "max": 1.0}}, max_assets=None)
        assert ok is True


# ── Full optimization runs ────────────────────────────────────────────────────

class TestRunOptimization:

    @pytest.mark.slow
    def test_max_sharpe_weights_sum_to_one(self, sample_tickers, sample_returns, sample_prices):
        import pandas as pd
        from app.services.optimizer import run_optimization
        returns_wide = pd.DataFrame(sample_returns, columns=sample_tickers)
        result = run_optimization(
            tickers=sample_tickers,
            returns_wide=returns_wide,
            latest_prices=sample_prices,
            budget=10000.0,
            risk_free_rate=3.0,
            optimization_model="max_sharpe",
            knowledge_level="beginner",
        )
        assert "portfolios" in result
        best = next(p for p in result["portfolios"] if p["name"] == result["best_portfolio"])
        assert abs(sum(best["weights"]) - 1.0) < 1e-6

    @pytest.mark.slow
    def test_equal_weight_is_uniform(self, sample_tickers, sample_returns, sample_prices):
        import pandas as pd
        from app.services.optimizer import run_optimization
        returns_wide = pd.DataFrame(sample_returns, columns=sample_tickers)
        result = run_optimization(
            tickers=sample_tickers,
            returns_wide=returns_wide,
            latest_prices=sample_prices,
            budget=10000.0,
            risk_free_rate=3.0,
            optimization_model="equal_weight",
            knowledge_level="beginner",
        )
        ew = next(p for p in result["portfolios"] if p["name"] == "Equal Weight")
        for w in ew["weights"]:
            assert abs(w - 1/3) < 5e-3  # 4-знаковое округление даёт макс. погрешность ~0.002

    @pytest.mark.slow
    def test_all_models_returns_multiple_portfolios(self, sample_tickers, sample_returns, sample_prices):
        import pandas as pd
        from app.services.optimizer import run_optimization
        returns_wide = pd.DataFrame(sample_returns, columns=sample_tickers)
        result = run_optimization(
            tickers=sample_tickers,
            returns_wide=returns_wide,
            latest_prices=sample_prices,
            budget=10000.0,
            risk_free_rate=3.0,
            optimization_model="all",
            knowledge_level="professional",
        )
        names = {p["name"] for p in result["portfolios"]}
        assert "Max Sharpe"     in names
        assert "Min Volatility" in names
        assert "Equal Weight"   in names
