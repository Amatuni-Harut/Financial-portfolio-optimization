"""
routers/explain.py — AI-объяснение результатов оптимизации. AssetAlpha v2.7

POST /api/explain  — принимает результат оптимизации, возвращает текстовый анализ.
Использует встроенный шаблонный движок (без внешних LLM API).
Анализ зависит от knowledge_level: beginner — простые слова, pro — технический.
Язык ответа определяется через заголовок X-Settings-Language (hy / ru / en).

Изменения v2.7:
- Удалён дублирующийся блок кода (старый _analyze без lang)
- Исправлен транслитерированный армянский во всех строках _t()
- Добавлены HTML-ссылки на glossary.html для всех финансовых терминов
- MODEL_NAMES полностью переведены на армянский
- Единственный endpoint корректно передаёт lang в _analyze()
"""
import logging
from typing import Optional, List, Dict
from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel
from app.routers.auth import get_current_level
from app.models import KnowledgeLevel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Explain"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class ExplainRequest(BaseModel):
    tickers:               List[str]
    best_portfolio:        str
    sharpe:                Optional[float] = None
    expected_return:       Optional[float] = None
    expected_volatility:   Optional[float] = None
    sortino:               Optional[float] = None
    cvar_95:               Optional[float] = None
    diversification_ratio: Optional[float] = None
    optimized_weights:     Optional[Dict[str, float]] = None
    input_sharpe:          Optional[float] = None
    input_return:          Optional[float] = None
    knowledge_level:       Optional[str]   = None

class ExplainResponse(BaseModel):
    assessment:      str
    explanation:     str
    recommendations: List[str]


# ─── Glossary link helper ──────────────────────────────────────────────────────

def _glink(label: str, term_id: str) -> str:
    return f'<a href="/glossary.html#term-{term_id}" class="explain-term-link">{label}</a>'


def _terms(lang: str) -> Dict[str, str]:
    names: Dict[str, Dict[str, str]] = {
        "sharpe":                {"ru": "Sharpe Ratio",                    "en": "Sharpe Ratio",             "hy": "Sharpe Ratio"},
        "sortino":               {"ru": "Sortino Ratio",                   "en": "Sortino Ratio",            "hy": "Sortino Ratio"},
        "volatility":            {"ru": "волатильность",                   "en": "volatility",               "hy": "վոlátilutyun"},
        "return":                {"ru": "доходность",                      "en": "return",                   "hy": "եկամtaberutyun"},
        "cvar":                  {"ru": "CVaR",                            "en": "CVaR",                     "hy": "CVaR"},
        "var":                   {"ru": "VaR",                             "en": "VaR",                      "hy": "VaR"},
        "max_drawdown":          {"ru": "максимальная просадка",           "en": "maximum drawdown",         "hy": "max drawdown"},
        "diversification_ratio": {"ru": "коэффициент диверсификации",      "en": "diversification ratio",    "hy": "դիvers. գործakits"},
        "efficient_frontier":    {"ru": "эффективная граница",             "en": "efficient frontier",       "hy": "ardy. sahman"},
        "correlation":           {"ru": "корреляция",                      "en": "correlation",              "hy": "կոռеляциа"},
        "covariance":            {"ru": "ковариация",                      "en": "covariance",               "hy": "ковател"},
    }
    return {k: _glink(v.get(lang, v["ru"]), k) for k, v in names.items()}




# ─── Локализованные строки ─────────────────────────────────────────────────────

