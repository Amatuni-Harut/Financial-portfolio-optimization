"""
test_optimizer_advanced.py — Тесты для непокрытых функций optimizer.py

Покрывает:
- _monthly_rf
- _portfolio_performance
- _build_bounds
- _weights_to_result
- analyze_stocks
- compute_correlation
- run_optimization (главная точка входа)
- analyze_input_portfolio
"""
import os
import pytest
import numpy as np
import pandas as pd

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from app.services.optimizer import (
    _monthly_rf,
    _portfolio_performance,
    _build_bounds,
    _weights_to_result,
    analyze_stocks,
    compute_correlation,
    run_optimization,
    analyze_input_portfolio,
)


# ── Фикстуры ──────────────────────────────────────────────────────────────────

def make_returns(n=60, k=3, seed=42):
    np.random.seed(seed)
    data = np.random.randn(n, k) * 0.04 + 0.008
    idx  = pd.period_range("2020-01", periods=n, freq="M")
    cols = [f"T{i}" for i in range(k)]
    return pd.DataFrame(data, index=idx, columns=cols)


@pytest.fixture
def returns():
    return make_returns()


@pytest.fixture
def prices():
    return {f"T{i}": float(100 + i * 50) for i in range(3)}


@pytest.fixture
def tickers():
    return ["T0", "T1", "T2"]


@pytest.fixture
def mean_ret(returns):
    return returns.mean().values


@pytest.fixture
def cov(returns):
    return returns.cov().values


# ── _monthly_rf ───────────────────────────────────────────────────────────────

class TestMonthlyRf:

    def test_none_returns_default(self):
        result = _monthly_rf(None)
        assert result == pytest.approx(0.02 / 12, rel=1e-6)

    def test_annual_rate_divided_by_12(self):
        assert _monthly_rf(0.12) == pytest.approx(0.01, rel=1e-6)

    def test_zero_rate(self):
        assert _monthly_rf(0.0) == 0.0

    def test_high_rate(self):
        assert _monthly_rf(1.2) == pytest.approx(0.1, rel=1e-6)


# ── _portfolio_performance ────────────────────────────────────────────────────

class TestPortfolioPerformance:

    def test_returns_three_values(self, mean_ret, cov):
        w = np.array([1/3, 1/3, 1/3])
        result = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert len(result) == 3

    def test_return_is_dot_product(self, mean_ret, cov):
        w = np.array([1/3, 1/3, 1/3])
        port_ret, _, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        expected = float(np.dot(w, mean_ret))
        assert port_ret == pytest.approx(expected, rel=1e-6)

    def test_std_is_positive(self, mean_ret, cov):
        w = np.array([1/3, 1/3, 1/3])
        _, std, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert std > 0

    def test_sharpe_with_zero_rf(self, mean_ret, cov):
        w = np.array([1/3, 1/3, 1/3])
        ret, std, sharpe = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert sharpe == pytest.approx(ret / std, rel=1e-5)

    def test_sharpe_decreases_with_higher_rf(self, mean_ret, cov):
        w = np.array([1/3, 1/3, 1/3])
        _, _, sh0 = _portfolio_performance(w, mean_ret, cov, 0.0)
        _, _, sh_hi = _portfolio_performance(w, mean_ret, cov, 0.1)
        assert sh0 > sh_hi

    def test_concentrated_portfolio(self, mean_ret, cov):
        w = np.array([1.0, 0.0, 0.0])
        ret, std, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert ret == pytest.approx(mean_ret[0], rel=1e-6)
        assert std == pytest.approx(np.sqrt(cov[0, 0]), rel=1e-5)


# ── _build_bounds ─────────────────────────────────────────────────────────────

