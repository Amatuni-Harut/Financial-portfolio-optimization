/**
 * glossary.js — Словарь финансовых терминов. AssetAlpha v2.0
 *
 * Формулы отрендерены через KaTeX (LaTeX-качество в браузере).
 * Стиль: Bloomberg / Morningstar — академическая нотация, греческие буквы.
 */

const GLOSSARY_TERMS = [

    // ─── Доходность ───────────────────────────────────────────────────
    {
        id: 'return',
        en: 'Expected Return',
        ru: 'Ожидаемая доходность',
        category: 'Доходность',
        simple: 'Среднеарифметическая доходность актива или портфеля за выбранный период. Служит оценкой будущей доходности на основе исторических данных.',
        formula: '\\mathbb{E}[R] = \\dfrac{1}{T}\\sum_{t=1}^{T} r_t',
        formulaExplained: 'r<sub>t</sub> — доходность периода t; T — число наблюдений',
        impl: 'Рассчитывается по месячным доходностям из цен закрытия. Затем аннуализируется: <strong>(1&nbsp;+&nbsp;r̄)<sup>12</sup>&nbsp;−&nbsp;1</strong>.',
        tags: ['доходность', 'return', 'прибыль', 'среднее'],
    },
    {
        id: 'annualized_return',
        en: 'Annualized Return',
        ru: 'Годовая доходность',
        category: 'Доходность',
        simple: 'Доходность, приведённая к годовому выражению с учётом сложного процента. Позволяет корректно сравнивать портфели с разными горизонтами.',
        formula: 'R_{\\text{год}} = \\left(1 + \\bar{r}_{\\text{мес}}\\right)^{12} - 1',
        formulaExplained: 'r̄<sub>мес</sub> — средняя месячная доходность в долях единицы',
        impl: 'Геометрическая аннуализация точнее линейной (×12) при высокой волатильности — устраняет систематическое завышение результата.',
        tags: ['годовая', 'annualized', 'compound', 'сложный процент'],
    },
    {
        id: 'payback',
        en: 'Payback Period',
        ru: 'Срок окупаемости',
        category: 'Доходность',
        simple: 'Число периодов, за которое прибыль портфеля возместит начальные вложения при сохранении текущей доходности.',
        formula: 'T_{\\text{окуп}} = \\dfrac{B}{\\Pi_{\\text{пер}}}',
        formulaExplained: 'B — бюджет портфеля; Π<sub>пер</sub> — ожидаемая прибыль за один период',
        impl: 'Рассчитывается только при положительной доходности. При выборе периода «год» автоматически пересчитывается в годы.',
        tags: ['окупаемость', 'payback', 'срок'],
    },

    // ─── Риск ─────────────────────────────────────────────────────────
    {
        id: 'volatility',
        en: 'Volatility',
        ru: 'Волатильность',
        category: 'Риск',
        simple: 'Стандартное отклонение доходностей — мера разброса результатов вокруг среднего значения. Высокая волатильность означает широкий диапазон возможных исходов.',
        formula: '\\sigma = \\sqrt{\\dfrac{1}{T-1}\\sum_{t=1}^{T}\\left(r_t - \\bar{r}\\right)^2}',
        formulaExplained: 'r̄ — среднее доходностей; делитель T−1 даёт несмещённую оценку (поправка Бесселя)',
        impl: 'Вычисляется по месячным доходностям, затем аннуализируется умножением на <strong>√12</strong>. Отображается как процент от стоимости портфеля.',
        tags: ['волатильность', 'volatility', 'риск', 'σ', 'std'],
    },
    {
        id: 'var',
        en: 'Value at Risk (VaR)',
        ru: 'Стоимость под риском',
        category: 'Риск',
        simple: 'Максимальный убыток, не превышаемый с вероятностью 95%. В 5% наихудших сценариев потери превысят это пороговое значение.',
        formula: '\\mathrm{VaR}_{95} = -Q_{0.05}(r)',
        formulaExplained: 'Q<sub>0.05</sub>(r) — квантиль уровня 0.05 (5-й перцентиль) эмпирического распределения доходностей',
        impl: 'Исторический метод: все месячные доходности сортируются по возрастанию, берётся 5-й перцентиль. Не предполагает нормальности распределения.',
        tags: ['VaR', 'риск', 'убыток', 'квантиль', 'перцентиль'],
    },
    {
        id: 'cvar',
        en: 'CVaR / Expected Shortfall',
        ru: 'Условная стоимость под риском',
        category: 'Риск',
        simple: 'Математическое ожидание убытка при условии, что он превысил VaR. Более консервативная и когерентная мера риска, чем VaR.',
        formula: '\\mathrm{CVaR}_{95} = -\\,\\mathbb{E}\\!\\left[r_t \\mid r_t \\leq Q_{0.05}(r)\\right]',
        formulaExplained: 'Среднее доходностей в левом хвосте — 5% периодов с максимальными потерями',
        impl: 'Среднее арифметическое всех доходностей ниже 5-го перцентиля. Возвращается в процентах. Целевая функция модели <strong>Min CVaR</strong>.',
        tags: ['CVaR', 'ES', 'expected shortfall', 'хвостовой риск'],
    },
    {
        id: 'max_drawdown',
        en: 'Maximum Drawdown',
        ru: 'Максимальная просадка',
        category: 'Риск',
        simple: 'Наибольшее относительное снижение стоимости портфеля от исторического пика до последующего минимума. Показывает максимальный реализованный убыток инвестора.',
        formula: '\\mathrm{MDD} = \\max_{t}\\left(\\frac{V_{\\mathrm{peak}}(t) - V_t}{V_{\\mathrm{peak}}(t)}\\right)',
        formulaExplained: 'V<sub>peak</sub>(t) — максимальная стоимость до момента t; V<sub>t</sub> — стоимость в момент t',
        impl: 'Рассчитывается по кумулятивным доходностям за весь выбранный период. Отображается в процентах.',
        tags: ['drawdown', 'просадка', 'MDD', 'пик'],
    },

    // ─── Коэффициенты качества ────────────────────────────────────────
    {
        id: 'sharpe',
        en: 'Sharpe Ratio',
        ru: 'Коэффициент Шарпа',
        category: 'Коэффициенты',
        simple: 'Избыточная доходность портфеля сверх безрисковой ставки на единицу принятого риска. Значение выше 1 считается приемлемым, выше 2 — превосходным.',
        formula: '\\mathrm{SR} = \\dfrac{\\mathbb{E}[R] - R_f}{\\sigma}',
        formulaExplained: 'R<sub>f</sub> — безрисковая ставка; σ — стандартное отклонение избыточной доходности',
        impl: 'Числитель — разность средней месячной и безрисковой доходности; знаменатель — σ месячных доходностей. R<sub>f,мес</sub> = R<sub>f,год</sub> / 12.',
        tags: ['Sharpe', 'шарп', 'SR', 'качество'],
    },
    {
        id: 'sortino',
        en: 'Sortino Ratio',
        ru: 'Коэффициент Сортино',
        category: 'Коэффициенты',
        simple: 'Модификация коэффициента Шарпа: в знаменателе учитывается только нисходящая волатильность. Более справедлив, поскольку рост не трактуется как риск.',
        formula: '\\mathrm{SoR} = \\dfrac{\\mathbb{E}[R] - R_f}{\\sigma_{\\downarrow}}',
        formulaExplained: 'σ<sub>↓</sub> = √ E[min(r<sub>t</sub> − R<sub>f</sub>, 0)²] — нисходящее стандартное отклонение',
        impl: 'Учитываются только периоды, когда доходность ниже безрисковой ставки. Чем выше — тем лучше соотношение доходности к «плохому» риску.',
        tags: ['Sortino', 'сортино', 'нисходящий', 'downside'],
    },
    {
        id: 'diversification_ratio',
        en: 'Diversification Ratio',
        ru: 'Коэффициент диверсификации',
        category: 'Коэффициенты',
        simple: 'Отношение средневзвешенной волатильности компонентов к волатильности портфеля. Значение больше 1 подтверждает реальный диверсификационный эффект.',
        formula: '\\mathrm{DR} = \\dfrac{\\displaystyle\\sum_{i=1}^{n} w_i\\,\\sigma_i}{\\sigma_p}',
        formulaExplained: 'w<sub>i</sub>, σ<sub>i</sub> — вес и волатильность актива i; σ<sub>p</sub> — волатильность портфеля',
        impl: 'DR ≥ 1 всегда. Чем больше значение, тем эффективнее диверсификация снижает портфельный риск относительно суммы рисков компонентов.',
        tags: ['диверсификация', 'DR', 'diversification'],
    },

    // ─── Методы оптимизации ───────────────────────────────────────────
    {
        id: 'max_sharpe',
        en: 'Maximum Sharpe Ratio',
        ru: 'Максимальный Sharpe',
        category: 'Методы оптимизации',
        simple: 'Классическая задача Марковица: поиск весов, максимизирующих отношение избыточной доходности к риску. Формирует касательный портфель на эффективной границе.',
        formula: '\\max_{\\mathbf{w}}\\;\\dfrac{\\boldsymbol{\\mu}^\\top\\mathbf{w} - R_f}{\\sqrt{\\mathbf{w}^\\top\\boldsymbol{\\Sigma}\\,\\mathbf{w}}}',
        formulaExplained: 'μ — вектор ожидаемых доходностей; Σ — ковариационная матрица; w — вектор весов',
        impl: 'Численная оптимизация методом SLSQP. Ограничения: Σw<sub>i</sub> = 1, w<sub>i</sub> ≥ 0. Поддерживаются пользовательские ограничения на веса.',
        tags: ['Max Sharpe', 'марковиц', 'оптимизация'],
    },
    {
        id: 'min_volatility',
        en: 'Minimum Volatility',
        ru: 'Минимальная волатильность',
        category: 'Методы оптимизации',
        simple: 'Поиск портфеля с наименьшей дисперсией вне зависимости от доходности. Оптимален для инвесторов с приоритетом сохранения капитала над приростом.',
        formula: '\\min_{\\mathbf{w}}\\;\\mathbf{w}^\\top\\boldsymbol{\\Sigma}\\,\\mathbf{w} \\quad \\text{при}\\;\\mathbf{1}^\\top\\mathbf{w}=1,\\;\\mathbf{w}\\geq\\mathbf{0}',
        formulaExplained: 'Минимизация квадратичной формы дисперсии портфеля при условии нормировки весов',
        impl: 'Имеет аналитическое решение: w* ∝ Σ⁻¹1. Работает быстрее других методов. Известен как <strong>MVP</strong> (Minimum Variance Portfolio).',
        tags: ['Min Vol', 'минимальный риск', 'MVP', 'консервативный'],
    },
    {
        id: 'risk_parity',
        en: 'Risk Parity',
        ru: 'Паритет рисков',
        category: 'Методы оптимизации',
        simple: 'Распределение весов так, чтобы каждый актив вносил одинаковый вклад в суммарный риск портфеля. Активы с низкой волатильностью получают бо́льший вес.',
        formula: 'w_i\\cdot(\\boldsymbol{\\Sigma}\\mathbf{w})_i = \\dfrac{\\sigma_p^2}{n} \\quad \\forall\\,i',
        formulaExplained: 'Вклад каждого из n активов в дисперсию σ²<sub>p</sub> одинаков',
        impl: '<strong>Только профессиональный режим.</strong> Итеративная оптимизация (SLSQP) с целевой функцией равенства вкладов в риск.',
        tags: ['Risk Parity', 'ERC', 'паритет'],
    },
    {
        id: 'min_cvar',
        en: 'Minimum CVaR',
        ru: 'Минимальный CVaR',
        category: 'Методы оптимизации',
        simple: 'Минимизация средних потерь в 5% наихудших сценариев. Лучше защищает от кризисных событий и «чёрных лебедей» по сравнению с Min Volatility.',
        formula: '\\min_{\\mathbf{w}}\\;\\mathrm{CVaR}_{95}(\\mathbf{w}) = \\min_{\\mathbf{w}}\\left(-\\mathbb{E}\\!\\left[\\mathbf{r}^\\top\\mathbf{w} \\mid \\mathbf{r}^\\top\\mathbf{w} \\leq Q_{0.05}\\right]\\right)',
        formulaExplained: 'Минимизация условного математического ожидания убытка в левом хвосте',
        impl: '<strong>Только профессиональный режим.</strong> Рассчитывается по историческим сценариям — без предположений о нормальности распределения доходностей.',
        tags: ['Min CVaR', 'хвостовой риск', 'ES'],
    },
    {
        id: 'monte_carlo',
        en: 'Monte Carlo',
        ru: 'Метод Монте-Карло',
        category: 'Методы оптимизации',
        simple: 'Генерация 10 000 случайных портфелей с выбором наилучшего по коэффициенту Шарпа. Визуализирует всё пространство допустимых портфелей и эффективную границу.',
        formula: '\\mathbf{w}^{(k)} \\sim \\mathrm{Dir}(\\boldsymbol{\\alpha}),\\quad \\hat{\\mathbf{w}} = \\underset{k}{\\arg\\max}\\;\\mathrm{SR}\\!\\left(\\mathbf{w}^{(k)}\\right)',
        formulaExplained: 'Случайная выборка весов из распределения Дирихле; выбор w с максимальным Sharpe Ratio',
        impl: 'Фиксированный seed = 42 (воспроизводимость). <strong>10 000 итераций.</strong> Даёт наглядную карту возможностей, но не гарантирует глобальный оптимум.',
        tags: ['Monte Carlo', 'монте-карло', 'симуляция'],
    },
    {
        id: 'equal_weight',
        en: 'Equal Weight (1/N)',
        ru: 'Равные веса',
        category: 'Методы оптимизации',
        simple: 'Наивная стратегия равномерного распределения капитала между всеми активами. Удивительно часто конкурирует со сложными моделями на длинных горизонтах.',
        formula: 'w_i = \\dfrac{1}{n}, \\quad i = 1, \\ldots, n',
        formulaExplained: 'n — число активов; все веса равны и в сумме дают 1',
        impl: 'Используется как <strong>эталонный бенчмарк</strong>. В режиме «Все модели» всегда присутствует в сравнительной таблице.',
        tags: ['Equal Weight', '1/N', 'бенчмарк', 'равные веса'],
    },

    // ─── Портфельная теория ───────────────────────────────────────────
    {
        id: 'efficient_frontier',
        en: 'Efficient Frontier',
        ru: 'Эффективная граница',
        category: 'Портфельная теория',
        simple: 'Множество портфелей, обеспечивающих максимальную доходность при заданном уровне риска. Теоретическая основа современной портфельной теории Марковица (1952).',
        formula: '\\mathcal{EF} = \\bigl\\{\\mathbf{w}^*:\\nexists\\,\\mathbf{w}\\;\\text{s.t.}\\;\\sigma(\\mathbf{w}){<}\\sigma(\\mathbf{w}^*)\\;\\text{и}\\;\\mu(\\mathbf{w}){\\geq}\\mu(\\mathbf{w}^*)\\bigr\\}',
        formulaExplained: 'Парето-оптимальное множество: нельзя снизить риск без потери доходности и наоборот',
        impl: 'Строится методом Монте-Карло (10 000 точек). Отмечены: <strong>Max Sharpe</strong> (★) и <strong>Min Volatility</strong> (◆). Ваш текущий портфель показан отдельной меткой.',
        tags: ['Efficient Frontier', 'эффективная граница', 'Марковиц', 'MPT'],
    },
    {
        id: 'covariance',
        en: 'Covariance Matrix',
        ru: 'Ковариационная матрица',
        category: 'Портфельная теория',
        simple: 'Матрица совместной изменчивости доходностей активов. Ключевой математический объект портфельной оптимизации: определяет риск любого линейного портфеля.',
        formula: '\\Sigma_{ij} = \\mathrm{Cov}(r_i,\\,r_j) = \\mathbb{E}\\!\\left[(r_i{-}\\mu_i)(r_j{-}\\mu_j)\\right]',
        formulaExplained: 'Диагональ Σ<sub>ii</sub> = σ²<sub>i</sub> — дисперсия актива; внедиагональ — ковариации пар активов',
        impl: 'Оценивается по месячным доходностям (выборочная ковариация). Доступна в <strong>профессиональном режиме</strong> в виде тепловой карты.',
        tags: ['ковариация', 'Σ', 'матрица'],
    },
    {
        id: 'correlation',
        en: 'Correlation',
        ru: 'Корреляция',
        category: 'Портфельная теория',
        simple: 'Нормированная ковариация в диапазоне [−1, +1]. Показывает направление и силу линейной зависимости между доходностями двух активов.',
        formula: '\\rho_{ij} = \\dfrac{\\Sigma_{ij}}{\\sigma_i\\,\\sigma_j}',
        formulaExplained: 'ρ = +1: активы движутся синхронно; ρ = −1: противоположно; ρ = 0: независимы',
        impl: 'Тепловая карта корреляций доступна в <strong>профессиональном режиме.</strong> Зелёный = низкая корреляция (диверсификация работает), красный = высокая.',
        tags: ['корреляция', 'ρ', 'correlation'],
    },
    {
        id: 'risk_free_rate',
        en: 'Risk-Free Rate',
        ru: 'Безрисковая ставка',
        category: 'Портфельная теория',
        simple: 'Теоретическая доходность актива без кредитного риска — как правило, краткосрочных государственных облигаций США (T-Bill). Точка отсчёта для премии за риск.',
        formula: 'R_{f,\\text{мес}} = \\dfrac{R_{f,\\text{год}}}{12}',
        formulaExplained: 'Линейный перевод в месячную ставку — стандарт для краткосрочных расчётов Шарпа и Сортино',
        impl: 'Задаётся в параметрах модели (по умолчанию <strong>2–4%</strong> годовых). Мини-опрос подставляет значение автоматически по профилю риска инвестора.',
        tags: ['безрисковая', 'R_f', 'T-Bill', 'risk-free'],
    },
];


