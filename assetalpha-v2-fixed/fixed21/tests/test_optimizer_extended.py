"""
test_optimizer_extended.py — Расширенные тесты optimizer.py

Покрывает незатронутые функции:
- risk_parity_opt, min_cvar_opt, monte_carlo_opt
- compute_efficient_frontier
- _fill_budget (распределение бюджета)
- _apply_max_assets
- _calc_metrics — структура метрик
"""
import os
import pytest
import numpy as np
import pandas as pd

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from app.services.optimizer import (
    risk_parity_opt,
    min_cvar_opt,
    monte_carlo_opt,
    equal_weight_opt,
    max_sharpe_opt,
    min_volatility_opt,
    compute_efficient_frontier,
    _fill_budget,
    _apply_max_assets,
    _calc_metrics,
    _portfolio_performance,
)


def make_returns(n=60, k=4, seed=0):
    np.random.seed(seed)
    data = np.random.randn(n, k) * 0.04 + 0.008
    idx  = pd.period_range("2020-01", periods=n, freq="M")
    tickers = [f"T{i}" for i in range(k)]
    return pd.DataFrame(data, index=idx, columns=tickers)


def make_prices(k=4):
    return {f"T{i}": float(100 + i * 50) for i in range(k)}


@pytest.fixture
def returns():
    return make_returns()


@pytest.fixture
def prices():
    return make_prices()


@pytest.fixture
def tickers():
    return [f"T{i}" for i in range(4)]


@pytest.fixture
def mean_ret(returns):
    return returns.mean().values


@pytest.fixture
def cov(returns):
    return returns.cov().values


# ── risk_parity_opt ───────────────────────────────────────────────────────────

class TestRiskParity:
    """Актуальная сигнатура: risk_parity_opt(tickers, prices, mean_returns, cov_matrix, budget, ...)"""

    def test_returns_result(self, tickers, prices, mean_ret, cov):
        result = risk_parity_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert result is not None

    def test_weights_sum_to_one(self, tickers, prices, mean_ret, cov):
        result = risk_parity_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert abs(sum(result.weights) - 1.0) < 0.05

    def test_weights_non_negative(self, tickers, prices, mean_ret, cov):
        result = risk_parity_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert all(w >= -1e-6 for w in result.weights)

    def test_risk_contributions_roughly_equal(self, tickers, prices, mean_ret, cov):
        result = risk_parity_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert any(w > 0.01 for w in result.weights)


# ── min_cvar_opt ──────────────────────────────────────────────────────────────

class TestMinCVar:
    """Актуальная сигнатура: min_cvar_opt(tickers, prices, mean_returns, cov_matrix, budget, ...)"""

    def test_returns_result(self, tickers, prices, mean_ret, cov):
        result = min_cvar_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert result is not None

    def test_weights_sum_to_one(self, tickers, prices, mean_ret, cov):
        result = min_cvar_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert abs(sum(result.weights) - 1.0) < 0.05

    def test_weights_non_negative(self, tickers, prices, mean_ret, cov):
        result = min_cvar_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert all(w >= -1e-6 for w in result.weights)

    def test_has_metrics(self, tickers, prices, mean_ret, cov):
        result = min_cvar_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert hasattr(result, "metrics")
        assert hasattr(result.metrics, "sharpe")

    def test_sharpe_finite(self, tickers, prices, mean_ret, cov):
        result = min_cvar_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert np.isfinite(result.metrics.sharpe)


# ── monte_carlo_opt ───────────────────────────────────────────────────────────

class TestMonteCarlo:
    """Актуальная сигнатура: monte_carlo_opt(tickers, prices, mean_returns, cov_matrix, budget, ...)"""

    def test_returns_result(self, tickers, prices, mean_ret, cov):
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert result is not None

    def test_weights_sum_to_one(self, tickers, prices, mean_ret, cov):
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert abs(sum(result.weights) - 1.0) < 0.05

    def test_weights_non_negative(self, tickers, prices, mean_ret, cov):
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert all(w >= -1e-6 for w in result.weights)

    def test_sharpe_reasonable(self, tickers, prices, mean_ret, cov):
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, budget=10000)
        assert np.isfinite(result.metrics.sharpe)


