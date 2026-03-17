"""
routers/explain.py — AI-объяснение результатов оптимизации. AssetAlpha v2.0

POST /api/explain  — принимает результат оптимизации, возвращает текстовый анализ.
Использует встроенный шаблонный движок (без внешних LLM API).
Анализ зависит от knowledge_level: beginner — простые слова, pro — технический.
"""
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.routers.auth import get_current_level
from app.models import KnowledgeLevel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Explain"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class ExplainRequest(BaseModel):
    tickers:              List[str]
    best_portfolio:       str
    sharpe:               Optional[float] = None
    expected_return:      Optional[float] = None
    expected_volatility:  Optional[float] = None
    sortino:              Optional[float] = None
    cvar_95:              Optional[float] = None
    diversification_ratio: Optional[float] = None
    optimized_weights:    Optional[Dict[str, float]] = None
    input_sharpe:         Optional[float] = None
    input_return:         Optional[float] = None
    knowledge_level:      Optional[str]  = None

class ExplainResponse(BaseModel):
    assessment:     str   # оценка текущего портфеля
    explanation:    str   # объяснение результата
    recommendations: List[str]  # 2–3 конкретные рекомендации


# ─── Model labels ─────────────────────────────────────────────────────────────

MODEL_NAMES = {
    "max_sharpe":     "Максимальный Sharpe Ratio",
    "min_volatility": "Минимальная волатильность",
    "risk_parity":    "Паритет рисков",
    "min_cvar":       "Минимальный CVaR",
    "monte_carlo":    "Метод Монте-Карло",
    "equal_weight":   "Равные веса",
}


# ─── Analysis engine ──────────────────────────────────────────────────────────