// ══════════════════════════════════════════════════════════════════════
// KATEX LOADER
// ══════════════════════════════════════════════════════════════════════

let _katexLoaded    = false;
let _activeCategory = 'Все';
let _searchQuery    = '';

function loadKatex(cb) {
    if (window.katex) { _katexLoaded = true; cb(); return; }

    const link   = document.createElement('link');
    link.rel     = 'stylesheet';
    link.href    = 'https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css';
    document.head.appendChild(link);

    const script    = document.createElement('script');
    script.src      = 'https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js';
    script.onload   = () => { _katexLoaded = true; cb(); };
    script.onerror  = () => { _katexLoaded = false; cb(); };
    document.head.appendChild(script);
}

function renderLatex(latex, display = true) {
    if (_katexLoaded && window.katex) {
        try {
            return katex.renderToString(latex, { throwOnError: false, displayMode: display });
        } catch(e) { /* fallback */ }
    }
    // Красивый fallback без KaTeX
    return `<span style="font-style:italic;font-family:'Georgia',serif;font-size:15px;letter-spacing:.03em;">${escH(latex)}</span>`;
}


// ══════════════════════════════════════════════════════════════════════
// INIT
// ══════════════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    loadKatex(() => {
        buildTabs();
        renderGlossary();
        updateCount();
    });

    document.getElementById('glossarySearch')?.addEventListener('input', e => {
        _searchQuery = e.target.value.trim().toLowerCase();
        renderGlossary();
        updateCount();
    });
});