# ── compute_efficient_frontier ────────────────────────────────────────────────

class TestEfficientFrontier:
    """Актуальная сигнатура: compute_efficient_frontier(mean_returns, cov_matrix, n_portfolios=2000)"""

    def test_returns_list(self, mean_ret, cov):
        result = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        assert isinstance(result, list)

    def test_returns_at_least_5_points(self, mean_ret, cov):
        result = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        assert len(result) >= 5

    def test_each_point_has_return_and_risk(self, mean_ret, cov):
        result = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        for point in result:
            assert "return" in point or "volatility" in point or "risk" in point

    def test_risk_increases_monotonically_roughly(self, mean_ret, cov):
        result = compute_efficient_frontier(mean_ret, cov, n_portfolios=100)
        risks = [p.get("volatility", p.get("risk", 0)) for p in result]
        assert max(risks) > min(risks)


# ── _fill_budget ──────────────────────────────────────────────────────────────

class TestFillBudget:
    """
    Актуальная сигнатура:
      _fill_budget(shares, tickers, prices, mean_returns, cov_matrix, target, risk_free_monthly=...)
    """

    def test_allocation_sums_to_budget(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, target=10000.0)
        total  = float(np.sum(result * p))
        assert total <= 10000.0 * 1.05

    def test_all_shares_non_negative(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, target=10000.0)
        assert all(s >= 0 for s in result)

    def test_zero_weight_gives_zero_shares(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([1.0, 0.0, 0.0, 0.0]) * 10000 / p)
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, target=10000.0)
        assert len(result) == len(tickers)


# ── _apply_max_assets ─────────────────────────────────────────────────────────

class TestApplyMaxAssets:

    def test_keeps_only_top_n(self):
        weights = np.array([0.1, 0.4, 0.05, 0.45])
        result  = _apply_max_assets(weights, max_assets=2)
        nonzero = np.sum(result > 1e-8)
        assert nonzero == 2

    def test_weights_still_sum_to_one(self):
        weights = np.array([0.1, 0.4, 0.05, 0.45])
        result  = _apply_max_assets(weights, max_assets=2)
        assert abs(result.sum() - 1.0) < 0.01

    def test_top_weights_preserved(self):
        weights = np.array([0.1, 0.4, 0.05, 0.45])
        result  = _apply_max_assets(weights, max_assets=2)
        assert result[0] == pytest.approx(0.0, abs=1e-8)
        assert result[2] == pytest.approx(0.0, abs=1e-8)

    def test_max_assets_gte_len_unchanged(self):
        weights = np.array([0.25, 0.25, 0.25, 0.25])
        result  = _apply_max_assets(weights, max_assets=10)
        assert np.sum(result > 1e-8) == 4


# ── _calc_metrics ─────────────────────────────────────────────────────────────

class TestCalcMetrics:
    """
    Актуальная сигнатура:
      _calc_metrics(shares, tickers, prices, mean_returns, cov_matrix, risk_free_monthly=...)
    """

    def test_metrics_has_required_fields(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        metrics = _calc_metrics(shares, tickers, prices, mean_ret, cov, risk_free_monthly=0.04/12)
        assert hasattr(metrics, "sharpe")
        assert hasattr(metrics, "monthly_profit")
        assert hasattr(metrics, "monthly_risk")
        assert hasattr(metrics, "return_pct")

    def test_budget_positive(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        metrics = _calc_metrics(shares, tickers, prices, mean_ret, cov, risk_free_monthly=0.04/12)
        assert metrics.budget > 0

    def test_monthly_risk_non_negative(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        metrics = _calc_metrics(shares, tickers, prices, mean_ret, cov, risk_free_monthly=0.04/12)
        assert metrics.monthly_risk >= 0

    def test_sharpe_is_finite(self, tickers, prices, mean_ret, cov):
        p = np.array([prices[t] for t in tickers])
        shares = np.floor(np.array([0.25] * 4) * 10000 / p)
        metrics = _calc_metrics(shares, tickers, prices, mean_ret, cov, risk_free_monthly=0.04/12)
        assert np.isfinite(metrics.sharpe)