def _analyze(req: ExplainRequest, is_pro: bool) -> ExplainResponse:
    tickers   = req.tickers or []
    n         = len(tickers)
    weights   = req.optimized_weights or {}
    top_asset = max(weights, key=weights.get) if weights else (tickers[0] if tickers else "—")
    top_w     = weights.get(top_asset, 0) * 100
    model     = MODEL_NAMES.get(req.best_portfolio, req.best_portfolio)

    sharpe = req.sharpe or 0
    ret    = req.expected_return or 0
    vol    = req.expected_volatility or 0

    # ── Оценка текущего портфеля ─────────────────────────────────────────────
    if req.input_sharpe is not None:
        inp_sh = req.input_sharpe
        if inp_sh < 0.3:
            inp_verdict = "неэффективен — высокий риск при низкой доходности"
        elif inp_sh < 0.8:
            inp_verdict = "приемлем, но есть значительный потенциал для улучшения"
        else:
            inp_verdict = "уже достаточно эффективен"

        if is_pro:
            assessment = (
                f"Входной портфель из {n} активов ({', '.join(tickers[:4])}{'...' if n > 4 else ''}) "
                f"показывает Sharpe Ratio {inp_sh:.2f} — портфель {inp_verdict}. "
                f"Ожидаемая доходность на входе: {req.input_return:.1f}% годовых." if req.input_return else
                f"Входной портфель из {n} активов показывает Sharpe Ratio {inp_sh:.2f} — {inp_verdict}."
            )
        else:
            assessment = (
                f"Ваш текущий портфель из {n} активов {inp_verdict}. "
                f"Коэффициент эффективности (Sharpe): {inp_sh:.2f} — "
                + ("это ниже нормы (1.0)." if inp_sh < 1 else "хороший результат!")
            )
    else:
        assessment = (
            f"Портфель из {n} активов ({', '.join(tickers[:3])}{'...' if n > 3 else ''}) "
            f"подан на оптимизацию."
        )

    # ── Объяснение результата ────────────────────────────────────────────────
    sharpe_verdict = (
        "отличный результат" if sharpe >= 1.5 else
        "хороший результат"  if sharpe >= 1.0 else
        "удовлетворительный" if sharpe >= 0.5 else
        "низкий — рынок компенсирует риск недостаточно"
    )

    if is_pro:
        explanation = (
            f"Модель **{model}** подобрала веса, максимизируя соотношение доходность/риск. "
            f"Наибольший вес получил **{top_asset}** ({top_w:.1f}%). "
            f"Sharpe Ratio оптимального портфеля: **{sharpe:.2f}** ({sharpe_verdict}). "
            f"Ожидаемая годовая доходность: **{ret:.1f}%** при волатильности **{vol:.1f}%**."
        )
        if req.sortino:
            explanation += f" Sortino Ratio: {req.sortino:.2f} — показывает эффективность с учётом только нисходящего риска."
        if req.diversification_ratio:
            dr = req.diversification_ratio
            explanation += f" Коэффициент диверсификации: {dr:.2f} — {'хорошая' if dr > 1.3 else 'умеренная'} диверсификация."
    else:
        explanation = (
            f"Алгоритм перераспределил активы по методу **{model}**. "
            f"Наибольшую долю получил **{top_asset}** ({top_w:.0f}%) — "
            f"{'высоко' if top_w > 40 else 'умеренно'} концентрированная позиция. "
            f"Ожидаемая доходность: **{ret:.1f}% в год** при риске **{vol:.1f}%**. "
            f"Эффективность портфеля (Sharpe): **{sharpe:.2f}** — {sharpe_verdict}."
        )

    # ── Рекомендации ─────────────────────────────────────────────────────────
    recs = []

    # 1. Концентрация
    if top_w > 40:
        recs.append(
            f"{'Рассмотрите ограничение max_weight для' if is_pro else 'Снизьте долю'} "
            f"{top_asset} до 25–30% — текущая концентрация ({top_w:.0f}%) увеличивает специфический риск."
        )
    else:
        recs.append(
            f"Концентрация портфеля приемлема — максимальная позиция {top_asset} ({top_w:.0f}%) в норме."
        )

    # 2. Волатильность
    if vol > 20:
        recs.append(
            f"Волатильность {vol:.1f}% — {'высокая для большинства стратегий' if not is_pro else 'выше среднего по рынку (S&P500 ~15%)'}. "
            f"{'Попробуйте модель Минимальная волатильность.' if not is_pro else 'Рассмотрите модель min_volatility или добавьте защитные активы (Utilities, Consumer Defensive).'}"
        )
    elif vol < 8:
        recs.append(
            f"Низкая волатильность {vol:.1f}% {'означает консервативный портфель' if not is_pro else '— ниже исторической нормы. Возможно, портфель излишне консервативен для вашего горизонта'}."
        )
    else:
        recs.append(
            f"Волатильность {vol:.1f}% — {'умеренный уровень риска, подходит большинству инвесторов.' if not is_pro else 'в нормальном диапазоне 8–20%.'}"
        )

    # 3. Диверсификация по секторам
    if n < 4:
        recs.append(
            f"Портфель из {n} активов — {'маловато для диверсификации. Добавьте 2–3 актива из разных секторов.' if not is_pro else 'низкая диверсификация. Рекомендуется минимум 5–7 активов из разных секторов для снижения специфического риска.'}"
        )
    elif sharpe >= 1.0:
        recs.append(
            "Портфель показывает хорошую эффективность. "
            + ("Сохраняйте текущую структуру и пересматривайте её раз в квартал." if not is_pro
               else "Рекомендуется ребалансировка при отклонении весов более чем на 5% от целевых.")
        )

    return ExplainResponse(
        assessment=assessment,
        explanation=explanation,
        recommendations=recs[:3],
    )


# ─── Endpoint ─────────────────────────────────────────────────────────────────

@router.post("/explain", response_model=ExplainResponse)
async def explain_portfolio(
    body: ExplainRequest,
    current_level: KnowledgeLevel = Depends(get_current_level),
):
    """
    Генерирует текстовый анализ результатов оптимизации.
    Уровень объяснения зависит от knowledge_level пользователя.
    """
    effective_level = body.knowledge_level or current_level.value
    is_pro = (effective_level == "professional")
    return _analyze(body, is_pro)