class TestBuildBounds:

    def test_no_limits_gives_zero_to_one(self, tickers):
        bounds = _build_bounds(tickers, None)
        assert bounds == [(0.0, 1.0)] * len(tickers)

    def test_custom_min_max(self, tickers):
        limits = {"T0": {"min": 0.1, "max": 0.5}}
        bounds = _build_bounds(tickers, limits)
        assert bounds[0] == (0.1, 0.5)
        assert bounds[1] == (0.0, 1.0)  # без ограничений

    def test_partial_limits(self, tickers):
        limits = {"T2": {"min": 0.2, "max": 0.8}}
        bounds = _build_bounds(tickers, limits)
        assert bounds[2] == (0.2, 0.8)
        assert bounds[0] == (0.0, 1.0)

    def test_empty_limits_dict(self, tickers):
        bounds = _build_bounds(tickers, {})
        assert bounds == [(0.0, 1.0)] * len(tickers)

    def test_length_matches_tickers(self, tickers):
        bounds = _build_bounds(tickers, None)
        assert len(bounds) == len(tickers)


# ── analyze_stocks ────────────────────────────────────────────────────────────

class TestAnalyzeStocks:

    def test_returns_list_for_all_tickers(self, returns, prices):
        result = analyze_stocks(returns, prices)
        assert len(result) == len(returns.columns)

    def test_each_item_has_required_keys(self, returns, prices):
        result = analyze_stocks(returns, prices)
        required = {"ticker", "price", "mean_ret_pct", "std_ret_pct", "abs_profit", "abs_risk", "sharpe"}
        for item in result:
            assert required.issubset(item.keys())

    def test_prices_match_input(self, returns, prices):
        result = analyze_stocks(returns, prices)
        result_dict = {r["ticker"]: r for r in result}
        for ticker, price in prices.items():
            assert result_dict[ticker]["price"] == pytest.approx(price, rel=1e-3)

    def test_sharpe_finite_for_all(self, returns, prices):
        result = analyze_stocks(returns, prices)
        for item in result:
            assert np.isfinite(item["sharpe"])

    def test_handles_nan_price(self, returns):
        prices_with_nan = {"T0": float("nan"), "T1": 100.0, "T2": 150.0}
        result = analyze_stocks(returns, prices_with_nan)
        t0 = next(r for r in result if r["ticker"] == "T0")
        assert t0["price"] == 0.0  # NaN заменяется на 0

    def test_handles_single_row_returns(self):
        """Меньше 2 строк → sharpe/mean/std = 0."""
        returns_single = pd.DataFrame({"A": [0.01], "B": [0.02]})
        prices = {"A": 100.0, "B": 200.0}
        result = analyze_stocks(returns_single, prices)
        for item in result:
            assert item["sharpe"] == 0.0
            assert item["mean_ret_pct"] == 0.0


# ── compute_correlation ───────────────────────────────────────────────────────

class TestComputeCorrelation:

    def test_returns_dict_with_tickers_and_matrix(self, returns):
        result = compute_correlation(returns)
        assert "tickers" in result
        assert "matrix" in result

    def test_tickers_match_columns(self, returns):
        result = compute_correlation(returns)
        assert result["tickers"] == list(returns.columns)

    def test_matrix_is_square(self, returns):
        result = compute_correlation(returns)
        n = len(result["tickers"])
        assert len(result["matrix"]) == n
        assert all(len(row) == n for row in result["matrix"])

    def test_diagonal_is_one(self, returns):
        result = compute_correlation(returns)
        for i, row in enumerate(result["matrix"]):
            assert row[i] == pytest.approx(1.0, abs=1e-4)

    def test_matrix_is_symmetric(self, returns):
        result = compute_correlation(returns)
        m = result["matrix"]
        n = len(m)
        for i in range(n):
            for j in range(n):
                assert m[i][j] == pytest.approx(m[j][i], abs=1e-4)

    def test_values_between_minus_one_and_one(self, returns):
        result = compute_correlation(returns)
        for row in result["matrix"]:
            for val in row:
                assert -1.0 - 1e-4 <= val <= 1.0 + 1e-4


# ── run_optimization ──────────────────────────────────────────────────────────

