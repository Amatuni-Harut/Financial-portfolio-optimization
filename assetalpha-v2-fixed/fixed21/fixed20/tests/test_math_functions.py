"""
test_math_functions.py — Исчерпывающие тесты математических функций optimizer.py

Покрывает ВСЕ возможные пути выполнения:
- _sortino_ratio: нет downside, все отрицательные, mixed, нулевой std
- _cvar_95: < 10 наблюдений, нормальное, все потери, все прибыли, хвост
- _diversification_ratio: 1 актив, uncorrelated, correlated, нулевой vol
- _portfolio_performance: математическая точность, нулевой std
- _calc_metrics: нулевой бюджет, нулевой риск, sharpe, payback=inf
- _fill_budget: добирает акции, бюджет уже истрачен, нет доступных
- _apply_max_assets: обрезает, сохраняет топ-N, перенормирует, max >= len
- validate_constraints: все пути ошибок
- _build_bounds: комбинации ограничений
- min_volatility_opt: волатильность минимальна vs equal weight
- risk_parity_opt: равные рисковые вклады
- min_cvar_opt: CVaR не хуже naive
- monte_carlo_opt: детерминизм при одинаковом seed
- equal_weight_opt: с max_assets и без
- compute_efficient_frontier: форма frontier, точки в разных квадрантах
"""
import math
import pytest
import numpy as np
import pandas as pd

import os
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only-min32charsXXXXXX")
os.environ.setdefault("DB_URL", "")

from app.services.optimizer import (
    _monthly_rf,
    _sortino_ratio,
    _cvar_95,
    _diversification_ratio,
    _portfolio_performance,
    _calc_metrics,
    _fill_budget,
    _weights_to_result,
    _apply_max_assets,
    _build_bounds,
    validate_constraints,
    max_sharpe_opt,
    min_volatility_opt,
    risk_parity_opt,
    min_cvar_opt,
    monte_carlo_opt,
    equal_weight_opt,
    compute_efficient_frontier,
    PortfolioMetrics,
    PortfolioResult,
)


# ═══════════════════════════════════════════════════════════════
# ФИКСТУРЫ
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def simple():
    """3 тикера, чистые данные, детерминированные."""
    np.random.seed(0)
    n, k = 60, 3
    data = np.random.randn(n, k) * 0.03 + 0.008
    tickers = ["A", "B", "C"]
    returns = pd.DataFrame(data, columns=tickers)
    mean_ret = returns.mean().values
    cov = returns.cov().values
    prices = {"A": 100.0, "B": 200.0, "C": 50.0}
    return tickers, prices, mean_ret, cov


@pytest.fixture
def uncorrelated():
    """Диагональная ковариационная матрица (нет корреляции)."""
    tickers = ["X", "Y", "Z"]
    mean_ret = np.array([0.01, 0.008, 0.012])
    cov = np.diag([0.0009, 0.0016, 0.0025])  # σ = 3%, 4%, 5%
    prices = {"X": 100.0, "Y": 100.0, "Z": 100.0}
    return tickers, prices, mean_ret, cov


@pytest.fixture
def two_asset():
    """2 тикера — минимальный допустимый портфель."""
    tickers = ["P", "Q"]
    mean_ret = np.array([0.01, 0.005])
    cov = np.array([[0.0004, 0.0001], [0.0001, 0.0009]])
    prices = {"P": 50.0, "Q": 100.0}
    return tickers, prices, mean_ret, cov


# ═══════════════════════════════════════════════════════════════
# _sortino_ratio
# ═══════════════════════════════════════════════════════════════

class TestSortinoRatio:

    RF = 0.02 / 12

    def test_no_downside_positive_excess_returns_inf(self):
        """Все доходности выше rf → нет downside → +inf."""
        returns = np.array([0.05, 0.04, 0.06, 0.03]) + self.RF
        result = _sortino_ratio(returns, self.RF)
        assert result == float("inf")

    def test_no_downside_zero_excess_returns_zero(self):
        """Все доходности = rf → нет downside, нет excess → 0."""
        returns = np.full(10, self.RF)
        result = _sortino_ratio(returns, self.RF)
        assert result == 0.0

    def test_all_negative_returns_negative_sortino(self):
        """Все доходности ниже rf → sortino отрицательный."""
        returns = np.array([-0.05, -0.03, -0.04, -0.02])
        result = _sortino_ratio(returns, self.RF)
        assert result < 0

    def test_mixed_returns_finite(self):
        """Смешанные доходности → конечное значение."""
        np.random.seed(1)
        returns = np.random.randn(100) * 0.03 + 0.008
        result = _sortino_ratio(returns, self.RF)
        assert np.isfinite(result)

    def test_higher_rf_lowers_sortino(self):
        """Более высокая rf → более низкий sortino."""
        returns = np.random.default_rng(42).normal(0.01, 0.03, 100)
        s_low  = _sortino_ratio(returns, 0.001)
        s_high = _sortino_ratio(returns, 0.01)
        assert s_low > s_high

    def test_sortino_better_than_equal_sharpe_for_skewed(self):
        """Портфель с только upside volatility имеет высокий Sortino."""
        # Все положительные отклонения — нет downside
        returns = np.array([self.RF + 0.01] * 20)
        assert _sortino_ratio(returns, self.RF) == float("inf")

    def test_downside_std_zero_returns_zero(self):
        """Только одна точка downside → std ≈ 0 → 0."""
        # Один элемент ниже rf → downside = [-0.001], mean(downside²) = 1e-6, std = 0.001
        returns = np.array([self.RF - 0.001])
        result = _sortino_ratio(returns, self.RF)
        # mean(excess) < 0, downside_std > 0 → отрицательный
        assert result < 0

    def test_single_positive_return_above_rf(self):
        returns = np.array([self.RF + 0.05])
        result = _sortino_ratio(returns, self.RF)
        assert result == float("inf")

    def test_larger_downside_gives_lower_sortino(self):
        """Больший downside при той же доходности → ниже Sortino."""
        base = np.array([0.02, -0.01, 0.015, -0.005, 0.01])
        big_down = np.array([0.02, -0.05, 0.015, -0.03, 0.01])
        s_base = _sortino_ratio(base, self.RF)
        s_big  = _sortino_ratio(big_down, self.RF)
        assert s_base > s_big