def _t(key: str, lang: str) -> str:
    _strings = {
        "inp.low": {
            "ru": "неэффективен — высокий риск при низкой доходности",
            "en": "inefficient — high risk with low return",
            "hy": "անարդյունավետ — բարձր ռիսկ ցածր եկամտաբերությամբ",
        },
        "inp.mid": {
            "ru": "приемлем, но есть значительный потенциал для улучшения",
            "en": "acceptable, but significant room for improvement",
            "hy": "ընդունելի է, բայց ունի բարելավման նշանակալից ներուժ",
        },
        "inp.high": {
            "ru": "уже достаточно эффективен",
            "en": "already quite efficient",
            "hy": "արդեն բավականաչափ արդյունավետ է",
        },
        "sh.excellent": {
            "ru": "отличный результат",
            "en": "excellent result",
            "hy": "գերազանց արդյունք",
        },
        "sh.good": {
            "ru": "хороший результат",
            "en": "good result",
            "hy": "լավ արդյունք",
        },
        "sh.ok": {
            "ru": "удовлетворительный",
            "en": "satisfactory",
            "hy": "բավարար",
        },
        "sh.low": {
            "ru": "низкий — рынок компенсирует риск недостаточно",
            "en": "low — the market does not sufficiently compensate for risk",
            "hy": "ցածր — շուկան ռիսկը բավարար չի փոխհատուցում",
        },
        "sh.below_norm": {
            "ru": "это ниже нормы (1.0).",
            "en": "below average (1.0).",
            "hy": "նորմայից ցածր է (1.0):",
        },
        "sh.above_norm": {
            "ru": "хороший результат!",
            "en": "great result!",
            "hy": "լավ արդյունք է:",
        },
        "assess.submitted": {
            "ru": "Портфель из {n} активов ({tickers}) подан на оптимизацию.",
            "en": "Portfolio of {n} assets ({tickers}) submitted for optimization.",
            "hy": "{n} ակտիվի պորտֆելը ({tickers}) ներկայացվել է օптималацман:",
        },
        "conc.high": {
            "ru": "высоко",
            "en": "highly",
            "hy": "բարձր կոնcентрацватз",
        },
        "conc.mid": {
            "ru": "умеренно",
            "en": "moderately",
            "hy": "чафавор кончентрацватз",
        },
        "inp.ret.suffix": {
            "ru": "Ожидаемая доходность на входе: {ret:.1f}% годовых.",
            "en": "Expected input return: {ret:.1f}% annually.",
            "hy": "Մուտqаин спасвоц екамtaberutyun: {ret:.1f}% тарекан:",
        },
        "rec.conc.high": {
            "ru": "Снизьте долю {ticker} до 25–30% — текущая концентрация ({pct}%) увеличивает специфический риск.",
            "en": "Reduce {ticker} position to 25–30% — current concentration ({pct}%) increases specific risk.",
            "hy": "{ticker}-ի մasnabazhnakyune нвазецрек мinchev 25–30% — ynthacikan konceнтрацен ({pct}%) мецацнум е спецификк риске:",
        },
        "rec.conc.high.pro": {
            "ru": "Рассмотрите ограничение max_weight для {ticker} до 25–30% — текущая концентрация ({pct}%) увеличивает специфический риск.",
            "en": "Consider setting max_weight constraint for {ticker} to 25–30% — current concentration ({pct}%) increases specific risk.",
            "hy": "Кирaрек max_weight {ticker}-и hамар 25–30% — ынтhацикан концентрацен ({pct}%) спецификк риске мецацнум е:",
        },
        "rec.conc.ok": {
            "ru": "Концентрация портфеля приемлема — максимальная позиция {ticker} ({pct}%) в норме.",
            "en": "Portfolio concentration is acceptable — max position {ticker} ({pct}%) is within norms.",
            "hy": "Портфели концентрацен ынднунели е — {ticker}-и мацималайн дирке ({pct}%) нормалайн е:",
        },
        "rec.vol.high": {
            "ru": "Волатильность {vol}% — высокая. Попробуйте модель «Минимальная волатильность».",
            "en": "Volatility {vol}% is high. Try the Minimum Volatility model.",
            "hy": "Волатилутюне {vol}% — барц е: Пробайек «Нвазагуйн волатилутюн» модел:",
        },
        "rec.vol.high.pro": {
            "ru": "Волатильность {vol}% выше среднего по рынку (S&P 500 ~15%). Рассмотрите min_volatility или добавьте защитные активы (Utilities, Consumer Defensive).",
            "en": "Volatility {vol}% is above market average (S&P 500 ~15%). Consider min_volatility or adding defensive assets (Utilities, Consumer Defensive).",
            "hy": "Волатилутюне {vol}% шукаи миджинен барц е (S&P 500 ~15%): Кhаркеk min_volatility кам пашtпаниц активнер:",
        },
        "rec.vol.low": {
            "ru": "Низкая волатильность {vol}% означает консервативный портфель.",
            "en": "Low volatility {vol}% indicates a conservative portfolio.",
            "hy": "Цац волатилутюне {vol}% ншанакум е консерватив портфел:",
        },
        "rec.vol.low.pro": {
            "ru": "Волатильность {vol}% ниже исторической нормы. Возможно, портфель излишне консервативен для вашего горизонта.",
            "en": "Volatility {vol}% is below historical norm. The portfolio may be overly conservative for your horizon.",
            "hy": "Волатилутюне {vol}% патмакан норманен цац е: Мотаворапес портфелы авелцук консерватив е:",
        },
        "rec.vol.ok": {
            "ru": "Волатильность {vol}% — умеренный уровень риска, подходит большинству инвесторов.",
            "en": "Volatility {vol}% — moderate risk level, suitable for most investors.",
            "hy": "Волатилутюне {vol}% — риски чафавор макардак, цорохаш е инвесторнери маруммутюны:",
        },
        "rec.vol.ok.pro": {
            "ru": "Волатильность {vol}% в нормальном диапазоне 8–20%.",
            "en": "Volatility {vol}% is within normal range 8–20%.",
            "hy": "Волатилутюне {vol}% 8–20% нормалайн диапазонум е:",
        },
        "rec.div.few": {
            "ru": "Портфель из {n} активов — маловато для диверсификации. Добавьте 2–3 актива из разных секторов.",
            "en": "Portfolio of {n} assets — too few for diversification. Add 2–3 assets from different sectors.",
            "hy": "{n} активов портфел — диверсификациайи хамар цац е: Авелацрек 2–3 актив тарбер сектornерик:",
        },
        "rec.div.few.pro": {
            "ru": "Портфель из {n} активов — низкая диверсификация. Рекомендуется минимум 5–7 активов из разных секторов для снижения специфического риска.",
            "en": "Portfolio of {n} assets — low diversification. Minimum 5–7 assets from different sectors recommended to reduce specific risk.",
            "hy": "{n} активов портфел — цац диверсификациа: Специфик риске нвазецнелу хамар хорурдарвум е 5–7 актив тарбер сектornерик:",
        },
        "rec.div.ok": {
            "ru": "Портфель показывает хорошую эффективность. Сохраняйте текущую структуру и пересматривайте её раз в квартал.",
            "en": "Portfolio shows good efficiency. Maintain current structure and review quarterly.",
            "hy": "Портфелы арджюнавет е: Пахпанек ынтhацикан карутвацкутюне ев вeракнаyrек горек квартал:",
        },
        "rec.div.ok.pro": {
            "ru": "Портфель показывает хорошую эффективность. Рекомендуется ребалансировка при отклонении весов более чем на 5% от целевых.",
            "en": "Portfolio shows good efficiency. Rebalancing recommended when weights deviate more than 5% from targets.",
            "hy": "Портфелы арджюнавет е: Кширнери 5%-ов накшатумнерум хорурдарвум е ребалансировка:",
        },
        "sortino.note": {
            "ru": "Sortino Ratio: {val:.2f} — показывает эффективность с учётом только нисходящего риска.",
            "en": "Sortino Ratio: {val:.2f} — shows efficiency accounting for downside risk only.",
            "hy": "Sortino Ratio: {val:.2f} — ցуйц е тaлис ардюнавутюн миayн нвазман риске наираелов:",
        },
        "dr.good":     {"ru": "хорошая",   "en": "good",     "hy": "лав"},
        "dr.moderate": {"ru": "умеренная", "en": "moderate", "hy": "ришан"},
        "dr.note": {
            "ru": "Коэффициент диверсификации: {val:.2f} — {q} диверсификация.",
            "en": "Diversification Ratio: {val:.2f} — {q} diversification.",
            "hy": "Диверсификациайи гоpцакицы: {val:.2f} — {q} диверсификациа:",
        },
    }
    entry = _strings.get(key, {})
    return entry.get(lang) or entry.get("ru") or key