// ══════════════════════════════════════════════════════════════════════
// TABS
// ══════════════════════════════════════════════════════════════════════

function buildTabs() {
    const cats      = ['Все', ...new Set(GLOSSARY_TERMS.map(t => t.category))];
    const container = document.getElementById('glossaryTabs');
    if (!container) return;

    container.innerHTML = cats.map(c => `
        <button class="glossary-tab ${c === _activeCategory ? 'glossary-tab--active' : ''}"
                data-cat="${escH(c)}">${escH(c)}</button>
    `).join('');

    container.addEventListener('click', e => {
        const btn = e.target.closest('[data-cat]');
        if (!btn) return;
        _activeCategory = btn.dataset.cat;
        container.querySelectorAll('.glossary-tab')
            .forEach(b => b.classList.toggle('glossary-tab--active', b.dataset.cat === _activeCategory));
        renderGlossary();
        updateCount();
    });
}


// ══════════════════════════════════════════════════════════════════════
// RENDER
// ══════════════════════════════════════════════════════════════════════

function renderGlossary() {
    const grid  = document.getElementById('glossaryGrid');
    const empty = document.getElementById('glossaryEmpty');
    if (!grid) return;

    const filtered = GLOSSARY_TERMS.filter(t => {
        const catOk = _activeCategory === 'Все' || t.category === _activeCategory;
        if (!catOk) return false;
        if (!_searchQuery) return true;
        const q = _searchQuery;
        return (
            t.ru.toLowerCase().includes(q)     ||
            t.en.toLowerCase().includes(q)     ||
            t.simple.toLowerCase().includes(q) ||
            (t.tags || []).some(tag => tag.toLowerCase().includes(q))
        );
    });

    grid.innerHTML = filtered.map(t => renderCard(t)).join('');
    if (empty) empty.style.display = filtered.length ? 'none' : 'block';
}