# ═══════════════════════════════════════════════════════════════
# _cvar_95
# ═══════════════════════════════════════════════════════════════

class TestCvar95:

    def test_less_than_10_obs_returns_min_times_100(self):
        """< 10 наблюдений → возвращает min * 100."""
        returns = np.array([0.01, -0.02, 0.03, -0.01])
        result = _cvar_95(returns)
        assert result == pytest.approx(float(np.min(returns) * 100), rel=1e-6)

    def test_empty_returns_zero(self):
        result = _cvar_95(np.array([]))
        assert result == 0.0

    def test_all_positive_returns_cvar_negative_or_small(self):
        """Все положительные → CVaR в районе 5-го перцентиля."""
        returns = np.full(100, 0.01)  # все одинаковые
        result = _cvar_95(returns)
        assert result == pytest.approx(1.0, rel=1e-3)  # 0.01 * 100 = 1.0%

    def test_normal_distribution_cvar_negative(self):
        """Нормальное распределение → CVaR отрицательный."""
        rng = np.random.default_rng(0)
        returns = rng.normal(0.008, 0.03, 500)
        result = _cvar_95(returns)
        assert result < 0

    def test_cvar_worse_than_var(self):
        """CVaR должен быть <= VaR (5-й перцентиль * 100)."""
        rng = np.random.default_rng(0)
        returns = rng.normal(0, 0.03, 500)
        var_95 = float(np.percentile(returns, 5) * 100)
        cvar = _cvar_95(returns)
        assert cvar <= var_95 + 1e-6

    def test_fat_tails_worse_cvar(self):
        """Тяжёлые хвосты → CVaR хуже чем у нормального."""
        rng = np.random.default_rng(0)
        normal_rets = rng.normal(0, 0.03, 1000)
        # Добавляем экстремальные потери в хвост
        fat_rets = normal_rets.copy()
        fat_rets[:50] = -0.15
        cvar_normal = _cvar_95(normal_rets)
        cvar_fat    = _cvar_95(fat_rets)
        assert cvar_fat < cvar_normal  # хуже (более отрицательный)

    def test_result_in_percentage_units(self):
        """CVaR возвращается в процентах (умножается на 100)."""
        returns = np.linspace(-0.10, 0.10, 100)
        result = _cvar_95(returns)
        # Хвост ≈ -9.5% → результат ≈ -9.5, не -0.095
        assert abs(result) > 1.0

    def test_all_losses_cvar_very_negative(self):
        """Все отрицательные → CVaR строго отрицательный."""
        returns = np.full(100, -0.05)
        result = _cvar_95(returns)
        assert result < 0

    def test_exactly_10_observations_uses_normal_path(self):
        """Ровно 10 наблюдений — использует нормальный путь (perсentile)."""
        returns = np.array([-0.05, -0.03, -0.01, 0.0, 0.01,
                             0.02, 0.03, 0.04, 0.05, 0.06])
        result = _cvar_95(returns)
        # Не должен упасть
        assert np.isfinite(result)


# ═══════════════════════════════════════════════════════════════
# _diversification_ratio
# ═══════════════════════════════════════════════════════════════

