"""
routers/optimize.py — Эндпоинт оптимизации портфеля. AssetAlpha v14.0

Изменения v14:
- _executor УДАЛЁН как модульная переменная (была утечка при --workers N)
- Executor берётся из request.app.state.executor (управляется lifespan в main.py)
- knowledge_level читается из JWT через get_current_level (не app.state)
- Формула аннуализации: (1 + r_monthly)^12 - 1 (compound — из v13.1)
"""
import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request, Header, Depends
from typing import Optional

from app.routers.markets import _CURRENCY_RATES, _CURRENCY_SYMBOLS
from app.routers.auth import get_current_user, get_current_level
from app.models import KnowledgeLevel, OptimizeRequest
from app.services import data_service, optimizer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Optimization"])


@router.post("/optimize")
async def optimize(
    request: Request,
    body: OptimizeRequest,
    x_settings_currency: Optional[str] = Header(default="usd"),
    current_user:  Optional[str]  = Depends(get_current_user),
    current_level: KnowledgeLevel = Depends(get_current_level),
):
    """
    Оптимизирует портфель по заданным тикерам и параметрам.

    knowledge_level берётся из JWT (per-user), не из app.state.
    Executor берётся из app.state (управляется lifespan) — нет утечки при multi-worker.
    """
    effective_level = body.knowledge_level if current_user is None else current_level
    is_pro = (effective_level == KnowledgeLevel.professional)

    tickers = [a.ticker for a in body.assets]

    logger.info(
        f"Optimize: user={current_user or 'anon'}, tickers={tickers}, "
        f"model={body.optimization_model}, budget={body.budget}, level={effective_level}"
    )

    # Валидация количества акций
    for asset in body.assets:
        if not asset.quantity or asset.quantity <= 0:
            raise HTTPException(
                status_code=422,
                detail=f"Укажите количество акций для {asset.ticker} (quantity > 0)",
            )

    alloc_limits = None
    if body.allocation_limits:
        # Validate min < max for each ticker before passing to optimizer
        for ticker, lim in body.allocation_limits.items():
            if lim.min >= lim.max:
                raise HTTPException(
                    status_code=422,
                    detail=f"allocation_limits[{ticker}]: min ({lim.min}) должен быть меньше max ({lim.max})",
                )
        alloc_limits = {
            ticker: {"min": lim.min, "max": lim.max}
            for ticker, lim in body.allocation_limits.items()
        }

    quantities = {a.ticker: int(a.quantity) for a in body.assets}

    # Загрузка данных
    try:
        returns_wide, latest_prices, available = data_service.build_returns_and_prices(tickers)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Ошибка загрузки данных: {exc}")

    if len(available) < 2:
        raise HTTPException(
            status_code=422,
            detail=f"Загружено менее 2 тикеров: {available}",
        )

    # Если monthly_close дал нулевые/отсутствующие цены — пробуем дневной close напрямую
    for t in available:
        if latest_prices.get(t, 0) <= 0:
            try:
                raw_df = data_service.load_ticker(t)
                if raw_df is not None and not raw_df.empty:
                    last_close = float(raw_df.sort_values("Date")["Close"].iloc[-1])
                    if last_close > 0:
                        latest_prices[t] = last_close
                        logger.info(f"Цена {t} восстановлена из дневных данных: ${last_close:.2f}")
            except Exception as _pe:
                logger.warning(f"Не удалось восстановить цену {t}: {_pe}")

    auto_budget = sum(
        quantities.get(t, 0) * latest_prices.get(t, 0)
        for t in available
    )
    logger.info(f"Расчёт бюджета: quantities={quantities}, prices={latest_prices}, auto={auto_budget:.2f}")
    effective_budget = auto_budget if auto_budget >= 100 else body.budget
    logger.info(f"Эффективный бюджет: ${effective_budget:.2f} (авто={auto_budget:.2f}, body={body.budget})")

    effective_model = "all" if is_pro else body.optimization_model.value

    # Executor из app.state — создан в lifespan, корректно закрывается при shutdown
    executor = request.app.state.executor

    loop = asyncio.get_running_loop()
    try:
        result = await loop.run_in_executor(
            executor,
            lambda: optimizer.run_optimization(
                tickers=available,
                returns_wide=returns_wide,
                latest_prices=latest_prices,
                budget=effective_budget,
                risk_free_rate=body.risk_free_rate,
                optimization_model=effective_model,
                allocation_limits=alloc_limits,
                max_assets=body.max_assets,
                knowledge_level=effective_level.value,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error(f"Ошибка оптимизации: {exc}")
        raise HTTPException(status_code=500, detail=f"Ошибка оптимизации: {exc}")

    best         = next(p for p in result["portfolios"] if p["name"] == result["best_portfolio"])
    weights_dict = dict(zip(best["tickers"], best["weights"]))
    m            = best["metrics"]

    # Compound annualization: (1 + r_monthly/100)^12 - 1
    monthly_ret_frac = m["return_pct"] / 100.0
    annual_return    = round(((1 + monthly_ret_frac) ** 12 - 1) * 100, 4)

    # Волатильность: sigma_monthly * sqrt(12)
    annual_risk = (
        (m["monthly_risk"] / m["budget"] * 100 * (12 ** 0.5))
        if m["budget"] > 0 else 0
    )

    response = {
        "optimized_weights":     weights_dict,
        "expected_return":       annual_return,
        "expected_volatility":   round(annual_risk, 4),
        "sharpe_ratio":          round(m["sharpe"], 4),
        "diversification_ratio": result["diversification_ratio"],
        "metrics": {
            "sortino_ratio": result["sortino_ratio"],
            "cvar_95":       result["cvar_95"],
        },
        "efficient_frontier": result["efficient_frontier"][:100],
        "stock_stats":        result.get("stock_stats") or [],
        "all_portfolios":     result["portfolios"],
        "best_portfolio":     result["best_portfolio"],
        "knowledge_level":    effective_level.value,
    }

    input_portfolio = optimizer.analyze_input_portfolio(
        tickers=available,
        quantities=quantities,
        latest_prices=latest_prices,
        returns_wide=returns_wide,
        risk_free_monthly=body.risk_free_rate / 12,
    )
    if input_portfolio:
        response["input_portfolio"] = input_portfolio

    if is_pro:
        response["correlation"] = result.get("correlation")
        response["covariance"]  = result.get("covariance")

    # ── v1.4: сохраняем в историю (fire-and-forget, не блокирует ответ) ──
    try:
        from app.routers.history import save_history
        from app.routers.history import SaveHistoryRequest
        hist_req = SaveHistoryRequest(
            tickers=available,
            model=body.optimization_model.value,
            best_portfolio=result.get("best_portfolio"),
            sharpe=response.get("sharpe_ratio"),
            expected_return=response.get("expected_return"),
            expected_volatility=response.get("expected_volatility"),
            budget=effective_budget,
            result_json={
                k: v for k, v in response.items()
                if k not in ("efficient_frontier", "correlation", "covariance")
            },
        )
        asyncio.create_task(save_history(hist_req, current_user))
    except Exception as _he:
        logger.warning(f"История не сохранена: {_he}")

    cur  = (x_settings_currency or "usd").lower()
    rate = _CURRENCY_RATES.get(cur, 1.0)

    def apply_rate(portfolios_list):
        for p in portfolios_list:
            pm = p.get("metrics", {})
            for key in ("budget", "monthly_profit", "monthly_risk"):
                if key in pm and pm[key] is not None:
                    pm[key] = round(pm[key] * rate, 2)
        return portfolios_list

    if rate != 1.0:
        response["all_portfolios"] = apply_rate(response["all_portfolios"])
        if response.get("input_portfolio"):
            apply_rate([response["input_portfolio"]])

    return response