function renderCard(t) {
    return `
    <div class="glossary-card" id="term-${escH(t.id)}">
        <div class="glossary-term">
            ${escH(t.ru)}
            <span class="glossary-term-en">${escH(t.en)}</span>
        </div>
        <div class="glossary-simple">${escH(t.simple)}</div>
        <div style="
            background:rgba(0,0,0,.28);
            border:1px solid rgba(161,163,100,.18);
            border-radius:10px;
            padding:14px 18px;
            margin:10px 0 6px;
            overflow-x:auto;
            text-align:center;
        ">${renderLatex(t.formula, true)}</div>
        <div style="font-size:11px;color:var(--text-muted);margin-bottom:10px;
                    line-height:1.5;text-align:center;">
            ${t.formulaExplained}
        </div>
        <div class="glossary-impl">💡 В системе: ${t.impl}</div>
    </div>`;
}

function updateCount() {
    const visible = GLOSSARY_TERMS.filter(t => {
        const catOk = _activeCategory === 'Все' || t.category === _activeCategory;
        if (!catOk) return false;
        if (!_searchQuery) return true;
        const q = _searchQuery;
        return (
            t.ru.toLowerCase().includes(q)     ||
            t.en.toLowerCase().includes(q)     ||
            t.simple.toLowerCase().includes(q) ||
            (t.tags || []).some(tag => tag.toLowerCase().includes(q))
        );
    });
    const el = document.getElementById('glossaryCount');
    if (el) el.textContent = `${visible.length} терминов`;
}