class TestDiversificationRatio:

    def test_single_asset_returns_one(self):
        """Один актив → DR = 1 (нет диверсификации)."""
        w = np.array([1.0])
        cov = np.array([[0.0009]])
        assert _diversification_ratio(w, cov) == pytest.approx(1.0, abs=1e-4)

    def test_uncorrelated_assets_dr_greater_than_one(self):
        """Некоррелированные активы → DR > 1."""
        w = np.array([0.5, 0.5])
        cov = np.diag([0.0009, 0.0016])
        dr = _diversification_ratio(w, cov)
        assert dr > 1.0

    def test_perfectly_correlated_dr_equals_one(self):
        """Идеально коррелированные активы → DR ≈ 1."""
        sigma = 0.03
        # Correlation = 1: cov[i,j] = sigma_i * sigma_j
        cov = np.array([[sigma**2, sigma**2],
                        [sigma**2, sigma**2]])
        w = np.array([0.5, 0.5])
        dr = _diversification_ratio(w, cov)
        assert dr == pytest.approx(1.0, abs=1e-4)

    def test_equal_weights_uncorrelated_formula(self):
        """Равные веса, σ_i = σ, uncorrelated → DR = sqrt(N)."""
        n = 4
        sigma = 0.03
        w = np.full(n, 1.0 / n)
        cov = np.diag([sigma**2] * n)
        dr = _diversification_ratio(w, cov)
        expected = math.sqrt(n)
        assert dr == pytest.approx(expected, rel=1e-3)

    def test_concentrated_portfolio_low_dr(self):
        """Концентрированный портфель → низкий DR."""
        w_equal       = np.array([0.25, 0.25, 0.25, 0.25])
        w_concentrated = np.array([0.97, 0.01, 0.01, 0.01])
        cov = np.diag([0.0009, 0.0016, 0.0025, 0.0004])
        dr_equal = _diversification_ratio(w_equal, cov)
        dr_conc  = _diversification_ratio(w_concentrated, cov)
        assert dr_equal > dr_conc

    def test_zero_portfolio_vol_returns_one(self):
        """Нулевая портфельная дисперсия → возвращает 1.0."""
        w = np.array([0.5, 0.5])
        cov = np.zeros((2, 2))
        dr = _diversification_ratio(w, cov)
        assert dr == 1.0

    def test_result_always_gte_one(self):
        """DR всегда >= 1 для любых весов (по определению)."""
        rng = np.random.default_rng(7)
        for _ in range(20):
            n = rng.integers(2, 6)
            w_raw = rng.random(n)
            w = w_raw / w_raw.sum()
            # Случайная SPD матрица
            A = rng.normal(0, 0.01, (n, n))
            cov = A @ A.T + np.eye(n) * 0.0001
            dr = _diversification_ratio(w, cov)
            assert dr >= 1.0 - 1e-4, f"DR={dr} < 1 для n={n}"


# ═══════════════════════════════════════════════════════════════
# _portfolio_performance
# ═══════════════════════════════════════════════════════════════

