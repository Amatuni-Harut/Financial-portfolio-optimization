/**
 * glossary.js — Ֆինանսական տերմինների բառարան. AssetAlpha v2.6
 *
 * Формулы через KaTeX. Языки: HY / RU / EN.
 * Структура каждого термина:
 *   id, ru, en, hy              — названия на трёх языках
 *   simple, simple_en, simple_hy — краткое описание
 *   impl,   impl_en,   impl_hy  — «В системе»
 *   formula                      — LaTeX (не переводится)
 *   formulaExplained, _en, _hy  — расшифровка формулы
 *   category                     — внутренний ключ на русском (для фильтрации)
 *   tags                         — поисковые теги
 */

const GLOSSARY_TERMS = [

    // ─── Եկամտաբերություն / Доходность / Returns ──────────────────────
    {
        id: 'return',
        ru: 'Ожидаемая доходность',
        en: 'Expected Return',
        hy: 'Ակնկալվող եկամտաբերություն',
        category: 'Доходность',
        simple:    'Среднеарифметическая доходность актива или портфеля за выбранный период. Служит оценкой будущей доходности на основе исторических данных.',
        simple_en: 'The arithmetic mean return of an asset or portfolio over the selected period. Used to estimate future returns based on historical data.',
        simple_hy: 'Ակտիվի կամ պորտֆելի միջին թվաբանական եկամտաբերությունը ընտրված ժամանակահատվածում։ Ծառայում է որպես ապագա եկամտաբերության գնահատական՝ հիմնված պատմական տվյալների վրա։',
        formula: '\\mathbb{E}[R] = \\dfrac{1}{T}\\sum_{t=1}^{T} r_t',
        formulaExplained:    'r<sub>t</sub> — доходность периода t; T — число наблюдений',
        formulaExplained_en: 'r<sub>t</sub> — return in period t; T — number of observations',
        formulaExplained_hy: 'r<sub>t</sub> — t ժամանակաշրջանի եկամտաբերություն; T — դիտարկումների քանակ',
        impl:    'Рассчитывается по месячным доходностям из цен закрытия. Затем аннуализируется: <strong>(1&nbsp;+&nbsp;r̄)<sup>12</sup>&nbsp;−&nbsp;1</strong>.',
        impl_en: 'Calculated from monthly returns using closing prices. Then annualized: <strong>(1&nbsp;+&nbsp;r̄)<sup>12</sup>&nbsp;−&nbsp;1</strong>.',
        impl_hy: 'Հաշվարկվում է ամսական եկամտաբերություններից՝ փակման գներով։ Ապա տարեկանացվում է. <strong>(1&nbsp;+&nbsp;r̄)<sup>12</sup>&nbsp;−&nbsp;1</strong>։',
        tags: ['доходность', 'return', 'прибыль', 'среднее', 'ակնկալվող եկամտաբերություն', 'expected return'],
    },
    {
        id: 'annualized_return',
        ru: 'Годовая доходность',
        en: 'Annualized Return',
        hy: 'Տարեկանացված եկամտաբերություն',
        category: 'Доходность',
        simple:    'Доходность, приведённая к годовому выражению с учётом сложного процента. Позволяет корректно сравнивать портфели с разными горизонтами.',
        simple_en: 'Return expressed on an annual basis accounting for compounding. Allows correct comparison of portfolios with different time horizons.',
        simple_hy: 'Եկամտաբերություն՝ բերված տարեկան արտահայտության, հաշվի առնելով բարդ տոկոսը։ Թույլ է տալիս ճիշտ համեմատել տարբեր հորիզոններ ունեցող պորտֆելները։',
        formula: 'R_{\\text{год}} = \\left(1 + \\bar{r}_{\\text{мес}}\\right)^{12} - 1',
        formulaExplained:    'r̄<sub>мес</sub> — средняя месячная доходность в долях единицы',
        formulaExplained_en: 'r̄<sub>mo</sub> — average monthly return as a fraction',
        formulaExplained_hy: 'r̄<sub>ամս</sub> — ամսական միջին եկամտաբերությունը կոտորակային արժեքով',
        impl:    'Геометрическая аннуализация точнее линейной (×12) при высокой волатильности — устраняет систематическое завышение результата.',
        impl_en: 'Geometric annualization is more accurate than linear (×12) at high volatility — eliminates systematic upward bias.',
        impl_hy: 'Գեոմետրիական տարեկանացումն ավելի ճշգրիտ է, քան գծայինը (×12) բարձր վոլատիլության դեպքում՝ վերացնում է արդյունքի համակարգային ուռճացումը։',
        tags: ['годовая', 'annualized', 'compound', 'сложный процент', 'տարեկանացված եկամտաբերություն'],
    },
    {
        id: 'payback',
        ru: 'Срок окупаемости',
        en: 'Payback Period',
        hy: 'Ծախսածածկման ժամկետ',
        category: 'Доходность',
        simple:    'Число периодов, за которое прибыль портфеля возместит начальные вложения при сохранении текущей доходности.',
        simple_en: 'Number of periods for portfolio profit to recover the initial investment at current return rate.',
        simple_hy: 'Ժամանակահատվածների քանակը, որի ընթացքում պորտֆելի շահույթը կփոխհատուցի սկզբնական ներդրումը՝ պահպանելով ընթացիկ եկամտաբերությունը։',
        formula: 'T_{\\text{окуп}} = \\dfrac{B}{\\Pi_{\\text{пер}}}',
        formulaExplained:    'B — бюджет портфеля; Π<sub>пер</sub> — ожидаемая прибыль за один период',
        formulaExplained_en: 'B — portfolio budget; Π<sub>per</sub> — expected profit per period',
        formulaExplained_hy: 'B — պորտֆելի բյուջե; Π<sub>per</sub> — մեկ ժամանակաշրջանի սպասվող շահույթ',
        impl:    'Рассчитывается только при положительной доходности. При выборе периода «год» автоматически пересчитывается в годы.',
        impl_en: 'Calculated only when return is positive. When period is "year", automatically converted to years.',
        impl_hy: 'Հաշվարկվում է միայն դրական եկամտաբերության դեպքում։ «Տարի» ժամանակաշրջանի ընտրությամբ ինքնաբերաբար վերահաշվարկվում է տարիներով։',
        tags: ['окупаемость', 'payback', 'срок', 'ծախսածածկման ժամկետ'],
    },

    // ─── Ռիսկ / Риск / Risk ──────────────────────────────────────────
    {
        id: 'volatility',
        ru: 'Волатильность',
        en: 'Volatility',
        hy: 'Վոլատիլություն',
        category: 'Риск',
        simple:    'Стандартное отклонение доходностей — мера разброса результатов вокруг среднего значения. Высокая волатильность означает широкий диапазон возможных исходов.',
        simple_en: 'Standard deviation of returns — a measure of dispersion around the mean. High volatility means a wide range of possible outcomes.',
        simple_hy: 'Եկամտաբերությունների ստանդարտ շեղումը՝ միջին արժեքի շուրջ ցրվածության չափանիշ։ Բարձր վոլատիլությունը նշանակում է հնարավոր ելքերի լայն շրջանակ։',
        formula: '\\sigma = \\sqrt{\\dfrac{1}{T-1}\\sum_{t=1}^{T}\\left(r_t - \\bar{r}\\right)^2}',
        formulaExplained:    'r̄ — среднее доходностей; делитель T−1 даёт несмещённую оценку (поправка Бесселя)',
        formulaExplained_en: 'r̄ — mean return; divisor T−1 gives unbiased estimate (Bessel\'s correction)',
        formulaExplained_hy: 'r̄ — եկամտաբերությունների միջին; T−1 — Բեսսելի ուղղում անաչառ գնահատման համար',
        impl:    'Вычисляется по месячным доходностям, затем аннуализируется умножением на <strong>√12</strong>. Отображается как процент от стоимости портфеля.',
        impl_en: 'Computed from monthly returns, then annualized by multiplying by <strong>√12</strong>. Displayed as a percentage of portfolio value.',
        impl_hy: 'Հաշվարկվում է ամսական եկամտաբերություններից, ապա տարեկանացվում <strong>√12</strong>-ով բազմապատկելով։ Ցուցադրվում է պորտֆելի արժեքի տոկոսով։',
        tags: ['волатильность', 'volatility', 'риск', 'σ', 'std', 'վոլատիլություն'],
    },
    {
        id: 'var',
        ru: 'Стоимость под риском (VaR)',
        en: 'Value at Risk (VaR)',
        hy: 'Ռիսկի ենթակա արժեք (VaR)',
        category: 'Риск',
        simple:    'Максимальный убыток, не превышаемый с вероятностью 95%. В 5% наихудших сценариев потери превысят это пороговое значение.',
        simple_en: 'Maximum loss not exceeded with 95% probability. In the worst 5% of scenarios, losses will exceed this threshold.',
        simple_hy: 'Առավելագույն վնասը, որը չի գերազանցվի 95% հավանականությամբ։ Վատթարագույն 5% սցենարներում կորուստները կգերազանցեն այս շեմը։',
        formula: '\\mathrm{VaR}_{95} = -Q_{0.05}(r)',
        formulaExplained:    'Q<sub>0.05</sub>(r) — квантиль уровня 0.05 (5-й перцентиль) эмпирического распределения доходностей',
        formulaExplained_en: 'Q<sub>0.05</sub>(r) — 5th percentile of empirical return distribution',
        formulaExplained_hy: 'Q<sub>0.05</sub>(r) — եկամտաբերությունների էմպիրիկ բաշխման 5-րդ պերցենտիլ',
        impl:    'Исторический метод: все месячные доходности сортируются по возрастанию, берётся 5-й перцентиль. Не предполагает нормальности распределения.',
        impl_en: 'Historical method: all monthly returns are sorted in ascending order, 5th percentile is taken. Does not assume normal distribution.',
        impl_hy: 'Պատմական մեթոդ. բոլոր ամսական եկամտաբերությունները դասավորվում են աճման կարգով, վերցվում է 5-րդ պերցենտիլը։ Նորմալ բաշխում չի ենթադրվում։',
        tags: ['VaR', 'риск', 'убыток', 'квантиль', 'перцентиль', 'ռիսկի ենթակա արժեք'],
    },
    {
        id: 'cvar',
        ru: 'Условная стоимость под риском (CVaR)',
        en: 'CVaR / Expected Shortfall',
        hy: 'Պայմանական ռիսկի ենթակա արժեք (CVaR)',
        category: 'Риск',
        simple:    'Математическое ожидание убытка при условии, что он превысил VaR. Более консервативная и когерентная мера риска, чем VaR.',
        simple_en: 'Expected loss given that it exceeds VaR. A more conservative and coherent risk measure than VaR.',
        simple_hy: 'Վնասի մաթեմատիկական ակնկալիքն այն պայմանով, որ այն գերազանցել է VaR-ը։ Ավելի կոնսերվատիվ և համահունչ ռիսկի չափանիշ, քան VaR-ը։',
        formula: '\\mathrm{CVaR}_{95} = -\\,\\mathbb{E}\\!\\left[r_t \\mid r_t \\leq Q_{0.05}(r)\\right]',
        formulaExplained:    'Среднее доходностей в левом хвосте — 5% периодов с максимальными потерями',
        formulaExplained_en: 'Mean of returns in the left tail — 5% of periods with max losses',
        formulaExplained_hy: 'Ձախ պոչի 5% — առավելագույն կորուստներով ժամանակաշրջանների միջինը',
        impl:    'Среднее арифметическое всех доходностей ниже 5-го перцентиля. Возвращается в процентах. Целевая функция модели <strong>Min CVaR</strong>.',
        impl_en: 'Arithmetic mean of all returns below the 5th percentile. Returned as a percentage. Objective function of the Min CVaR model.',
        impl_hy: 'Բոլոր եկամտաբերությունների թվաբանական միջինն է, որոնք ցածր են 5-րդ պերցենտիլից։ Վերադարձվում է տոկոսներով։ <strong>Min CVaR</strong> մոդելի նպատակային ֆունկցիան է։',
        tags: ['CVaR', 'ES', 'expected shortfall', 'хвостовой риск', 'պայմանական ռիսկի ենթակա արժեք'],
    },
    {
        id: 'max_drawdown',
        ru: 'Максимальная просадка (MDD)',
        en: 'Maximum Drawdown (MDD)',
        hy: 'Առավելագույն անկում (MDD)',
        category: 'Риск',
        simple:    'Наибольшее относительное снижение стоимости портфеля от исторического пика до последующего минимума. Показывает максимальный реализованный убыток инвестора.',
        simple_en: 'Largest relative decline in portfolio value from a historical peak to a subsequent trough. Shows the maximum realized investor loss.',
        simple_hy: 'Պորտֆելի արժեքի ամենամեծ հարաբերական անկումն ու պատմական գագաթնակետից մինչև հաջորդ նվազագույնը։ Ցույց է տալիս ներդրողի առավելագույն իրացված վնասը։',
        formula: '\\mathrm{MDD} = \\max_{t}\\left(\\frac{V_{\\mathrm{peak}}(t) - V_t}{V_{\\mathrm{peak}}(t)}\\right)',
        formulaExplained:    'V<sub>peak</sub>(t) — максимальная стоимость до момента t; V<sub>t</sub> — стоимость в момент t',
        formulaExplained_en: 'V<sub>peak</sub>(t) — max value before t; V<sub>t</sub> — value at t',
        formulaExplained_hy: 'V<sub>peak</sub>(t) — t պահից առաջ առավելագույն արժեքը; V<sub>t</sub> — արժեքն t պահին',
        impl:    'Рассчитывается по кумулятивным доходностям за весь выбранный период. Отображается в процентах.',
        impl_en: 'Calculated from cumulative returns over the entire selected period. Displayed in percent.',
        impl_hy: 'Հաշվարկվում է ամբողջ ժամանակահատվածի կուտակային եկամտաբերության հիման վրա։ Ցուցադրվում է տոկոսներով։',
        tags: ['drawdown', 'просадка', 'MDD', 'пик', 'առավելագույն անկում'],
    },

    // ─── Գործակիցներ / Коэффициенты / Ratios ─────────────────────────
    {
        id: 'sharpe',
        ru: 'Коэффициент Шарпа',
        en: 'Sharpe Ratio',
        hy: 'Շարպի գործակից',
        category: 'Коэффициенты',
        simple:    'Избыточная доходность портфеля сверх безрисковой ставки на единицу принятого риска. Значение выше 1 считается приемлемым, выше 2 — превосходным.',
        simple_en: 'Excess portfolio return above the risk-free rate per unit of risk taken. A value above 1 is acceptable, above 2 is excellent.',
        simple_hy: 'Պորտֆելի հավելյալ եկամտաբերությունն անռիսկ դրույքի նկատմամբ՝ ռիսկի մեկ միավորի դիմաց։ 1-ից բարձր արժեքն ընդունելի է, 2-ից բարձրը՝ գերազանց։',
        formula: '\\mathrm{SR} = \\dfrac{\\mathbb{E}[R] - R_f}{\\sigma}',
        formulaExplained:    'R<sub>f</sub> — безрисковая ставка; σ — стандартное отклонение избыточной доходности',
        formulaExplained_en: 'R<sub>f</sub> — risk-free rate; σ — std dev of excess returns',
        formulaExplained_hy: 'R<sub>f</sub> — անռիսկ տոկոսադրույք; σ — ավելցուկ եկամտաբերության ստանդարտ շեղում',
        impl:    'Числитель — разность средней месячной и безрисковой доходности; знаменатель — σ месячных доходностей. R<sub>f,мес</sub> = R<sub>f,год</sub> / 12.',
        impl_en: 'Numerator — difference between average monthly and risk-free return; denominator — σ of monthly returns. R<sub>f,monthly</sub> = R<sub>f,annual</sub> / 12.',
        impl_hy: 'Համարիչ — ամսական և անռիսկ եկամտաբերությունների տարբերությունը; հայտարար — ամսական եկամտաբերությունների σ-ն։ R<sub>f,ամս</sub> = R<sub>f,տ</sub> / 12։',
        tags: ['Sharpe', 'шарп', 'SR', 'качество', 'շарпи գործакիц'],
    },
    {
        id: 'sortino',
        ru: 'Коэффициент Сортино',
        en: 'Sortino Ratio',
        hy: 'Սորտինոյի գործакիц',
        category: 'Коэффициенты',
        simple:    'Модификация коэффициента Шарпа: в знаменателе учитывается только нисходящая волатильность. Более справедлив, поскольку рост не трактуется как риск.',
        simple_en: 'Modification of the Sharpe ratio: only downside volatility is used in the denominator. Fairer since upside moves are not treated as risk.',
        simple_hy: 'Շարփի հարաբերակցության փոփոխություն. հայտարարը հաշվի է առնում միայն նվազող անկայունությունը։ Սա ավելի արդարացի է, քանի որ աճը չի դիտարկվում որպես ռիսկ։',
        formula: '\\mathrm{SoR} = \\dfrac{\\mathbb{E}[R] - R_f}{\\sigma_{\\downarrow}}',
        formulaExplained:    'σ<sub>↓</sub> = √ E[min(r<sub>t</sub> − R<sub>f</sub>, 0)²] — нисходящее стандартное отклонение',
        formulaExplained_en: 'σ<sub>↓</sub> = √ E[min(r<sub>t</sub> − R<sub>f</sub>, 0)²] — downside std dev',
        formulaExplained_hy: 'σ↓ = √ E[min(r t − R f, 0)²] — ստանդարտ շեղում դեպի ներքև',
        impl:    'Учитываются только периоды, когда доходность ниже безрисковой ставки. Чем выше — тем лучше соотношение доходности к «плохому» риску.',
        impl_en: 'Only periods where return is below the risk-free rate are counted. Higher is better for downside-adjusted return efficiency.',
        impl_hy: 'Հաշվի են առնվում միայն այն ժամանակահատվածները, երբ եկամտաբերությունը ցածր է ռիսկից զերծ տոկոսադրույքից։ Որքան բարձր է տոկոսադրույքը, այնքան լավ է եկամտաբերության և ռիսկի հարաբերակցությունը։',
        tags: ['Sortino', 'сортино', 'нисходящий', 'downside', 'սoртинои гoрцакиц'],
    },
    {
        id: 'diversification_ratio',
        ru: 'Коэффициент диверсификации',
        en: 'Diversification Ratio',
        hy: 'Դиверсификацիайի гoрцакиц',
        category: 'Коэффициенты',
        simple:    'Отношение средневзвешенной волатильности компонентов к волатильности портфеля. Значение больше 1 подтверждает реальный диверсификационный эффект.',
        simple_en: 'Ratio of weighted average component volatility to portfolio volatility. A value greater than 1 confirms real diversification benefit.',
        simple_hy: 'Բաղադրիչների կշռված միջին անկայունության և պորտֆելի անկայունության հարաբերակցությունը։ 1-ից մեծ արժեքը հաստատում է իրական դիվերսիֆիկացման էֆեկտը։',
        formula: '\\mathrm{DR} = \\dfrac{\\displaystyle\\sum_{i=1}^{n} w_i\\,\\sigma_i}{\\sigma_p}',
        formulaExplained:    'w<sub>i</sub>, σ<sub>i</sub> — вес и волатильность актива i; σ<sub>p</sub> — волатильность портфеля',
        formulaExplained_en: 'w<sub>i</sub>, σ<sub>i</sub> — weight and volatility of asset i; σ<sub>p</sub> — portfolio volatility',
        formulaExplained_hy: 'w<sub>i</sub>, σ<sub>i</sub> — i ակտիվի կշիռը և անկայունությունը; σ<sub>p</sub> — պորտֆելի անկայունությունը',
        impl:    'DR ≥ 1 всегда. Чем больше значение, тем эффективнее диверсификация снижает портфельный риск относительно суммы рисков компонентов.',
        impl_en: 'DR ≥ 1 always. The higher the value, the more effectively diversification reduces portfolio risk relative to the sum of component risks.',
        impl_hy: 'DR ≥ 1 միշտ։ Որքան բարձր է արժեքը, այնքան ավելի արդյունավետ է դիվերսիֆիկացումը նվազեցնում պորտֆելի ռիսկը՝ բաղադրիչ ռիսկերի գումարի համեմատ։',
        tags: ['диверсификация', 'DR', 'diversification', 'դиверсификации гoрцакиц'],
    },

    // ─── Оптиմалацման методнер / Методы оптимизации / Optimization ───
    {
        id: 'max_sharpe',
        ru: 'Максимальный Sharpe',
        en: 'Maximum Sharpe Ratio',
        hy: 'Առавелагоёйн Sharpe',
        category: 'Методы оптимизации',
        simple:    'Классическая задача Марковица: поиск весов, максимизирующих отношение избыточной доходности к риску. Формирует касательный портфель на эффективной границе.',
        simple_en: 'Classic Markowitz problem: find weights maximizing excess return-to-risk ratio. Forms the tangency portfolio on the efficient frontier.',
        simple_hy: 'Մարկովիցի դասական խնդիրը՝ գտնել կշիռներ, որոնք մեծացնում են ավելորդ եկամտաբերության և ռիսկի հարաբերակցությունը։ Արդյունավետ սահմանի վրա ձևավորում է շոշափող պորտֆել։',
        formula: '\\max_{\\mathbf{w}}\\;\\dfrac{\\boldsymbol{\\mu}^\\top\\mathbf{w} - R_f}{\\sqrt{\\mathbf{w}^\\top\\boldsymbol{\\Sigma}\\,\\mathbf{w}}}',
        formulaExplained:    'μ — вектор ожидаемых доходностей; Σ — ковариационная матрица; w — вектор весов',
        formulaExplained_en: 'μ — expected return vector; Σ — covariance matrix; w — weight vector',
        formulaExplained_hy: 'μ-ն սպասվող եկամտաբերության վեկտորն է, Σ-ն՝ կովարիացիոն մատրիցը, w-ն՝ կշիռների վեկտորը։',
        impl:    'Численная оптимизация методом SLSQP. Ограничения: Σw<sub>i</sub> = 1, w<sub>i</sub> ≥ 0. Поддерживаются пользовательские ограничения на веса.',
        impl_en: 'Numerical optimization via SLSQP. Constraints: Σwi = 1, wi ≥ 0. Custom weight bounds supported.',
        impl_hy: 'Թվային օպտիմալացում SLSQP մեթոդի միջոցով։ Սահմանափակումներ՝ Σw<sub>i</sub> = 1, w<sub>i</sub> ≥ 0։ Աջակցվում են օգտատիրոջ կողմից սահմանված կշիռների սահմանափակումները։',
        tags: ['Max Sharpe', 'марковиц', 'оптимизация', 'mаксималайн sharpe'],
    },
    {
        id: 'min_volatility',
        ru: 'Минимальная волатильность',
        en: 'Minimum Volatility',
        hy: 'Нвазагоёйн волатилутюн',
        category: 'Методы оптимизации',
        simple:    'Поиск портфеля с наименьшей дисперсией вне зависимости от доходности. Оптимален для инвесторов с приоритетом сохранения капитала над приростом.',
        simple_en: 'Find the portfolio with minimum variance regardless of return. Optimal for investors prioritizing capital preservation over growth.',
        simple_hy: 'Ամենացածր շեղումով պորտֆելի որոնում՝ անկախ եկամտաբերությունից։ Իդեալական է կապիտալի պահպանմանը աճից առաջ նախապատվություն տվող ներդրողների համար։',
        formula: '\\min_{\\mathbf{w}}\\;\\mathbf{w}^\\top\\boldsymbol{\\Sigma}\\,\\mathbf{w} \\quad \\text{при}\\;\\mathbf{1}^\\top\\mathbf{w}=1,\\;\\mathbf{w}\\geq\\mathbf{0}',
        formulaExplained:    'Минимизация квадратичной формы дисперсии портфеля при условии нормировки весов',
        formulaExplained_en: 'Minimize quadratic variance form subject to weight normalization',
        formulaExplained_hy: 'Պորտֆելի դիսպերսիայի քառակուսային ձևի նվազագույնի հասցնելը կշիռների նորմալացման պայմաններում',
        impl:    'Имеет аналитическое решение: w* ∝ Σ⁻¹1. Работает быстрее других методов. Известен как <strong>MVP</strong> (Minimum Variance Portfolio).',
        impl_en: 'Analytical solution: w* ∝ Σ⁻¹1. Faster than other methods. Known as MVP (Minimum Variance Portfolio).',
        impl_hy: 'Այն ունի վերլուծական լուծում՝ w* ∝ Σ⁻¹1: Այն աշխատում է ավելի արագ, քան մյուս մեթոդները: Այն հայտնի է որպես <strong>MVP</strong> (Նվազագույն շեղման պորտֆոլիո):',
        tags: ['Min Vol', 'минимальный риск', 'MVP', 'консервативный', 'нвазагойн волатилутюн'],
    },
    {
        id: 'risk_parity',
        ru: 'Паритет рисков',
        en: 'Risk Parity',
        hy: 'Рискери паритет',
        category: 'Методы оптимизации',
        simple:    'Распределение весов так, чтобы каждый актив вносил одинаковый вклад в суммарный риск портфеля. Активы с низкой волатильностью получают бо́льший вес.',
        simple_en: 'Distribute weights so each asset contributes equally to total portfolio risk. Low-volatility assets receive higher weights.',
        simple_hy: 'Բաշխեք կշիռները այնպես, որ յուրաքանչյուր ակտիվ հավասարապես նպաստի պորտֆելի ընդհանուր ռիսկին: Ցածր անկայունություն ունեցող ակտիվները ստանում են ավելի մեծ կշիռ:',
        formula: 'w_i\\cdot(\\boldsymbol{\\Sigma}\\mathbf{w})_i = \\dfrac{\\sigma_p^2}{n} \\quad \\forall\\,i',
        formulaExplained:    'Вклад каждого из n активов в дисперсию σ²<sub>p</sub> одинаков',
        formulaExplained_en: 'Each of n assets contributes equally to variance σ²<sub>p</sub>',
        formulaExplained_hy: 'n ակտիվներից յուրաքանչյուրի ներդրումը σ²<sub>p</sub> դիսպերսիայի մեջ նույնն է։',
        impl:    '<strong>Только профессиональный режим.</strong> Итеративная оптимизация (SLSQP) с целевой функцией равенства вкладов в риск.',
        impl_en: '<strong>Professional mode only.</strong> Iterative optimization (SLSQP) with equal risk contribution objective.',
        impl_hy: '<strong>Միայն մասնագիտական ​​ռեժիմ:</strong> Իտերատիվ օպտիմալացում (SLSQP)՝ ռիսկի հավասար ներդրման օբյեկտիվ ֆունկցիայով:',
        tags: ['Risk Parity', 'ERC', 'паритет', 'рискери паритет'],
    },
    {
        id: 'min_cvar',
        ru: 'Минимальный CVaR',
        en: 'Minimum CVaR',
        hy: 'Нвазагойн CVaR',
        category: 'Методы оптимизации',
        simple:    'Минимизация средних потерь в 5% наихудших сценариев. Лучше защищает от кризисных событий и «чёрных лебедей» по сравнению с Min Volatility.',
        simple_en: 'Minimize average losses in the worst 5% of scenarios. Better protection against crisis events and black swans than Min Volatility.',
        simple_hy: 'Նվազեցնում է միջին կորուստները 5% ամենավատ սցենարներում: Ավելի լավ պաշտպանություն ճգնաժամային իրադարձություններից և «սև կարապի» իրադարձություններից՝ համեմատած նվազագույն անկայունության հետ:',
        formula: '\\min_{\\mathbf{w}}\\;\\mathrm{CVaR}_{95}(\\mathbf{w}) = \\min_{\\mathbf{w}}\\left(-\\mathbb{E}\\!\\left[\\mathbf{r}^\\top\\mathbf{w} \\mid \\mathbf{r}^\\top\\mathbf{w} \\leq Q_{0.05}\\right]\\right)',
        formulaExplained:    'Минимизация условного математического ожидания убытка в левом хвосте',
        formulaExplained_en: 'Minimize conditional expected loss in the left tail',
        formulaExplained_hy: 'Ձախ պոչում կորստի պայմանական մաթեմատիկական սպասումի նվազագույնի հասցնելը',
        impl:    '<strong>Только профессиональный режим.</strong> Рассчитывается по историческим сценариям — без предположений о нормальности распределения доходностей.',
        impl_en: '<strong>Professional mode only.</strong> Calculated from historical scenarios — no normal distribution assumption.',
        impl_hy: '<strong>Միայն մասնագիտական ​​ռեժիմ։</strong> Հաշվարկվել է պատմական սցենարների հիման վրա՝ առանց եկամտաբերության նորմալ բաշխման վերաբերյալ ենթադրությունների։',
        tags: ['Min CVaR', 'хвостовой риск', 'ES', 'нвазагойн cvar'],
    },
    {
        id: 'monte_carlo',
        ru: 'Метод Монте-Карло',
        en: 'Monte Carlo',
        hy: 'Монте Карлои метод',
        category: 'Методы оптимизации',
        simple:    'Генерация 10 000 случайных портфелей с выбором наилучшего по коэффициенту Шарпа. Визуализирует всё пространство допустимых портфелей и эффективную границу.',
        simple_en: 'Generate 10,000 random portfolios and select the best by Sharpe ratio. Visualizes the entire feasible portfolio space and efficient frontier.',
        simple_hy: 'Ստեղծում է 10,000 պատահական պորտֆել և ընտրում է լավագույնը՝ հիմնվելով Շարփի հարաբերակցության վրա։ Պատկերացնում է ամբողջ հնարավոր պորտֆելի տարածքը և արդյունավետ սահմանը։',
        formula: '\\mathbf{w}^{(k)} \\sim \\mathrm{Dir}(\\boldsymbol{\\alpha}),\\quad \\hat{\\mathbf{w}} = \\underset{k}{\\arg\\max}\\;\\mathrm{SR}\\!\\left(\\mathbf{w}^{(k)}\\right)',
        formulaExplained:    'Случайная выборка весов из распределения Дирихле; выбор w с максимальным Sharpe Ratio',
        formulaExplained_en: 'Random weights from Dirichlet distribution; select w with max Sharpe',
        formulaExplained_hy: 'Պատահականորեն վերցրեք կշիռները Դիրիխլեի բաշխումից։ Ընտրեք w-ն՝ առավելագույն Շարպի հարաբերակցությամբ։',
        impl:    'Фиксированный seed = 42 (воспроизводимость). <strong>10 000 итераций.</strong> Даёт наглядную карту возможностей, но не гарантирует глобальный оптимум.',
        impl_en: 'Fixed seed = 42 (reproducibility). <strong>10,000 iterations.</strong> Provides an intuitive map of possibilities but does not guarantee the global optimum.',
        impl_hy: 'Ֆիքսված սերմ = 42 (վերարտադրելիություն): <strong>10,000 իտերացիա:</strong> Ապահովում է հնարավորությունների տեսողական քարտեզ, բայց չի երաշխավորում գլոբալ օպտիմալություն:',
        tags: ['Monte Carlo', 'монте-карло', 'симуляция', 'монте карлои метод'],
    },
    {
        id: 'equal_weight',
        ru: 'Равные веса (1/N)',
        en: 'Equal Weight (1/N)',
        hy: 'Хавасар кширнер (1/N)',
        category: 'Методы оптимизации',
        simple:    'Наивная стратегия равномерного распределения капитала между всеми активами. Удивительно часто конкурирует со сложными моделями на длинных горизонтах.',
        simple_en: 'Naive strategy of equal capital allocation across all assets. Surprisingly often competitive with complex models on long horizons.',
        simple_hy: 'Կապիտալի բոլոր ակտիվների միջև հավասարաչափ բաշխման միամիտ ռազմավարություն։ Այն զարմանալիորեն հաճախ գերազանցում է բարդ մոդելներին երկար հորիզոններում։',
        formula: 'w_i = \\dfrac{1}{n}, \\quad i = 1, \\ldots, n',
        formulaExplained:    'n — число активов; все веса равны и в сумме дают 1',
        formulaExplained_en: 'n — number of assets; all weights equal and sum to 1',
        formulaExplained_hy: 'n-ը ակտիվների քանակն է։ Բոլոր կշիռները հավասար են և գումարվում են մինչև 1։',
        impl:    'Используется как <strong>эталонный бенчмарк</strong>. В режиме «Все модели» всегда присутствует в сравнительной таблице.',
        impl_en: 'Used as a <strong>reference benchmark</strong>. In "All models" mode always present in the comparison table.',
        impl_hy: 'Օգտագործվում է որպես հղման չափանիշ: «Բոլոր մոդելները» ռեժիմում այն ​​միշտ ներառված է համեմատության աղյուսակում:',
        tags: ['Equal Weight', '1/N', 'бенчмарк', 'хавасар кширнер'],
    },

    // ─── Портфели теория / Портфельная теория / Portfolio Theory ─────
    {
        id: 'efficient_frontier',
        ru: 'Эффективная граница',
        en: 'Efficient Frontier',
        hy: 'Ардюнавет сахман',
        category: 'Портфельная теория',
        simple:    'Множество портфелей, обеспечивающих максимальную доходность при заданном уровне риска. Теоретическая основа современной портфельной теории Марковица (1952).',
        simple_en: 'Set of portfolios providing maximum return for a given level of risk. Theoretical foundation of modern Markowitz portfolio theory (1952).',
        simple_hy: 'Պորտֆելների ամբողջություն, որը տվյալ ռիսկի մակարդակի դեպքում ապահովում է առավելագույն եկամտաբերություն: Ժամանակակից պորտֆելի տեսության տեսական հիմքը տալիս է Մարկովիցը (1952):',
        formula: '\\mathcal{EF} = \\bigl\\{\\mathbf{w}^*:\\nexists\\,\\mathbf{w}\\;\\text{s.t.}\\;\\sigma(\\mathbf{w}){<}\\sigma(\\mathbf{w}^*)\\;\\text{и}\\;\\mu(\\mathbf{w}){\\geq}\\mu(\\mathbf{w}^*)\\bigr\\}',
        formulaExplained:    'Парето-оптимальное множество: нельзя снизить риск без потери доходности и наоборот',
        formulaExplained_en: 'Pareto-optimal set: cannot reduce risk without losing return and vice versa',
        formulaExplained_hy: 'Պարետո-օպտիմալ համադրություն. անհնար է նվազեցնել ռիսկը՝ առանց շահութաբերությունը կորցնելու և հակառակը։',
        impl:    'Строится методом Монте-Карло (10 000 точек). Отмечены: <strong>Max Sharpe</strong> (★) и <strong>Min Volatility</strong> (◆). Ваш текущий портфель показан отдельной меткой.',
        impl_en: 'Built using Monte Carlo (10,000 points). Marked: <strong>Max Sharpe</strong> (★) and <strong>Min Volatility</strong> (◆). Your current portfolio shown as a separate marker.',
        impl_hy: 'Կառուցվել է Մոնտե Կառլո մեթոդով (10,000 միավոր): Նշված է՝ <strong>Մաքս Շարպ</strong> (★) և <strong>Նվազագույն անկայունություն</strong> (◆): Ձեր ընթացիկ պորտֆելը ցուցադրվում է որպես առանձին նշան:',
        tags: ['Efficient Frontier', 'эффективная граница', 'Марковиц', 'MPT', 'ардюнавет сахман'],
    },
    {
        id: 'covariance',
        ru: 'Ковариационная матрица',
        en: 'Covariance Matrix',
        hy: 'Ковариацияйи матриц',
        category: 'Портфельная теория',
        simple:    'Матрица совместной изменчивости доходностей активов. Ключевой математический объект портфельной оптимизации: определяет риск любого линейного портфеля.',
        simple_en: 'Matrix of joint variability of asset returns. The key mathematical object of portfolio optimization: determines the risk of any linear portfolio.',
        simple_hy: 'Ակտիվների եկամտաբերության համատեղ փոփոխականության մատրիցը։ Պորտֆելի օպտիմալացման հիմնական մաթեմատիկական օբյեկտ. այն որոշում է ցանկացած գծային պորտֆելի ռիսկը։',
        formula: '\\Sigma_{ij} = \\mathrm{Cov}(r_i,\\,r_j) = \\mathbb{E}\\!\\left[(r_i{-}\\mu_i)(r_j{-}\\mu_j)\\right]',
        formulaExplained:    'Диагональ Σ<sub>ii</sub> = σ²<sub>i</sub> — дисперсия актива; внедиагональ — ковариации пар активов',
        formulaExplained_en: 'Diagonal Σ<sub>ii</sub> = σ²<sub>i</sub> — variance; off-diagonal — covariances',
        formulaExplained_hy: 'Σ<sub>ii</sub> = σ²<sub>i</sub> անկյունագիծը ակտիվների դիսպերսիան է, իսկ անկյունագծային շեղումը՝ ակտիվների զույգերի կովարիացիան։',
        impl:    'Оценивается по месячным доходностям (выборочная ковариация). Доступна в <strong>профессиональном режиме</strong> в виде тепловой карты.',
        impl_en: 'Estimated from monthly returns (sample covariance). Available in <strong>professional mode</strong> as a heat map.',
        impl_hy: 'Գնահատվել է ամսական եկամտաբերության միջոցով (նմուշային կովարիացիա): Հասանելի է <strong>պրոֆեսիոնալ ռեժիմում</strong> որպես ջերմային քարտեզ:',
        tags: ['ковариация', 'Σ', 'матрица', 'ковариациайи матриц'],
    },
    {
        id: 'correlation',
        ru: 'Корреляция',
        en: 'Correlation',
        hy: 'Коррeляция',
        category: 'Портфельная теория',
        simple:    'Нормированная ковариация в диапазоне [−1, +1]. Показывает направление и силу линейной зависимости между доходностями двух активов.',
        simple_en: 'Normalized covariance in range [−1, +1]. Shows the direction and strength of linear dependence between asset returns.',
        simple_hy: 'Նորմալացված կովարիացիա [−1, +1] միջակայքում։ Ցույց է տալիս երկու ակտիվների եկամտաբերության միջև գծային կապի ուղղությունը և ուժգնությունը։',
        formula: '\\rho_{ij} = \\dfrac{\\Sigma_{ij}}{\\sigma_i\\,\\sigma_j}',
        formulaExplained:    'ρ = +1: активы движутся синхронно; ρ = −1: противоположно; ρ = 0: независимы',
        formulaExplained_en: 'ρ = +1: in sync; ρ = −1: opposite; ρ = 0: independent',
        formulaExplained_hy: 'ρ = +1՝ ակտիվները շարժվում են համաժամանակյա; ρ = −1՝ հակառակ; ρ = 0՝ անկախ',
        impl:    'Тепловая карта корреляций доступна в <strong>профессиональном режиме.</strong> Зелёный = низкая корреляция (диверсификация работает), красный = высокая.',
        impl_en: 'Correlation heat map available in <strong>professional mode.</strong> Green = low correlation (diversification works), red = high.',
        impl_hy: 'Համակցման ջերմային քարտեզը հասանելի է <strong>Մասնագիտական ​​​​ռեժիմում</strong>: Կանաչ = ցածր համակցվածություն (դիվերսիֆիկացիան աշխատում է), կարմիր = բարձր:',
        tags: ['корреляция', 'ρ', 'correlation', 'коррелациа'],
    },
    {
        id: 'risk_free_rate',
        ru: 'Безрисковая ставка',
        en: 'Risk-Free Rate',
        hy: 'Анриск токосадрюйк',
        category: 'Портфельная теория',
        simple:    'Теоретическая доходность актива без кредитного риска — как правило, краткосрочных государственных облигаций США (T-Bill). Точка отсчёта для премии за риск.',
        simple_en: 'Theoretical return of a risk-free asset — typically short-term US government bonds (T-Bills). The baseline for the risk premium.',
        simple_hy: 'Ակտիվի տեսական եկամտաբերությունը՝ առանց վարկային ռիսկի, սովորաբար կարճաժամկետ ԱՄՆ պետական ​​պարտատոմսեր (T-Bills): Ռիսկի պարգևավճարի մեկնարկային կետը:',
        formula: 'R_{f,\\text{мес}} = \\dfrac{R_{f,\\text{год}}}{12}',
        formulaExplained:    'Линейный перевод в месячную ставку — стандарт для краткосрочных расчётов Шарпа и Сортино',
        formulaExplained_en: 'Linear conversion to monthly rate — standard for Sharpe and Sortino',
        formulaExplained_hy: 'Շարփի և Սորտինոյի կարճաժամկետ հաշվարկների համար գծային փոխակերպումը ամսական փոխարժեքի ստանդարտ է։',
        impl:    'Задаётся в параметрах модели (по умолчанию <strong>2–4%</strong> годовых). Мини-опрос подставляет значение автоматически по профилю риска инвестора.',
        impl_en: 'Set in model parameters (default <strong>2–4%</strong> annually). The profile survey sets this value automatically based on investor risk profile.',
        impl_hy: 'Նշված է մոդելի պարամետրերում (ըստ լռելյայնի՝ տարեկան 2–4%): Մինի-հարցումը ավտոմատ կերպով լրացնում է արժեքը՝ հիմնվելով ներդրողի ռիսկի պրոֆիլի վրա:',
        tags: ['безрисковая', 'R_f', 'T-Bill', 'risk-free', 'анриск токосадрюйк'],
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
    return `<span style="font-style:italic;font-family:'Georgia',serif;font-size:15px;letter-spacing:.03em;">${escH(latex)}</span>`;
}


// ══════════════════════════════════════════════════════════════════════
// INIT
// ══════════════════════════════════════════════════════════════════════

document.addEventListener('aa:languageChanged', () => {
    if (typeof buildTabs === 'function') buildTabs();
    if (typeof renderGlossary === 'function') renderGlossary();
});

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
                data-cat="${escH(c)}">${escH(getCategoryLabel(c))}</button>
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
// LANGUAGE HELPERS
// ══════════════════════════════════════════════════════════════════════

function getLang() {
    return (typeof AppState !== 'undefined' ? AppState.get('language') : null) || 'hy';
}

function termName(t) {
    const lang = getLang();
    if (lang === 'en') return t.en;
    if (lang === 'hy') return t.hy || t.en;
    return t.ru;
}

function termSimple(t) {
    const lang = getLang();
    if (lang === 'en') return t.simple_en || t.simple;
    if (lang === 'hy') return t.simple_hy || t.simple_en || t.simple;
    return t.simple;
}

function termImpl(t) {
    const lang = getLang();
    if (lang === 'en') return t.impl_en || t.impl;
    if (lang === 'hy') return t.impl_hy || t.impl_en || t.impl;
    return t.impl;
}

function termFormulaExplained(t) {
    const lang = getLang();
    if (lang === 'en') return t.formulaExplained_en || t.formulaExplained;
    if (lang === 'hy') return t.formulaExplained_hy || t.formulaExplained_en || t.formulaExplained;
    return t.formulaExplained;
}

function getCategoryLabel(cat) {
    const lang = getLang();
    const map = {
        ru: { 'Все': 'Все', 'Доходность': 'Доходность', 'Риск': 'Риск', 'Коэффициенты': 'Коэффициенты', 'Методы оптимизации': 'Методы оптимизации', 'Портфельная теория': 'Портфельная теория' },
        en: { 'Все': 'All', 'Доходность': 'Returns', 'Риск': 'Risk', 'Коэффициенты': 'Ratios', 'Методы оптимизации': 'Optimization', 'Портфельная теория': 'Portfolio Theory' },
        hy: { 'Все': 'Բոլորը', 'Доходность': 'Եկամտաբերություն', 'Риск': 'Ռիսկ', 'Коэффициенты': 'Գործակիցներ', 'Методы оптимизации': 'Օպտիմալացման մեթոդներ', 'Портфельная теория': 'Պորտֆելի տեսություն' },
    };
    return (map[lang] || map.ru)[cat] || cat;
}

function getImplLabel() {
    const lang = getLang();
    if (lang === 'en') return '💡 In the system: ';
    if (lang === 'hy') return '💡 Համակարգում: ';
    return '💡 В системе: ';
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
        const name = termName(t).toLowerCase();
        const simple = termSimple(t).toLowerCase();
        return (
            name.includes(q) ||
            t.ru.toLowerCase().includes(q) ||
            t.en.toLowerCase().includes(q) ||
            t.hy.toLowerCase().includes(q) ||
            simple.includes(q) ||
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
            ${escH(termName(t))}
            <span class="glossary-term-en">${escH(t.en)}</span>
        </div>
        <div class="glossary-simple">${escH(termSimple(t))}</div>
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
            ${termFormulaExplained(t)}
        </div>
        <div class="glossary-impl">${getImplLabel()}${termImpl(t)}</div>
    </div>`;
}

function updateCount() {
    const visible = GLOSSARY_TERMS.filter(t => {
        const catOk = _activeCategory === 'Все' || t.category === _activeCategory;
        if (!catOk) return false;
        if (!_searchQuery) return true;
        const q = _searchQuery;
        return (
            termName(t).toLowerCase().includes(q) ||
            t.ru.toLowerCase().includes(q) ||
            t.en.toLowerCase().includes(q) ||
            t.hy.toLowerCase().includes(q) ||
            termSimple(t).toLowerCase().includes(q) ||
            (t.tags || []).some(tag => tag.toLowerCase().includes(q))
        );
    });
    const el = document.getElementById('glossaryCount');
    if (el) el.textContent = (typeof t === 'function' ? t('gloss.termCount') : '{n} terms').replace('{n}', visible.length);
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
// MODAL
// ══════════════════════════════════════════════════════════════════════

window.GlossaryModal = {
    open(termId) {
        const term = GLOSSARY_TERMS.find(t => t.id === termId);
        if (!term) return;

        document.getElementById('glossaryModal')?.remove();

        const lang = getLang();
        const closeLbl     = typeof t === 'function' ? t('ui.close')       : (lang === 'en' ? 'Close'               : lang === 'hy' ? 'Փakел'              : 'Закрыть');
        const openLbl      = typeof t === 'function' ? t('gloss.openLink') : (lang === 'en' ? '📖 Open in glossary →' : lang === 'hy' ? '📖 Բaxatанум бацел →' : '📖 Открыть в словаре →');
        const formulaHtml  = renderLatex(term.formula, true);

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
                " title="${closeLbl}">✕</button>

                <div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin-bottom:4px;">
                    <span style="font-size:19px;font-weight:700;color:var(--text,#fff);">${escH(termName(term))}</span>
                    <span style="font-size:12px;font-weight:600;color:var(--accent,#a1a364);
                                 background:rgba(161,163,100,.12);padding:3px 9px;border-radius:5px;">
                        ${escH(term.en)}
                    </span>
                </div>
                <div style="font-size:11px;color:var(--text-muted);margin-bottom:14px;
                            text-transform:uppercase;letter-spacing:.07em;">${escH(getCategoryLabel(term.category))}</div>

                <p style="font-size:14px;color:var(--text-muted);margin-bottom:16px;line-height:1.65;">
                    ${escH(termSimple(term))}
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
                    ${termFormulaExplained(term)}
                </div>

                <div style="font-size:13px;color:var(--text-muted);
                            border-top:1px solid var(--border);
                            padding-top:14px;line-height:1.65;">
                    ${getImplLabel()}${termImpl(term)}
                </div>

                <div style="margin-top:16px;text-align:right;">
                    <a href="glossary.html#term-${escH(term.id)}"
                       style="font-size:12px;color:var(--accent,#a1a364);text-decoration:none;">
                        ${openLbl}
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