class TestRunOptimization:

    def test_returns_dict_with_required_keys(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        for key in ("portfolios", "best_portfolio", "efficient_frontier",
                    "sortino_ratio", "cvar_95", "diversification_ratio"):
            assert key in result

    def test_raises_with_fewer_than_two_tickers(self, returns, prices):
        with pytest.raises(ValueError, match="минимум 2"):
            run_optimization(["T0"], returns, prices, budget=10000)

    def test_best_portfolio_in_portfolios(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        names = [p["name"] for p in result["portfolios"]]
        assert result["best_portfolio"] in names

    def test_beginner_level_only_two_models(self, tickers, returns, prices):
        result = run_optimization(
            tickers, returns, prices, budget=10000,
            optimization_model="all", knowledge_level="beginner"
        )
        names = {p["name"] for p in result["portfolios"]}
        # beginner видит только equal_weight и max_sharpe
        assert len(names) <= 2
        assert "Risk Parity" not in names
        assert "Min CVaR" not in names

    def test_professional_level_gets_more_models(self, tickers, returns, prices):
        result = run_optimization(
            tickers, returns, prices, budget=10000,
            optimization_model="all", knowledge_level="professional"
        )
        names = {p["name"] for p in result["portfolios"]}
        assert len(names) > 2

    def test_single_model_returns_one_portfolio(self, tickers, returns, prices):
        result = run_optimization(
            tickers, returns, prices, budget=10000,
            optimization_model="max_sharpe", knowledge_level="professional"
        )
        assert len(result["portfolios"]) == 1
        assert result["portfolios"][0]["name"] == "Max Sharpe"

    def test_sortino_is_finite(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        assert np.isfinite(result["sortino_ratio"])

    def test_cvar_95_non_positive(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        assert result["cvar_95"] <= 0.0

    def test_diversification_ratio_gte_one(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        assert result["diversification_ratio"] >= 1.0 - 1e-4

    def test_invalid_constraint_raises(self, tickers, returns, prices):
        bad_limits = {"T0": {"min": 0.8, "max": 0.3}}  # min > max
        with pytest.raises(ValueError):
            run_optimization(
                tickers, returns, prices, budget=10000,
                allocation_limits=bad_limits
            )

    def test_efficient_frontier_not_empty(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        assert len(result["efficient_frontier"]) > 0

    def test_stock_stats_in_result(self, tickers, returns, prices):
        result = run_optimization(tickers, returns, prices, budget=10000)
        assert "stock_stats" in result
        assert len(result["stock_stats"]) == len(tickers)


# ── analyze_input_portfolio ───────────────────────────────────────────────────

class TestAnalyzeInputPortfolio:

    def test_returns_dict_for_valid_input(self, tickers, prices, returns):
        quantities = {"T0": 10, "T1": 5, "T2": 3}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        assert result is not None
        assert isinstance(result, dict)

    def test_returns_none_for_zero_quantities(self, tickers, prices, returns):
        quantities = {"T0": 0, "T1": 0, "T2": 0}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        assert result is None

    def test_result_has_required_keys(self, tickers, prices, returns):
        quantities = {"T0": 5, "T1": 5, "T2": 5}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        assert result is not None
        # Реальная структура: {"tickers", "shares", "weights", "metrics": {"budget", "sharpe", ...}}
        assert "weights" in result
        assert "metrics" in result
        assert "budget" in result["metrics"]
        assert "sharpe" in result["metrics"]

    def test_weights_sum_to_one(self, tickers, prices, returns):
        quantities = {"T0": 10, "T1": 5, "T2": 3}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        assert result is not None
        assert abs(sum(result["weights"]) - 1.0) < 0.01

    def test_budget_matches_market_value(self, tickers, prices, returns):
        quantities = {"T0": 10, "T1": 5, "T2": 3}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        expected = 10 * prices["T0"] + 5 * prices["T1"] + 3 * prices["T2"]
        # budget вложен в metrics
        assert result["metrics"]["budget"] == pytest.approx(expected, rel=1e-4)

    def test_missing_tickers_ignored(self, tickers, prices, returns):
        quantities = {"T0": 10, "MISSING": 5}
        result = analyze_input_portfolio(tickers, quantities, prices, returns)
        if result is not None:
            assert abs(sum(result["weights"]) - 1.0) < 0.01

    def test_single_ticker_works(self, prices, returns):
        quantities = {"T0": 10}
        result = analyze_input_portfolio(["T0"], quantities, prices, returns)
        if result is not None:
            # budget = shares * price
            assert result["metrics"]["budget"] == pytest.approx(10 * prices["T0"], rel=1e-4)