// ══════════════════════════════════════════════════════════════════════
// UTILS
// ══════════════════════════════════════════════════════════════════════

function escH(s) {
    return String(s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
}


// ══════════════════════════════════════════════════════════════════════
// MODAL (вызывается из results.js через term-link)
// ══════════════════════════════════════════════════════════════════════

window.GlossaryModal = {
    open(termId) {
        const term = GLOSSARY_TERMS.find(t => t.id === termId);
        if (!term) return;

        document.getElementById('glossaryModal')?.remove();

        const formulaHtml = renderLatex(term.formula, true);

        const modal = document.createElement('div');
        modal.id = 'glossaryModal';
        modal.style.cssText = `
            position:fixed;inset:0;z-index:9999;
            display:flex;align-items:center;justify-content:center;
            background:rgba(0,0,0,.72);backdrop-filter:blur(6px);
            padding:20px;
        `;
        modal.innerHTML = `
            <div style="
                background:var(--bg,#111);
                border:1.5px solid var(--border);
                border-radius:18px;
                padding:28px 30px;
                max-width:580px;
                width:100%;
                box-shadow:0 24px 80px rgba(0,0,0,.6);
                position:relative;
            ">
                <button id="glossaryModalClose" style="
                    position:absolute;top:14px;right:16px;
                    background:transparent;border:none;
                    color:var(--text-muted,#888);font-size:20px;
                    cursor:pointer;line-height:1;padding:4px 8px;
                    border-radius:6px;
                " title="Закрыть">✕</button>

                <div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:4px;">
                    <span style="font-size:19px;font-weight:700;color:var(--text,#fff);">${escH(term.ru)}</span>
                    <span style="font-size:12px;font-weight:600;color:var(--accent,#a1a364);
                                 background:rgba(161,163,100,.12);padding:3px 9px;border-radius:5px;">
                        ${escH(term.en)}
                    </span>
                </div>
                <div style="font-size:11px;color:var(--text-muted);margin-bottom:14px;
                            text-transform:uppercase;letter-spacing:.07em;">${escH(term.category)}</div>

                <p style="font-size:14px;color:var(--text-muted);margin-bottom:16px;line-height:1.65;">
                    ${escH(term.simple)}
                </p>

                <div style="
                    background:rgba(0,0,0,.35);
                    border:1px solid rgba(161,163,100,.22);
                    border-radius:10px;
                    padding:16px 20px;
                    margin-bottom:8px;
                    overflow-x:auto;
                    text-align:center;
                ">${formulaHtml}</div>

                <div style="font-size:11px;color:var(--text-muted);margin-bottom:16px;
                            text-align:center;line-height:1.5;">
                    ${term.formulaExplained}
                </div>

                <div style="font-size:13px;color:var(--text-muted);
                            border-top:1px solid var(--border);
                            padding-top:14px;line-height:1.65;">
                    💡 В системе: ${term.impl}
                </div>

                <div style="margin-top:16px;text-align:right;">
                    <a href="glossary.html#term-${escH(term.id)}"
                       style="font-size:12px;color:var(--accent,#a1a364);text-decoration:none;">
                        📖 Открыть в словаре →
                    </a>
                </div>
            </div>`;

        document.body.appendChild(modal);
        modal.addEventListener('click', e => { if (e.target === modal) modal.remove(); });
        document.getElementById('glossaryModalClose')?.addEventListener('click', () => modal.remove());
        const esc = e => {
            if (e.key === 'Escape') { modal.remove(); document.removeEventListener('keydown', esc); }
        };
        document.addEventListener('keydown', esc);
    }
};