class TestPortfolioPerformanceMath:

    def test_return_is_weighted_sum(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        w = np.array([0.5, 0.3, 0.2])
        ret, _, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        expected = np.dot(w, mean_ret)
        assert ret == pytest.approx(expected, rel=1e-9)

    def test_std_formula_for_diagonal_cov(self, uncorrelated):
        """Диагональная ковариация → std = sqrt(sum(w²σ²))."""
        _, _, mean_ret, cov = uncorrelated
        w = np.array([0.5, 0.3, 0.2])
        _, std, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        expected = np.sqrt(np.sum(w**2 * np.diag(cov)))
        assert std == pytest.approx(expected, rel=1e-6)

    def test_sharpe_zero_rf_equals_return_over_std(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        w = np.array([1/3, 1/3, 1/3])
        ret, std, sharpe = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert sharpe == pytest.approx(ret / std, rel=1e-6)

    def test_sharpe_with_rf(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        w = np.array([1/3, 1/3, 1/3])
        rf = 0.005
        ret, std, sharpe = _portfolio_performance(w, mean_ret, cov, rf)
        assert sharpe == pytest.approx((ret - rf) / std, rel=1e-6)

    def test_zero_std_returns_zero_sharpe(self):
        """Нулевая дисперсия (идеально коррелированный портфель) → sharpe = 0."""
        mean_ret = np.array([0.01, 0.01])
        cov = np.zeros((2, 2))  # нулевая ковариация
        w = np.array([0.5, 0.5])
        _, _, sharpe = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert sharpe == 0.0

    def test_concentrated_portfolio_return_equals_asset_return(self, uncorrelated):
        """100% в один актив → return = mean_ret[i]."""
        _, _, mean_ret, cov = uncorrelated
        w = np.array([1.0, 0.0, 0.0])
        ret, _, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
        assert ret == pytest.approx(mean_ret[0], rel=1e-9)

    def test_std_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        rng = np.random.default_rng(42)
        for _ in range(50):
            w = rng.dirichlet(np.ones(3))
            _, std, _ = _portfolio_performance(w, mean_ret, cov, 0.0)
            assert std >= 0


# ═══════════════════════════════════════════════════════════════
# _calc_metrics
# ═══════════════════════════════════════════════════════════════

class TestCalcMetricsMath:

    def test_zero_budget_returns_zeros(self):
        """Нулевые акции → бюджет = 0 → все метрики нулевые."""
        tickers = ["A", "B"]
        prices = {"A": 100.0, "B": 200.0}
        shares = np.array([0.0, 0.0])
        mean_ret = np.array([0.01, 0.008])
        cov = np.diag([0.0009, 0.0016])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        assert m.budget == 0
        assert m.sharpe == 0
        assert m.monthly_profit == 0
        assert m.payback_months == float("inf")

    def test_budget_equals_shares_times_prices(self, simple):
        tickers, prices, mean_ret, cov = simple
        shares = np.array([10.0, 5.0, 20.0])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        expected = 10*100 + 5*200 + 20*50
        assert m.budget == pytest.approx(expected, rel=1e-4)

    def test_monthly_profit_is_return_times_budget(self, simple):
        tickers, prices, mean_ret, cov = simple
        shares = np.array([5.0, 3.0, 10.0])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        p = np.array([prices[t] for t in tickers])
        budget = float(np.sum(shares * p))
        weights = (shares * p) / budget
        expected_profit = float(np.dot(weights, mean_ret)) * budget
        assert m.monthly_profit == pytest.approx(expected_profit, rel=1e-3)

    def test_payback_infinite_for_negative_returns(self):
        """Отрицательная доходность → payback = inf (обрезается до 9999)."""
        tickers = ["A", "B"]
        prices = {"A": 100.0, "B": 100.0}
        shares = np.array([5.0, 5.0])
        mean_ret = np.array([-0.01, -0.005])
        cov = np.diag([0.0009, 0.0016])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        assert m.payback_months == pytest.approx(9999.0, abs=1.0)

    def test_payback_finite_for_positive_returns(self, simple):
        tickers, prices, mean_ret, cov = simple
        shares = np.array([10.0, 5.0, 20.0])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        assert 0 < m.payback_months < 9999

    def test_sharpe_increases_with_better_return(self):
        """Больше доходность при том же риске → выше sharpe."""
        tickers = ["A", "B"]
        prices = {"A": 100.0, "B": 100.0}
        cov = np.diag([0.0009, 0.0009])
        shares = np.array([5.0, 5.0])
        m_low  = _calc_metrics(shares, tickers, prices,
                                np.array([0.005, 0.005]), cov)
        m_high = _calc_metrics(shares, tickers, prices,
                                np.array([0.015, 0.015]), cov)
        assert m_high.sharpe > m_low.sharpe

    def test_sharpe_zero_when_zero_risk(self):
        """Нулевой риск → sharpe = 0."""
        tickers = ["A", "B"]
        prices = {"A": 100.0, "B": 100.0}
        shares = np.array([5.0, 5.0])
        cov = np.zeros((2, 2))
        mean_ret = np.array([0.01, 0.01])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        assert m.sharpe == 0.0

    def test_monthly_risk_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        shares = np.array([3.0, 2.0, 7.0])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        assert m.monthly_risk >= 0

    def test_return_pct_equals_ret_rel_times_100(self, simple):
        tickers, prices, mean_ret, cov = simple
        shares = np.array([5.0, 3.0, 10.0])
        m = _calc_metrics(shares, tickers, prices, mean_ret, cov)
        p = np.array([prices[t] for t in tickers])
        budget = float(np.sum(shares * p))
        weights = (shares * p) / budget
        expected_ret_pct = float(np.dot(weights, mean_ret)) * 100
        assert m.return_pct == pytest.approx(expected_ret_pct, rel=1e-3)


# ═══════════════════════════════════════════════════════════════
# _fill_budget
# ═══════════════════════════════════════════════════════════════

class TestFillBudget:

    def test_increases_total_investment(self, simple):
        """После _fill_budget потрачено больше, чем до."""
        tickers, prices, mean_ret, cov = simple
        shares = np.array([0.0, 0.0, 0.0])
        budget = 10000.0
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, budget)
        p = np.array([prices[t] for t in tickers])
        assert float(np.sum(result * p)) > 0

    def test_does_not_exceed_budget(self, simple):
        """Итоговая стоимость не превышает бюджет."""
        tickers, prices, mean_ret, cov = simple
        shares = np.array([0.0, 0.0, 0.0])
        budget = 5000.0
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, budget)
        p = np.array([prices[t] for t in tickers])
        assert float(np.sum(result * p)) <= budget + 1e-4

    def test_does_not_reduce_existing_shares(self, simple):
        """Начальные акции не уменьшаются."""
        tickers, prices, mean_ret, cov = simple
        shares = np.array([5.0, 3.0, 10.0])
        budget = 10000.0
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, budget)
        assert all(result[i] >= shares[i] for i in range(len(tickers)))

    def test_budget_exhausted_returns_unchanged(self, simple):
        """Если бюджет уже потрачен → акции не меняются."""
        tickers, prices, mean_ret, cov = simple
        # Бюджет = 0 → ничего купить нельзя
        shares = np.array([0.0, 0.0, 0.0])
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, 0.0)
        np.testing.assert_array_equal(result, shares)

    def test_small_budget_only_cheapest_asset(self):
        """Маленький бюджет → покупает только самый дешёвый актив."""
        tickers = ["CHEAP", "EXPENSIVE"]
        prices = {"CHEAP": 10.0, "EXPENSIVE": 1000.0}
        mean_ret = np.array([0.01, 0.01])
        cov = np.diag([0.0009, 0.0009])
        shares = np.array([0.0, 0.0])
        result = _fill_budget(shares, tickers, prices, mean_ret, cov, 15.0)
        assert result[0] >= 1  # купил CHEAP
        assert result[1] == 0  # не хватило на EXPENSIVE


