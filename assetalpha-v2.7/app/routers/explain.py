"""
routers/explain.py — AI-объяснение результатов оптимизации. AssetAlpha v2.6

POST /api/explain  — принимает результат оптимизации, возвращает текстовый анализ.
Использует встроенный шаблонный движок (без внешних LLM API).
Анализ зависит от knowledge_level: beginner — простые слова, pro — технический.
Язык ответа определяется через заголовок X-Settings-Language (hy / ru / en).
"""
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Header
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
    assessment:      str
    explanation:     str
    recommendations: List[str]


# ─── Локализованные строки ─────────────────────────────────────────────────────

def _t(key: str, lang: str) -> str:
    """Возвращает локализованную строку по ключу и языку (hy/ru/en)."""
    _strings: Dict[str, Dict[str, str]] = {
        # Вердикты Sharpe входного портфеля
        "inp.low":  {
            "ru": "неэффективен — высокий риск при низкой доходности",
            "en": "inefficient — high risk with low return",
            "hy": "անարդյունավետ — բարձр риск ниजкой доходностью",
        },
        "inp.mid":  {
            "ru": "приемлем, но есть значительный потенциал для улучшения",
            "en": "acceptable, but significant room for improvement",
            "hy": "ькабила е, բайц уни лурджацман ншанакалиц паteншял",
        },
        "inp.high": {
            "ru": "уже достаточно эффективен",
            "en": "already quite efficient",
            "hy": "арден бавакан ардюнавет е",
        },
        # Вердикты Sharpe оптимального портфеля
        "sh.excellent": {
            "ru": "отличный результат",
            "en": "excellent result",
            "hy": "гeразанц арджюнк",
        },
        "sh.good": {
            "ru": "хороший результат",
            "en": "good result",
            "hy": "лав арджюнк",
        },
        "sh.ok": {
            "ru": "удовлетворительный",
            "en": "satisfactory",
            "hy": "бавакараrar",
        },
        "sh.low": {
            "ru": "низкий — рынок компенсирует риск недостаточно",
            "en": "low — the market does not sufficiently compensate for risk",
            "hy": "цац — шукан риске ар жи бavарar ненгаdzu",
        },
        # Концентрация
        "rec.conc.high": {
            "ru": "Снизьте долю {ticker} до 25–30% — текущая концентрация ({pct}%) увеличивает специфический риск.",
            "en": "Reduce {ticker} position to 25–30% — current concentration ({pct}%) increases specific risk.",
            "hy": "{ticker}-ի мацнабажнакутюне нвазецрек мinчев 25–30% — гоrцакан концентрацен ({pct}%) мецацнум е специфик рискэ:",
        },
        "rec.conc.high.pro": {
            "ru": "Рассмотрите ограничение max_weight для {ticker} до 25–30% — текущая концентрация ({pct}%) увеличивает специфический риск.",
            "en": "Consider setting max_weight constraint for {ticker} to 25–30% — current concentration ({pct}%) increases specific risk.",
            "hy": "Куhаркеk max_weight {ticker}-и хамар 25–30% — Гоpцакан концентрацен ({pct}%) специфик риске мецацнум е:",
        },
        "rec.conc.ok": {
            "ru": "Концентрация портфеля приемлема — максимальная позиция {ticker} ({pct}%) в норме.",
            "en": "Portfolio concentration is acceptable — max position {ticker} ({pct}%) is within norms.",
            "hy": "Портфели концентрацен ькабила е — {ticker}-и мацималайн дирке ({pct}%) нормалайн е:",
        },
        # Волатильность
        "rec.vol.high": {
            "ru": "Волатильность {vol}% — высокая. Попробуйте модель Минимальная волатильность.",
            "en": "Volatility {vol}% is high. Try the Minimum Volatility model.",
            "hy": "Волатилутюне {vol}% — барц: Пробайеk нвазагойн волатилутюни модел:",
        },
        "rec.vol.high.pro": {
            "ru": "Волатильность {vol}% выше среднего по рынку (S&P 500 ~15%). Рассмотрите min_volatility или добавьте защитные активы (Utilities, Consumer Defensive).",
            "en": "Volatility {vol}% is above market average (S&P 500 ~15%). Consider min_volatility or adding defensive assets (Utilities, Consumer Defensive).",
            "hy": "Волатилутюне {vol}% шукаи миджины (S&P 500 ~15%) галис е: Куhарkeк min_volatility кам парпакан активнер ав елеk:",
        },
        "rec.vol.low": {
            "ru": "Низкая волатильность {vol}% означает консервативный портфель.",
            "en": "Low volatility {vol}% indicates a conservative portfolio.",
            "hy": "Цац волатилутюне {vol}% нशанакум е консерватив портфел:",
        },
        "rec.vol.low.pro": {
            "ru": "Волатильность {vol}% ниже исторической нормы. Возможно, портфель излишне консервативен для вашего горизонта.",
            "en": "Volatility {vol}% is below historical norm. The portfolio may be overly conservative for your horizon.",
            "hy": "Волатилутюне {vol}% патмакан норmai цац е: Мотаворапес портфелы горцачошортукумdum ав консерватив е:",
        },
        "rec.vol.ok": {
            "ru": "Волатильность {vol}% — умеренный уровень риска, подходит большинству инвесторов.",
            "en": "Volatility {vol}% — moderate risk level, suitable for most investors.",
            "hy": "Волатилутюне {vol}% — ришан риски мaкардак, цорохаш е инвесторнери марумутюны:",
        },
        "rec.vol.ok.pro": {
            "ru": "Волатильность {vol}% в нормальном диапазоне 8–20%.",
            "en": "Volatility {vol}% is within normal range 8–20%.",
            "hy": "Волатилутюне {vol}% 8–20% нормалайн диапазонум е:",
        },
        # Диверсификация
        "rec.div.few": {
            "ru": "Портфель из {n} активов — маловато для диверсификации. Добавьте 2–3 актива из разных секторов.",
            "en": "Portfolio of {n} assets — too few for diversification. Add 2–3 assets from different sectors.",
            "hy": "{n} активов портфел — дивeрсификациайи хамар чнeцаканутюне цац е: Аvel еk 2–3 актив тарбер сектorнерик:",
        },
        "rec.div.few.pro": {
            "ru": "Портфель из {n} активов — низкая диверсификация. Рекомендуется минимум 5–7 активов из разных секторов для снижения специфического риска.",
            "en": "Portfolio of {n} assets — low diversification. Minimum 5–7 assets from different sectors recommended to reduce specific risk.",
            "hy": "{n} активов портфел — цац дивeрсификациа: Специфик риске нвазецнелу хамар хорурдарвум е нвазагуйне 5–7 актив тарбер сектoрнерик:",
        },
        "rec.div.ok": {
            "ru": "Портфель показывает хорошую эффективность. Сохраняйте текущую структуру и пересматривайте её раз в квартал.",
            "en": "Portfolio shows good efficiency. Maintain current structure and review quarterly.",
            "hy": "Портфелы мEC арджюнавет е: Пахпанек гоpцакан карутвацкутюне ев вeракнаyrек корек квартал:",
        },
        "rec.div.ok.pro": {
            "ru": "Портфель показывает хорошую эффективность. Рекомендуется ребалансировка при отклонении весов более чем на 5% от целевых.",
            "en": "Portfolio shows good efficiency. Rebalancing recommended when weights deviate more than 5% from targets.",
            "hy": "Портфелы MEС арджюнавет е: Кширнери 5%-ов накшатумнерум хорурдарвум е ребалансировка:",
        },
        # Sortino
        "sortino.note": {
            "ru": "Sortino Ratio: {val:.2f} — показывает эффективность с учётом только нисходящего риска.",
            "en": "Sortino Ratio: {val:.2f} — shows efficiency accounting for downside risk only.",
            "hy": "Sortino Ratio: {val:.2f} — ցуйц е тaлис ардюнавутюн миaйн нвазман риске наираеlov:",
        },
        # Диверсификация коэффициент
        "dr.good": {
            "ru": "хорошая",
            "en": "good",
            "hy": "лав",
        },
        "dr.moderate": {
            "ru": "умеренная",
            "en": "moderate",
            "hy": "ришан",
        },
        "dr.note": {
            "ru": "Коэффициент диверсификации: {val:.2f} — {q} диверсификация.",
            "en": "Diversification Ratio: {val:.2f} — {q} diversification.",
            "hy": "Дивeрсификациайи гоpцакицы: {val:.2f} — {q} дивeрсификациа:",
        },
    }
    entry = _strings.get(key, {})
    return entry.get(lang) or entry.get("ru") or key