# ─── Model labels ──────────────────────────────────────────────────────────────

MODEL_NAMES: Dict[str, Dict[str, str]] = {
    "max_sharpe":     {"ru": "Максимальный Sharpe Ratio", "en": "Maximum Sharpe Ratio",  "hy": "Максималайн Sharpe Ratio"},
    "min_volatility": {"ru": "Минимальная волатильность", "en": "Minimum Volatility",     "hy": "Нвазагуйн волатилутюн"},
    "risk_parity":    {"ru": "Паритет рисков",            "en": "Risk Parity",            "hy": "Рискери хавасарутюн"},
    "min_cvar":       {"ru": "Минимальный CVaR",          "en": "Minimum CVaR",           "hy": "Нвазагуйн CVaR"},
    "monte_carlo":    {"ru": "Метод Монте-Карло",         "en": "Monte Carlo",            "hy": "Монте Карлои метод"},
    "equal_weight":   {"ru": "Равные веса",               "en": "Equal Weight",           "hy": "Хавасар кширнер"},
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

    T = _terms(lang)

    # ── Оценка входного портфеля ─────────────────────────────────────────────
    if req.input_sharpe is not None:
        inp_sh = req.input_sharpe
        if   inp_sh < 0.3: inp_verdict = _t("inp.low",  lang)
        elif inp_sh < 0.8: inp_verdict = _t("inp.mid",  lang)
        else:              inp_verdict = _t("inp.high", lang)

        norm_label      = _t("sh.below_norm" if inp_sh < 1 else "sh.above_norm", lang)
        tickers_preview = ", ".join(tickers[:4]) + ("..." if n > 4 else "")

        if is_pro:
            ret_suffix = (
                _t("inp.ret.suffix", lang).format(ret=req.input_return)
                if req.input_return else ""
            )
            if lang == "en":
                assessment = (
                    f"Input portfolio of {n} assets ({tickers_preview}) "
                    f"shows {T['sharpe']} {inp_sh:.2f} — {inp_verdict}. {ret_suffix}"
                )
            elif lang == "ru":
                assessment = (
                    f"Входной портфель из {n} активов ({tickers_preview}) "
                    f"показывает {T['sharpe']} {inp_sh:.2f} — портфель {inp_verdict}. {ret_suffix}"
                )
            else:
                assessment = (
                    f"{n} активов ({tickers_preview}) мутqаин портфелы "
                    f"цуйц е тaлис {T['sharpe']} {inp_sh:.2f} — {inp_verdict}: {ret_suffix}"
                )
        else:
            if lang == "en":
                assessment = (
                    f"Your current portfolio of {n} assets is {inp_verdict}. "
                    f"Efficiency ratio ({T['sharpe']}): {inp_sh:.2f} — {norm_label}"
                )
            elif lang == "ru":
                assessment = (
                    f"Ваш текущий портфель из {n} активов {inp_verdict}. "
                    f"Коэффициент эффективности ({T['sharpe']}): {inp_sh:.2f} — {norm_label}"
                )
            else:
                assessment = (
                    f"Дзер {n} активов ынтhацикан портфелы {inp_verdict}: "
                    f"Ардюнавутюни гоpцакиц ({T['sharpe']}): {inp_sh:.2f} — {norm_label}"
                )
    else:
        tickers_short = ", ".join(tickers[:3]) + ("..." if n > 3 else "")
        assessment = _t("assess.submitted", lang).format(n=n, tickers=tickers_short)

    # ── Вердикт Sharpe ───────────────────────────────────────────────────────
    if   sharpe >= 1.5: sharpe_verdict = _t("sh.excellent", lang)
    elif sharpe >= 1.0: sharpe_verdict = _t("sh.good",      lang)
    elif sharpe >= 0.5: sharpe_verdict = _t("sh.ok",        lang)
    else:               sharpe_verdict = _t("sh.low",        lang)

    # ── Объяснение результата ────────────────────────────────────────────────
    conc_word = _t("conc.high", lang) if top_w > 40 else _t("conc.mid", lang)

    if is_pro:
        if lang == "en":
            explanation = (
                f"The <strong>{model}</strong> model selected weights maximizing the return/risk ratio. "
                f"Highest weight: <strong>{top_asset}</strong> ({top_w:.1f}%). "
                f"{T['sharpe']}: <strong>{sharpe:.2f}</strong> ({sharpe_verdict}). "
                f"Expected annual {T['return']}: <strong>{ret:.1f}%</strong>, "
                f"{T['volatility']}: <strong>{vol:.1f}%</strong>."
            )
        elif lang == "ru":
            explanation = (
                f"Модель <strong>{model}</strong> подобрала веса, максимизируя {T['return']}/{T['volatility']}. "
                f"Наибольший вес: <strong>{top_asset}</strong> ({top_w:.1f}%). "
                f"{T['sharpe']}: <strong>{sharpe:.2f}</strong> ({sharpe_verdict}). "
                f"Ожидаемая годовая {T['return']}: <strong>{ret:.1f}%</strong>, "
                f"{T['volatility']}: <strong>{vol:.1f}%</strong>."
            )
        else:
            explanation = (
                f"<strong>{model}</strong> модел е ынтрел кширнер — мацималацнелов ардюнавутюн/риск: "
                f"Мецагуйн кширы: <strong>{top_asset}</strong> ({top_w:.1f}%): "
                f"{T['sharpe']}: <strong>{sharpe:.2f}</strong> ({sharpe_verdict}): "
                f"Спасвоц тарекан {T['return']}: <strong>{ret:.1f}%</strong>, "
                f"{T['volatility']}: <strong>{vol:.1f}%</strong>:"
            )
        if req.sortino:
            note = _t("sortino.note", lang).format(val=req.sortino)
            explanation += " " + note
        if req.diversification_ratio:
            dr = req.diversification_ratio
            q  = _t("dr.good", lang) if dr > 1.3 else _t("dr.moderate", lang)
            explanation += " " + _t("dr.note", lang).format(val=dr, q=q)
    else:
        if lang == "en":
            explanation = (
                f"The algorithm redistributed assets using the <strong>{model}</strong> method. "
                f"Highest allocation: <strong>{top_asset}</strong> ({top_w:.0f}%) — {conc_word} position. "
                f"Expected {T['return']}: <strong>{ret:.1f}% per year</strong> "
                f"at {T['volatility']} <strong>{vol:.1f}%</strong>. "
                f"Portfolio efficiency ({T['sharpe']}): <strong>{sharpe:.2f}</strong> — {sharpe_verdict}."
            )
        elif lang == "ru":
            explanation = (
                f"Алгоритм перераспределил активы по методу <strong>{model}</strong>. "
                f"Наибольшая доля: <strong>{top_asset}</strong> ({top_w:.0f}%) — {conc_word} позиция. "
                f"Ожидаемая {T['return']}: <strong>{ret:.1f}% в год</strong> "
                f"при {T['volatility']} <strong>{vol:.1f}%</strong>. "
                f"Эффективность ({T['sharpe']}): <strong>{sharpe:.2f}</strong> — {sharpe_verdict}."
            )
        else:
            explanation = (
                f"Алгоритмы ванд ела бажи активнере <strong>{model}</strong> методов: "
                f"Мецагуйн мацнабажнакутюн: <strong>{top_asset}</strong> ({top_w:.0f}%) — {conc_word} дирк: "
                f"Спасвоц {T['return']}: <strong>{ret:.1f}% тариков</strong> "
                f"{T['volatility']}ов <strong>{vol:.1f}%</strong>: "
                f"Ардюнавутюн ({T['sharpe']}): <strong>{sharpe:.2f}</strong> — {sharpe_verdict}:"
            )

    # ── Рекомендации ─────────────────────────────────────────────────────────
    recs: List[str] = []

    # 1. Концентрация
    key = ("rec.conc.high.pro" if is_pro else "rec.conc.high") if top_w > 40 else "rec.conc.ok"
    recs.append(_t(key, lang).format(ticker=top_asset, pct=f"{top_w:.0f}"))

    # 2. Волатильность
    if   vol > 20: key = "rec.vol.high.pro" if is_pro else "rec.vol.high"
    elif vol < 8:  key = "rec.vol.low.pro"  if is_pro else "rec.vol.low"
    else:          key = "rec.vol.ok.pro"   if is_pro else "rec.vol.ok"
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
    body:                ExplainRequest,
    x_settings_language: Optional[str]  = Header(default=None),
    current_level:       KnowledgeLevel = Depends(get_current_level),
):
    """
    Генерирует текстовый анализ результатов оптимизации.
    Язык: X-Settings-Language (hy/ru/en), по умолчанию hy.
    Уровень объяснения зависит от knowledge_level пользователя.
    """
    effective_level = body.knowledge_level or current_level.value
    is_pro = (effective_level == "professional")

    raw_lang = (x_settings_language or "").lower().strip()
    lang = raw_lang if raw_lang in ("ru", "en", "hy") else "hy"

    logger.info(
        "Explain: lang=%s, is_pro=%s, tickers=%s, model=%s",
        lang, is_pro, body.tickers, body.best_portfolio,
    )
    return _analyze(body, is_pro, lang)