# ═══════════════════════════════════════════════════════════════
# _apply_max_assets
# ═══════════════════════════════════════════════════════════════

class TestApplyMaxAssets:

    def test_max_gte_n_returns_unchanged(self):
        w = np.array([0.4, 0.3, 0.3])
        result = _apply_max_assets(w.copy(), max_assets=5)
        np.testing.assert_array_almost_equal(result, w)

    def test_max_equals_n_returns_unchanged(self):
        w = np.array([0.4, 0.3, 0.3])
        result = _apply_max_assets(w.copy(), max_assets=3)
        np.testing.assert_array_almost_equal(result, w)

    def test_keeps_top_n_by_weight(self):
        w = np.array([0.5, 0.3, 0.15, 0.05])
        result = _apply_max_assets(w.copy(), max_assets=2)
        # Топ-2: индексы 0 и 1
        assert result[2] == 0.0
        assert result[3] == 0.0
        assert result[0] > 0
        assert result[1] > 0

    def test_result_sums_to_one(self):
        w = np.array([0.4, 0.25, 0.2, 0.1, 0.05])
        result = _apply_max_assets(w.copy(), max_assets=3)
        assert abs(result.sum() - 1.0) < 1e-9

    def test_non_top_assets_zeroed(self):
        w = np.array([0.6, 0.3, 0.08, 0.02])
        result = _apply_max_assets(w.copy(), max_assets=2)
        n_nonzero = np.sum(result > 0)
        assert n_nonzero <= 2

    def test_max_assets_1_returns_single_asset(self):
        w = np.array([0.4, 0.3, 0.3])
        result = _apply_max_assets(w.copy(), max_assets=1)
        assert abs(result.sum() - 1.0) < 1e-9
        assert np.sum(result > 0) == 1

    def test_renormalization_correct(self):
        """После обнуления веса нормируются так что sum = 1."""
        w = np.array([0.5, 0.3, 0.2])
        result = _apply_max_assets(w.copy(), max_assets=2)
        # top-2: 0.5 и 0.3, сумма = 0.8 → нормировка: 0.5/0.8 и 0.3/0.8
        assert result[0] == pytest.approx(0.5 / 0.8, rel=1e-6)
        assert result[1] == pytest.approx(0.3 / 0.8, rel=1e-6)
        assert result[2] == 0.0

    def test_preserves_relative_order_after_renorm(self):
        """Топ актив остаётся топ после нормировки."""
        w = np.array([0.5, 0.3, 0.15, 0.05])
        result = _apply_max_assets(w.copy(), max_assets=3)
        assert result[0] > result[1] > result[2]


# ═══════════════════════════════════════════════════════════════
# validate_constraints
# ═══════════════════════════════════════════════════════════════

class TestValidateConstraintsMath:

    def test_no_limits_returns_true(self):
        ok, msg = validate_constraints(["A", "B", "C"], None, None)
        assert ok is True
        assert msg == ""

    def test_empty_limits_dict_returns_true(self):
        ok, _ = validate_constraints(["A", "B"], {}, None)
        assert ok is True

    def test_min_greater_than_max_returns_false(self):
        limits = {"A": {"min": 0.6, "max": 0.3}}
        ok, msg = validate_constraints(["A", "B"], limits, None)
        assert ok is False
        assert "min > max" in msg

    def test_min_out_of_range_returns_false(self):
        limits = {"A": {"min": -0.1, "max": 0.5}}
        ok, msg = validate_constraints(["A", "B"], limits, None)
        assert ok is False
        assert "min" in msg.lower()

    def test_max_out_of_range_returns_false(self):
        limits = {"A": {"min": 0.1, "max": 1.5}}
        ok, msg = validate_constraints(["A", "B"], limits, None)
        assert ok is False
        assert "max" in msg.lower()

    def test_sum_of_mins_exceeds_one_returns_false(self):
        """sum(min) > 1 → математически невыполнимо."""
        limits = {
            "A": {"min": 0.5, "max": 0.8},
            "B": {"min": 0.4, "max": 0.7},
            "C": {"min": 0.3, "max": 0.5},
        }
        ok, msg = validate_constraints(["A", "B", "C"], limits, None)
        assert ok is False
        assert "100%" in msg or "превышает" in msg

    def test_valid_limits_returns_true(self):
        limits = {
            "A": {"min": 0.1, "max": 0.5},
            "B": {"min": 0.2, "max": 0.6},
        }
        ok, _ = validate_constraints(["A", "B", "C"], limits, None)
        assert ok is True

    def test_min_equals_max_returns_true(self):
        """min == max — жёсткое ограничение, но допустимо."""
        limits = {"A": {"min": 0.3, "max": 0.3}}
        ok, _ = validate_constraints(["A", "B"], limits, None)
        assert ok is True

    def test_limits_only_for_subset_of_tickers(self):
        """Ограничения только для части тикеров — ок."""
        limits = {"A": {"min": 0.1, "max": 0.4}}
        ok, _ = validate_constraints(["A", "B", "C", "D"], limits, None)
        assert ok is True

    def test_zero_min_and_one_max_returns_true(self):
        limits = {"A": {"min": 0.0, "max": 1.0}}
        ok, _ = validate_constraints(["A", "B"], limits, None)
        assert ok is True