# ─── Model labels ──────────────────────────────────────────────────────────────

MODEL_NAMES: Dict[str, Dict[str, str]] = {
    "max_sharpe":     {"ru": "Максимальный Sharpe Ratio", "en": "Maximum Sharpe Ratio",     "hy": "Мацималайн Sharpe Ratio"},
    "min_volatility": {"ru": "Минимальная волатильность", "en": "Minimum Volatility",        "hy": "Нвазагойн волатилутюн"},
    "risk_parity":    {"ru": "Паритет рисков",            "en": "Risk Parity",               "hy": "Рискери паритет"},
    "min_cvar":       {"ru": "Минимальный CVaR",          "en": "Minimum CVaR",              "hy": "Нвазагойн CVaR"},
    "monte_carlo":    {"ru": "Метод Монте-Карло",         "en": "Monte Carlo",               "hy": "Монте Карлои метод"},
    "equal_weight":   {"ru": "Равные веса",               "en": "Equal Weight",              "hy": "Хавасар кширнер"},
}

def _model_name(key: str, lang: str) -> str:
    entry = MODEL_NAMES.get(key, {})
    return entry.get(lang) or entry.get("ru") or key


# ─── Analysis engine ───────────────────────────────────────────────────────────

def _analyze(req: ExplainRequest, is_pro: bool, lang: str = "hy") -> ExplainResponse:
    tickers   = req.tickers or []
    n         = len(tickers)
    weights   = req.optimized_weights or {}
    top_asset = max(weights, key=weights.get) if weights else (tickers[0] if tickers else "—")
    top_w     = weights.get(top_asset, 0) * 100
    model     = _model_name(req.best_portfolio, lang)

    sharpe = req.sharpe or 0
    ret    = req.expected_return or 0
    vol    = req.expected_volatility or 0

    # ── Оценка входного портфеля ─────────────────────────────────────────────
    if req.input_sharpe is not None:
        inp_sh = req.input_sharpe
        if inp_sh < 0.3:
            inp_verdict = _t("inp.low", lang)
        elif inp_sh < 0.8:
            inp_verdict = _t("inp.mid", lang)
        else:
            inp_verdict = _t("inp.high", lang)

        if lang == "hy":
            above_norm = "Норман цац е (1.0):" if inp_sh < 1 else "Лав арджюнк!"
            assessment = (
                f"Дук {n} активов портфел е ({', '.join(tickers[:4])}{'...' if n > 4 else ''}): "
                f"Арджюнавутяны ({inp_verdict}) Sharpe Ratio-ov {inp_sh:.2f}: {above_norm}"
                if is_pro else
                f"Дук {n} активов портфел унек: Ардюнавутюне {inp_verdict}: "
                f"Арджюнавутяны гортситч (Sharpe): {inp_sh:.2f} — {above_norm}"
            )
        elif lang == "en":
            above_norm = "below average (1.0)." if inp_sh < 1 else "great result!"
            assessment = (
                f"Input portfolio of {n} assets ({', '.join(tickers[:4])}{'...' if n > 4 else ''}) "
                f"shows Sharpe Ratio {inp_sh:.2f} — {inp_verdict}. "
                + (f"Expected return: {req.input_return:.1f}%." if req.input_return and is_pro else "")
                if is_pro else
                f"Your current portfolio of {n} assets is {inp_verdict}. "
                f"Efficiency ratio (Sharpe): {inp_sh:.2f} — {above_norm}"
            )
        else:  # ru
            above_norm = "это ниже нормы (1.0)." if inp_sh < 1 else "хороший результат!"
            assessment = (
                f"Входной портфель из {n} активов ({', '.join(tickers[:4])}{'...' if n > 4 else ''}) "
                f"показывает Sharpe Ratio {inp_sh:.2f} — портфель {inp_verdict}. "
                + (f"Ожидаемая доходность на входе: {req.input_return:.1f}% годовых." if req.input_return and is_pro else "")
                if is_pro else
                f"Ваш текущий портфель из {n} активов {inp_verdict}. "
                f"Коэффициент эффективности (Sharpe): {inp_sh:.2f} — {above_norm}"
            )
    else:
        if lang == "hy":
            assessment = f"{n} активов портфел оптималацман хамар не рканвел:"
        elif lang == "en":
            assessment = f"Portfolio of {n} assets ({', '.join(tickers[:3])}{'...' if n > 3 else ''}) submitted for optimization."
        else:
            assessment = (
                f"Портфель из {n} активов ({', '.join(tickers[:3])}{'...' if n > 3 else ''}) "
                f"подан на оптимизацию."
            )

    # ── Вердикт Sharpe оптимального портфеля ────────────────────────────────
    if sharpe >= 1.5:
        sharpe_verdict = _t("sh.excellent", lang)
    elif sharpe >= 1.0:
        sharpe_verdict = _t("sh.good", lang)
    elif sharpe >= 0.5:
        sharpe_verdict = _t("sh.ok", lang)
    else:
        sharpe_verdict = _t("sh.low", lang)

    # ── Объяснение результата ────────────────────────────────────────────────
    conc_word = {"hy": "мецадирк", "en": "highly", "ru": "высоко"}.get(lang, "высоко") if top_w > 40 \
           else {"hy": "ришан", "en": "moderately", "ru": "умеренно"}.get(lang, "умеренно")

    if is_pro:
        if lang == "hy":
            explanation = (
                f"**{model}** моделы кширнер е ynтрел, мацималацнелов екамтаберутюн/риск хараберутюне: "
                f"Мецагуйн кширы ствел е **{top_asset}**-ы ({top_w:.1f}%): "
                f"Оптималайн портфели Sharpe Ratio-ы: **{sharpe:.2f}** ({sharpe_verdict}): "
                f"Сасвалвоц тарекан екамтаберутюн: **{ret:.1f}%** волатилутяmб **{vol:.1f}%**:"
            )
        elif lang == "en":
            explanation = (
                f"The **{model}** model selected weights maximizing the return/risk ratio. "
                f"The highest weight was assigned to **{top_asset}** ({top_w:.1f}%). "
                f"Optimal portfolio Sharpe Ratio: **{sharpe:.2f}** ({sharpe_verdict}). "
                f"Expected annual return: **{ret:.1f}%** at volatility **{vol:.1f}%**."
            )
        else:
            explanation = (
                f"Модель **{model}** подобрала веса, максимизируя соотношение доходность/риск. "
                f"Наибольший вес получил **{top_asset}** ({top_w:.1f}%). "
                f"Sharpe Ratio оптимального портфеля: **{sharpe:.2f}** ({sharpe_verdict}). "
                f"Ожидаемая годовая доходность: **{ret:.1f}%** при волатильности **{vol:.1f}%**."
            )
        if req.sortino:
            explanation += " " + _t("sortino.note", lang).format(val=req.sortino)
        if req.diversification_ratio:
            dr = req.diversification_ratio
            q = _t("dr.good", lang) if dr > 1.3 else _t("dr.moderate", lang)
            explanation += " " + _t("dr.note", lang).format(val=dr, q=q)
    else:
        if lang == "hy":
            explanation = (
                f"Ал горитмы **{model}** методов ванд ела бажи активнерэ: "
                f"Мецагуйн мацнабажнакутюне ствел е **{top_asset}**-ы ({top_w:.0f}%) — "
                f"{conc_word} концентрацватз дирк: "
                f"Сасвалвоц екамтаберутюн: **{ret:.1f}% тариков** риском **{vol:.1f}%**: "
                f"Портфели ардюнавутюн (Sharpe): **{sharpe:.2f}** — {sharpe_verdict}:"
            )
        elif lang == "en":
            explanation = (
                f"The algorithm redistributed assets using the **{model}** method. "
                f"The highest allocation went to **{top_asset}** ({top_w:.0f}%) — "
                f"a {conc_word} concentrated position. "
                f"Expected return: **{ret:.1f}% per year** at risk **{vol:.1f}%**. "
                f"Portfolio efficiency (Sharpe): **{sharpe:.2f}** — {sharpe_verdict}."
            )
        else:
            explanation = (
                f"Алгоритм перераспределил активы по методу **{model}**. "
                f"Наибольшую долю получил **{top_asset}** ({top_w:.0f}%) — "
                f"{conc_word} концентрированная позиция. "
                f"Ожидаемая доходность: **{ret:.1f}% в год** при риске **{vol:.1f}%**. "
                f"Эффективность портфеля (Sharpe): **{sharpe:.2f}** — {sharpe_verdict}."
            )

    # ── Рекомендации ─────────────────────────────────────────────────────────
    recs = []

    # 1. Концентрация
    if top_w > 40:
        key = "rec.conc.high.pro" if is_pro else "rec.conc.high"
        recs.append(_t(key, lang).format(ticker=top_asset, pct=f"{top_w:.0f}"))
    else:
        recs.append(_t("rec.conc.ok", lang).format(ticker=top_asset, pct=f"{top_w:.0f}"))

    # 2. Волатильность
    if vol > 20:
        key = "rec.vol.high.pro" if is_pro else "rec.vol.high"
        recs.append(_t(key, lang).format(vol=f"{vol:.1f}"))
    elif vol < 8:
        key = "rec.vol.low.pro" if is_pro else "rec.vol.low"
        recs.append(_t(key, lang).format(vol=f"{vol:.1f}"))
    else:
        key = "rec.vol.ok.pro" if is_pro else "rec.vol.ok"
        recs.append(_t(key, lang).format(vol=f"{vol:.1f}"))

    # 3. Диверсификация
    if n < 4:
        key = "rec.div.few.pro" if is_pro else "rec.div.few"
        recs.append(_t(key, lang).format(n=n))
    elif sharpe >= 1.0:
        key = "rec.div.ok.pro" if is_pro else "rec.div.ok"
        recs.append(_t(key, lang))

    return ExplainResponse(
        assessment=assessment,
        explanation=explanation,
        recommendations=recs[:3],
    )


# ─── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/explain", response_model=ExplainResponse)
async def explain_portfolio(
    body: ExplainRequest,
    x_settings_language: Optional[str] = Header(default=None),
    current_level: KnowledgeLevel = Depends(get_current_level),
):
    """
    Генерирует текстовый анализ результатов оптимизации.
    Язык: X-Settings-Language (hy/ru/en), по умолчанию hy.
    Уровень объяснения зависит от knowledge_level пользователя.
    """
    effective_level = body.knowledge_level or current_level.value
    is_pro = (effective_level == "professional")

    # Определяем язык: заголовок → тело запроса → по умолчанию hy
    raw_lang = (x_settings_language or "").lower().strip()
    lang = raw_lang if raw_lang in ("ru", "en", "hy") else "hy"

    return _analyze(body, is_pro, lang)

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