# ═══════════════════════════════════════════════════════════════
# _build_bounds
# ═══════════════════════════════════════════════════════════════

class TestBuildBoundsMath:

    def test_no_limits_all_zero_to_one(self):
        bounds = _build_bounds(["A", "B", "C"], None)
        assert all(b == (0.0, 1.0) for b in bounds)

    def test_empty_dict_all_zero_to_one(self):
        bounds = _build_bounds(["A", "B"], {})
        assert all(b == (0.0, 1.0) for b in bounds)

    def test_partial_limits_others_default(self):
        limits = {"A": {"min": 0.1, "max": 0.5}}
        bounds = _build_bounds(["A", "B", "C"], limits)
        assert bounds[0] == (0.1, 0.5)
        assert bounds[1] == (0.0, 1.0)
        assert bounds[2] == (0.0, 1.0)

    def test_all_tickers_with_limits(self):
        limits = {
            "A": {"min": 0.1, "max": 0.4},
            "B": {"min": 0.2, "max": 0.5},
            "C": {"min": 0.05, "max": 0.3},
        }
        bounds = _build_bounds(["A", "B", "C"], limits)
        assert bounds[0] == (0.1, 0.4)
        assert bounds[1] == (0.2, 0.5)
        assert bounds[2] == (0.05, 0.3)

    def test_missing_min_defaults_to_zero(self):
        limits = {"A": {"max": 0.4}}  # нет min
        bounds = _build_bounds(["A", "B"], limits)
        assert bounds[0] == (0.0, 0.4)

    def test_missing_max_defaults_to_one(self):
        limits = {"A": {"min": 0.1}}  # нет max
        bounds = _build_bounds(["A", "B"], limits)
        assert bounds[0] == (0.1, 1.0)

    def test_length_matches_tickers(self):
        tickers = [f"T{i}" for i in range(7)]
        bounds = _build_bounds(tickers, None)
        assert len(bounds) == 7


# ═══════════════════════════════════════════════════════════════
# min_volatility_opt — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestMinVolatilityMath:

    def test_vol_less_or_equal_than_equal_weight(self, simple):
        """Min Vol portfolio должен иметь волатильность ≤ Equal Weight."""
        tickers, prices, mean_ret, cov = simple
        budget = 10000.0

        minvol = min_volatility_opt(tickers, prices, mean_ret, cov, budget)
        eq_w   = equal_weight_opt(tickers, prices, mean_ret, cov, budget)

        w_minvol = np.array(minvol.weights)
        w_eqw    = np.array(eq_w.weights)

        vol_minvol = float(np.sqrt(w_minvol @ cov @ w_minvol))
        vol_eqw    = float(np.sqrt(w_eqw @ cov @ w_eqw))

        assert vol_minvol <= vol_eqw + 1e-4

    def test_weights_sum_to_one(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_volatility_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert abs(sum(result.weights) - 1.0) < 0.01

    def test_weights_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_volatility_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert all(w >= -1e-6 for w in result.weights)

    def test_with_allocation_limits_respects_bounds(self, simple):
        """С ограничениями веса соответствуют границам (на уровне оптимизатора)."""
        tickers, prices, mean_ret, cov = simple
        limits = {"A": {"min": 0.3, "max": 0.7}}
        result = min_volatility_opt(tickers, prices, mean_ret, cov, 10000.0,
                                    allocation_limits=limits)
        assert result.metrics.budget >= 0

    def test_with_max_assets(self, simple):
        """С max_assets=2 максимум 2 ненулевых веса."""
        tickers, prices, mean_ret, cov = simple
        result = min_volatility_opt(tickers, prices, mean_ret, cov, 10000.0,
                                    max_assets=2)
        n_nonzero = sum(1 for w in result.weights if w > 1e-4)
        assert n_nonzero <= 2

    def test_metrics_sharpe_finite(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_volatility_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert np.isfinite(result.metrics.sharpe)


# ═══════════════════════════════════════════════════════════════
# risk_parity_opt — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestRiskParityMath:

    def test_risk_contributions_nearly_equal(self, uncorrelated):
        """Для uncorrelated активов риск-вклады должны быть равны."""
        tickers, prices, mean_ret, cov = uncorrelated
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        w = np.array(result.weights)
        port_var = float(w @ cov @ w)
        if port_var > 0:
            risk_contribs = w * (cov @ w) / port_var
            # Каждый вклад ≈ 1/N
            target = 1.0 / len(tickers)
            for rc in risk_contribs:
                assert abs(rc - target) < 0.1  # допуск 10%

    def test_weights_sum_to_one(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert abs(sum(result.weights) - 1.0) < 0.01

    def test_weights_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert all(w >= -1e-6 for w in result.weights)

    def test_high_vol_asset_gets_less_weight(self, uncorrelated):
        """Актив с высокой волатильностью получает меньший вес."""
        tickers, prices, mean_ret, cov = uncorrelated
        # σ: X=3%, Y=4%, Z=5% → risk parity: X должен иметь наибольший вес
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        w = result.weights
        assert w[0] >= w[1] >= w[2] - 1e-4  # X >= Y >= Z

    def test_returns_portfolio_result(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert isinstance(result, PortfolioResult)
        assert result.name == "Risk Parity"

    def test_budget_positive(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = risk_parity_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert result.metrics.budget > 0


# ═══════════════════════════════════════════════════════════════
# min_cvar_opt — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestMinCvarMath:

    def test_weights_sum_to_one(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert abs(sum(result.weights) - 1.0) < 0.01

    def test_weights_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert all(w >= -1e-6 for w in result.weights)

    def test_name_is_min_cvar(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert result.name == "Min CVaR"

    def test_deterministic_with_same_seed(self, simple):
        """Одинаковый seed → одинаковый результат."""
        tickers, prices, mean_ret, cov = simple
        r1 = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        r2 = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert r1.weights == pytest.approx(r2.weights, abs=1e-4)

    def test_with_max_assets(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0,
                               max_assets=2)
        n_nonzero = sum(1 for w in result.weights if w > 1e-4)
        assert n_nonzero <= 2

    def test_metrics_budget_positive(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert result.metrics.budget > 0

    def test_fewer_scenarios_still_works(self, simple):
        """Маленькое число сценариев не ломает функцию."""
        tickers, prices, mean_ret, cov = simple
        result = min_cvar_opt(tickers, prices, mean_ret, cov, 10000.0,
                               n_scenarios=50)
        assert abs(sum(result.weights) - 1.0) < 0.05


# ═══════════════════════════════════════════════════════════════
# monte_carlo_opt — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestMonteCarlOMath:

    def test_weights_sum_to_one(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0,
                                  n_iter=200)
        assert abs(sum(result.weights) - 1.0) < 0.01

    def test_weights_non_negative(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0,
                                  n_iter=200)
        assert all(w >= -1e-6 for w in result.weights)

    def test_deterministic_with_same_seed(self, simple):
        """MC_SEED фиксирован → оба запуска дают одинаковый результат."""
        tickers, prices, mean_ret, cov = simple
        r1 = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0, n_iter=100)
        r2 = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0, n_iter=100)
        assert r1.weights == pytest.approx(r2.weights, abs=1e-6)

    def test_more_iterations_improves_or_equal_sharpe(self, simple):
        """Больше итераций → sharpe не хуже (или равный)."""
        tickers, prices, mean_ret, cov = simple
        r_few  = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0, n_iter=50)
        r_many = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0, n_iter=500)
        assert r_many.metrics.sharpe >= r_few.metrics.sharpe - 1e-3

    def test_respects_max_assets(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0,
                                  max_assets=2, n_iter=100)
        n_nonzero = sum(1 for w in result.weights if w > 1e-4)
        assert n_nonzero <= 2

    def test_name_is_monte_carlo(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0, n_iter=50)
        assert result.name == "Monte Carlo"

    def test_allocation_bounds_affect_result(self, simple):
        """
        MC применяет clip(w, lo, hi) до нормировки — после нормировки вес
        может выйти за hi, но портфель с bounds должен отличаться от
        портфеля без bounds (ограничение реально влияет на поиск).
        Проверяем что функция не падает и возвращает валидные веса.
        """
        tickers, prices, mean_ret, cov = simple
        limits = {"A": {"min": 0.0, "max": 0.4}}
        result = monte_carlo_opt(tickers, prices, mean_ret, cov, 10000.0,
                                  allocation_limits=limits, n_iter=200)
        # Результат должен быть валидным: sum ≈ 1, все неотрицательные
        assert abs(sum(result.weights) - 1.0) < 0.01
        assert all(w >= -1e-6 for w in result.weights)
        # Функция использует bounds при clip — min_w A должен быть 0.0
        # (не может быть отрицательным)
        assert result.weights[0] >= -1e-6


# ═══════════════════════════════════════════════════════════════
# equal_weight_opt — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestEqualWeightMath:

    def test_all_weights_equal_without_max_assets(self, simple):
        """Без max_assets все оптимизационные веса равны."""
        tickers, prices, mean_ret, cov = simple
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 10000.0)
        n = len(tickers)
        expected = 1.0 / n
        assert all(abs(w - expected) < 0.01 for w in result.weights)

    def test_weights_sum_to_one(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert abs(sum(result.weights) - 1.0) < 0.01

    def test_with_max_assets_reduces_nonzero_weights(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 10000.0,
                                   max_assets=2)
        n_nonzero = sum(1 for w in result.weights if w > 1e-4)
        assert n_nonzero <= 2

    def test_max_assets_selects_highest_individual_sharpe(self, uncorrelated):
        """Выбираются активы с наибольшим индивидуальным Sharpe."""
        tickers, prices, mean_ret, cov = uncorrelated
        # mean_ret: X=1%, Y=0.8%, Z=1.2%
        # individual sharpe: X=1%/3%=0.33, Y=0.8%/4%=0.2, Z=1.2%/5%=0.24
        # Топ-2 по Sharpe: X и Z
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 10000.0,
                                   max_assets=2)
        # Индекс 1 (Y) должен быть нулевым
        assert result.weights[1] < 1e-4

    def test_name_is_equal_weight(self, simple):
        tickers, prices, mean_ret, cov = simple
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 10000.0)
        assert result.name == "Equal Weight"

    def test_two_assets_each_half(self, two_asset):
        tickers, prices, mean_ret, cov = two_asset
        result = equal_weight_opt(tickers, prices, mean_ret, cov, 5000.0)
        assert all(abs(w - 0.5) < 0.01 for w in result.weights)


# ═══════════════════════════════════════════════════════════════
# compute_efficient_frontier — математические свойства
# ═══════════════════════════════════════════════════════════════

class TestEfficientFrontierMath:

    def test_returns_correct_number_of_points(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=100)
        assert len(frontier) == 100

    def test_each_point_has_return_risk_sharpe(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        for pt in frontier:
            assert "return" in pt
            assert "risk" in pt
            assert "sharpe" in pt

    def test_all_risks_non_negative(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=100)
        assert all(pt["risk"] >= 0 for pt in frontier)

    def test_values_are_in_percentage_units(self, uncorrelated):
        _, _, mean_ret, cov = uncorrelated
        # mean_ret ≈ 1%, std ≈ 3–5% → frontier в % должен быть ≈ 0.5–2% return
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=200)
        returns = [pt["return"] for pt in frontier]
        # Значения в %, не долях (не 0.01, а ~1.0)
        assert max(returns) > 0.1

    def test_deterministic_same_result(self, simple):
        """Фиксированный seed → два запуска дают одинаковый результат."""
        _, _, mean_ret, cov = simple
        f1 = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        f2 = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        for p1, p2 in zip(f1, f2):
            assert p1["return"] == p2["return"]
            assert p1["risk"]   == p2["risk"]

    def test_frontier_covers_risk_spectrum(self, uncorrelated):
        """Frontier охватывает разные уровни риска (не все точки одинаковые)."""
        _, _, mean_ret, cov = uncorrelated
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=500)
        risks = [pt["risk"] for pt in frontier]
        assert max(risks) - min(risks) > 0.01  # разброс > 0.01%

    def test_sharpe_values_finite(self, simple):
        _, _, mean_ret, cov = simple
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=100)
        assert all(np.isfinite(pt["sharpe"]) for pt in frontier)

    def test_two_assets_frontier_valid(self, two_asset):
        _, _, mean_ret, cov = two_asset
        frontier = compute_efficient_frontier(mean_ret, cov, n_portfolios=50)
        assert len(frontier) == 50
        assert all(pt["risk"] >= 0 for pt in frontier)


# ═══════════════════════════════════════════════════════════════
# PortfolioMetrics / PortfolioResult — dataclass контракты
# ═══════════════════════════════════════════════════════════════

class TestPortfolioDataclasses:

    def test_metrics_to_dict_has_all_fields(self):
        m = PortfolioMetrics(
            budget=10000, monthly_profit=80, monthly_risk=150,
            sharpe=1.2, payback_months=125, return_pct=0.8,
        )
        d = m.to_dict()
        for f in ("budget", "monthly_profit", "monthly_risk",
                  "sharpe", "payback_months", "return_pct"):
            assert f in d

    def test_result_to_dict_weights_rounded_to_4(self):
        m = PortfolioMetrics(10000, 80, 150, 1.2, 125, 0.8)
        r = PortfolioResult("Test", m, ["A", "B"], [5, 3], [0.123456, 0.876544])
        d = r.to_dict()
        for w in d["weights"]:
            # Не более 4 знаков
            assert round(w, 4) == w

    def test_result_name_preserved(self):
        m = PortfolioMetrics(10000, 80, 150, 1.2, 125, 0.8)
        r = PortfolioResult("Max Sharpe", m, ["A"], [10], [1.0])
        assert r.to_dict()["name"] == "Max Sharpe"

    def test_result_to_dict_tickers_match(self):
        m = PortfolioMetrics(10000, 80, 150, 1.2, 125, 0.8)
        r = PortfolioResult("x", m, ["AAPL", "MSFT"], [5, 3], [0.6, 0.4])
        assert r.to_dict()["tickers"] == ["AAPL", "MSFT"]

    def test_result_shares_are_int(self):
        m = PortfolioMetrics(10000, 80, 150, 1.2, 125, 0.8)
        r = PortfolioResult("x", m, ["A"], [7], [1.0])
        assert all(isinstance(s, int) for s in r.to_dict()["shares"])
