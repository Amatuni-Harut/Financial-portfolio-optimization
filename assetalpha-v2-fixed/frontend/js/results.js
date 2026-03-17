/**
 * results.js — Рендеринг блоков результатов оптимизации.
 *
 * Извлечено из dashboard.js (v6) для разделения ответственности.
 * Строит HTML-строки для блоков beginner и professional режимов.
 * Инициализация графиков — в charts.js.
 */

// ── v1.5: Кликабельные термины из словаря ─────────────────────────────
/**
 * Оборачивает текст термина в кликабельную ссылку.
 * При клике открывает модальное окно из glossary.js.
 */
function termLink(label, termId) {
    return `<span class="term-link" data-term="${termId}" title="${typeof t==='function'?t('mkt.openGlossary'):'Open in glossary'}" style="
        cursor:pointer;
        border-bottom:1px dashed var(--accent,#a1a364);
        color:inherit;
    ">${label}</span>`;
}

// Инициализируем делегат один раз
document.addEventListener('click', e => {
    const el = e.target.closest('[data-term]');
    if (el && window.GlossaryModal) {
        window.GlossaryModal.open(el.dataset.term);
    }
});




// ================================================================
// ПЕРИОД РАСЧЁТОВ
// ================================================================

/**
 * Возвращает текущий выбранный период: 'day' | 'month' | 'year'
 * Дефолт — 'month'
 */
function getCalcPeriod() {
    return document.getElementById('calcPeriod')?.value || 'month';
}

/**
 * Коэффициенты пересчёта из месячных значений:
 *   day:   делим на ~21 торговый день
 *   month: × 1 (базовый период бэкенда)
 *   year:  × 12 (для прибыли/риска в $), аннуализация compound для %
 */
function getPeriodMultiplier() {
    const p = getCalcPeriod();
    if (p === 'day')  return { money: 1 / 21, pct: 1 / 21, payback: 21,  label: t('period.day') };
    if (p === 'year') return { money: 12,      pct: null,   payback: 1/12, label: t('period.year')  };
    return             { money: 1,        pct: 1,    payback: 1,    label: t('period.month')  };
}

/**
 * Аннуализирует месячную доходность в % (compound)
 * (1 + r/100)^12 - 1
 */
function annualizeReturnPct(monthlyPct) {
    if (monthlyPct == null || isNaN(monthlyPct)) return null;
    return ((1 + monthlyPct / 100) ** 12 - 1) * 100;
}

/**
 * Аннуализирует месячную волатильность (в %) через sqrt(12)
 */
function annualizeRiskPct(monthlyRiskPct) {
    if (monthlyRiskPct == null || isNaN(monthlyRiskPct)) return null;
    return monthlyRiskPct * Math.sqrt(12);
}

/**
 * Дневная доходность из месячной через геометрическое деление
 * (1 + r_monthly)^(1/21) - 1
 */
function dailyReturnPct(monthlyPct) {
    if (monthlyPct == null || isNaN(monthlyPct)) return null;
    return ((1 + monthlyPct / 100) ** (1 / 21) - 1) * 100;
}

/**
 * Адаптирует метрики портфеля под выбранный период.
 * Возвращает объект с пересчитанными значениями.
 */
function adaptMetrics(m) {
    if (!m) return null;
    const period = getCalcPeriod();
    const mul    = getPeriodMultiplier();

    let profit    = m.monthly_profit != null ? m.monthly_profit * mul.money : null;
    let risk      = m.monthly_risk   != null ? m.monthly_risk   * mul.money : null;
    let returnPct = m.return_pct;
    let payback   = m.payback_months != null ? m.payback_months * mul.payback : null;

    if (period === 'year') {
        returnPct = annualizeReturnPct(m.return_pct);
        // Волатильность — sqrt(12) от месячного % (если есть)
        if (m.monthly_risk != null && m.budget > 0) {
            const monthlyRiskPct = (m.monthly_risk / m.budget) * 100;
            risk = annualizeRiskPct(monthlyRiskPct) / 100 * m.budget;
        }
    } else if (period === 'day') {
        returnPct = dailyReturnPct(m.return_pct);
    }

    return {
        budget:         m.budget,
        monthly_profit: profit,
        monthly_risk:   risk,
        return_pct:     returnPct,
        sharpe:         m.sharpe,
        payback_months: payback,
    };
}

/**
 * Подпись "Прибыль/мес" → "Прибыль/день" или "Прибыль/год" и т.д.
 */
function periodLabel(base) {
    const map = { day: t('period.day'), month: t('period.month'), year: t('period.year') };
    return map[getCalcPeriod()] || t('period.month');
}



/** Безопасное форматирование числа, возвращает '—' если нет данных */
function fmt(value, decimals = 2, suffix = '') {
    if (value == null || isNaN(value)) return '—';
    return Number(value).toFixed(decimals) + suffix;
}

/** Возвращает символ текущей валюты из localStorage */
function currSym() {
    const map = { usd: '$', eur: '€', amd: '֏', rub: '₽' };
    const cur = (localStorage.getItem('currency') || 'usd').toLowerCase();
    return map[cur] || '$';
}

function fmtMoney(value, decimals = 2) {
    if (value == null || isNaN(value)) return '—';
    const cur = (localStorage.getItem('currency') || 'usd').toLowerCase();
    const v = Number(value);
    return currSym() + (cur === 'rub'
        ? v.toLocaleString('ru-RU', { maximumFractionDigits: 0 })
        : v.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }));
}

/** Блок объяснения перед секцией результатов */
function explanationBlock(text) {
    return `<div style="
        margin:-8px 0 16px;
        padding:12px 16px;
        background:rgba(161,163,100,0.07);
        border-left:3px solid var(--accent,#a1a364);
        border-radius:0 8px 8px 0;
        font-size:13px;
        line-height:1.6;
        color:var(--text-muted);
    ">${text}</div>`;
}

/** Карточка-секция */
function section(title, badge, content, explanation = '') {
    return `
        <div class="card animate-in" style="margin-bottom:24px;">
            <div class="card-header">
                <h2 class="card-title">${title}</h2>
                ${badge ? `<span class="badge">${badge}</span>` : ''}
            </div>
            ${explanation ? explanationBlock(explanation) : ''}
            ${content}
        </div>`;
}

/** Canvas-обёртка */
function canvasBlock(id, height = 300) {
    return `<div class="chart-container" style="height:${height}px;position:relative;">
                <canvas id="${id}"></canvas>
            </div>`;
}

/** Таблица метрик + состав портфеля */
function portfolioMetricsTable(p) {
    if (!p?.metrics) return `<p class="text-muted">${t('res.noData')}</p>`;
    const raw = p.metrics;
    const m   = adaptMetrics(raw);          // пересчёт под выбранный период
    const lbl = periodLabel();

    const rows = [
        [t('res.budget'),                  m.budget         != null ? fmtMoney(m.budget) : '—'],
        [t('res.profit') + '/' + lbl,          m.monthly_profit != null ? fmtMoney(m.monthly_profit) : '—'],
        [t('res.risk') + '/' + lbl,             m.monthly_risk   != null ? fmtMoney(m.monthly_risk)   : '—'],
        [termLink(t('res.return'),'return') + '/' + lbl, fmt(m.return_pct, 4, '%')],
        [termLink('Sharpe', 'sharpe'),              fmt(m.sharpe, 4)],
        [t('res.payback'),             m.payback_months != null ? `${fmt(m.payback_months, 1)} ${lbl}` : '—'],
    ];

    const tickers   = p.tickers  || [];
    const maxWeight = Math.max(...(p.weights || [0]).map(w => w * 100), 1);

    const compositionRows = tickers.map((t, i) => {
        const shares = p.shares?.[i]  ?? '—';
        const wPct   = p.weights?.[i] != null ? p.weights[i] * 100 : null;
        const barW   = wPct != null ? Math.round((wPct / maxWeight) * 120) : 0;
        return `<tr>
            <td><span class="comp-ticker">${t}</span></td>
            <td class="comp-shares">${shares}</td>
            <td class="comp-weight-cell">
                <div class="weight-bar-wrap">
                    <div class="weight-bar" style="width:${barW}px;"></div>
                    <span class="weight-pct">${wPct != null ? wPct.toFixed(1)+'%' : '—'}</span>
                </div>
            </td>
        </tr>`;
    }).join('');

    return `
        <div class="metrics-dashboard">
            ${rows.map(([label, val]) => `
                <div class="metric-card">
                    <div class="metric-label">${label}</div>
                    <div class="metric-value">${val}</div>
                </div>`).join('')}
        </div>
        ${compositionRows ? `
        <table class="composition-table">
            <thead>
                <tr>
                    <th>${t('res.ticker')}</th>
                    <th class="text-right">${t('res.shares')}</th>
                    <th class="text-right">${t('res.weight')}</th>
                </tr>
            </thead>
            <tbody>${compositionRows}</tbody>
        </table>` : ''}`;
}

/** Матрица корреляций/ковариаций с тепловой картой */
function matrixTable(matrixData, decimals = 4) {
    if (!matrixData?.tickers) return `<p>${t('res.noData')}</p>`;
    const { tickers, matrix } = matrixData;

    const allVals = [];
    matrix.forEach((row, i) => row.forEach((v, j) => { if (i !== j) allVals.push(v); }));
    const minV = Math.min(...allVals);
    const maxV = Math.max(...allVals);

    const heatColor = (v, isDiag) => {
        if (isDiag) return '';
        const t = maxV === minV ? 0.5 : (v - minV) / (maxV - minV);
        const r = Math.round(161 * t);
        const g = Math.round(100 + 58 * t);
        const b = Math.round(100 * (1 - t));
        return `background:rgba(${r},${g},${b},0.18);`;
    };

    const headerRow = `<tr>
        <th style="text-align:left;min-width:60px;"></th>
        ${tickers.map(t => `<th>${t}</th>`).join('')}
    </tr>`;

    const rows = tickers.map((t, i) => `
        <tr>
            <td class="row-label">${t}</td>
            ${matrix[i].map((v, j) => {
                const isDiag = i === j;
                return `<td class="cell-val ${isDiag ? 'cell-diag' : ''}"
                            style="${heatColor(v, isDiag)}">${v.toFixed(decimals)}</td>`;
            }).join('')}
        </tr>`).join('');

    return `<div class="matrix-wrap">
        <table class="matrix-table">
            <thead>${headerRow}</thead>
            <tbody>${rows}</tbody>
        </table>
    </div>`;
}

/** Итоговая сравнительная таблица всех портфелей */
function allPortfoliosTable(data) {
    const portfolios = data.all_portfolios || [];
    const input      = data.input_portfolio;
    if (!portfolios.length) return '';

    const lbl = periodLabel();

    const allP = input
        ? [{ name: t('res.inputLabel'), metrics: input.metrics, isInput: true }, ...portfolios]
        : portfolios;

    const getM = p => adaptMetrics(p.metrics || {});
    const maxSharpe  = Math.max(...allP.map(p => p.metrics?.sharpe  ?? 0));
    const maxReturn  = Math.max(...allP.map(p => adaptMetrics(p.metrics || {}).return_pct ?? 0));
    const minRisk    = Math.min(...allP.map(p => adaptMetrics(p.metrics || {}).monthly_risk ?? Infinity));

    const rows = allP.map(p => {
        const m      = getM(p);
        const isBest = p.name === data.best_portfolio;
        const isInp  = p.isInput;

        const icon = isInp ? '📋' : isBest ? '⭐' : '✅';
        const nameBadge = isBest
            ? `<span class="cmp-badge cmp-best">${t('res.best')}</span>`
            : isInp ? `<span class="cmp-badge cmp-input">${t('res.inputBadge')}</span>` : '';

        const sharpeClass = (!isInp && p.metrics?.sharpe    === maxSharpe) ? 'cmp-highlight-green' : '';
        const retClass    = (!isInp && m.return_pct          === maxReturn)  ? 'cmp-highlight-green' : '';
        const riskClass   = (!isInp && m.monthly_risk        === minRisk)    ? 'cmp-highlight-blue'  : '';
        const sharpeBar   = maxSharpe > 0 ? Math.round(((p.metrics?.sharpe ?? 0) / maxSharpe) * 60) : 0;

        return `
        <tr class="cmp-row ${isBest ? 'cmp-row-best' : ''} ${isInp ? 'cmp-row-input' : ''}">
            <td class="cmp-name-cell">
                <div class="cmp-name-wrap">
                    <span class="cmp-icon">${icon}</span>
                    <div>
                        <div class="cmp-name">${p.name}</div>
                        ${nameBadge}
                    </div>
                </div>
            </td>
            <td class="cmp-val">
                <span class="cmp-dollar">${m.budget != null ? fmtMoney(m.budget, 0) : '—'}</span>
            </td>
            <td class="cmp-val cmp-positive">
                ${m.monthly_profit != null ? fmtMoney(m.monthly_profit) : '—'}
            </td>
            <td class="cmp-val ${riskClass}">
                ${m.monthly_risk != null ? fmtMoney(m.monthly_risk) : '—'}
            </td>
            <td class="cmp-val ${sharpeClass}">
                <div class="cmp-sharpe-wrap">
                    <span>${fmt(p.metrics?.sharpe, 4)}</span>
                    <div class="cmp-bar" style="width:${sharpeBar}px"></div>
                </div>
            </td>
            <td class="cmp-val ${retClass}">${fmt(m.return_pct, 4, '%')}</td>
            <td class="cmp-val">${m.payback_months != null ? fmt(m.payback_months, 1)+` ${lbl}` : '—'}</td>
        </tr>`;
    }).join('');

    return `
        <div class="cmp-table-wrap">
            <table class="cmp-table">
                <thead>
                    <tr>
                        <th class="cmp-th-name">${t('res.portfolio')}</th>
                        <th class="cmp-th">${t('res.budget')}</th>
                        <th class="cmp-th">${t('res.profit')+'/'+lbl}</th>
                        <th class="cmp-th">${t('res.risk')+'/'+lbl}</th>
                        <th class="cmp-th">${termLink('Sharpe','sharpe')}</th>
                        <th class="cmp-th">${t('res.return')+'/'+lbl}</th>
                        <th class="cmp-th">${t('res.payback')}</th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
}


// ================================================================
// БЛОКИ — ОБЩИЕ ДЛЯ ОБОИХ УРОВНЕЙ
// ================================================================

function blockInputPieChart(data) {
    if (!data.input_portfolio) return '';
    return section('📊 ' + t('res.inputPieTitle'), null, canvasBlock('inputPieChart', 280));
}

function blockInputTable(data) {
    if (!data.input_portfolio) return '';
    return section('📋 ' + t('res.inputMetricsTitle'), null, portfolioMetricsTable(data.input_portfolio));
}

function blockStockCharts(data) {
    if (!data.stock_stats?.length) return '';
    const lbl = periodLabel();
    return section('📈 ' + t('res.stockAnalysis'), null, `
        <div class="chart-grid-3" style="margin-bottom:20px;">
            <div class="chart-wrapper">
                <div class="chart-title">${t('res.return')+'/${lbl} (%)'}</div>
                ${canvasBlock('stockReturnChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">${t('res.risk')+'/${lbl} (%)'}</div>
                ${canvasBlock('stockRiskChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">${t('modal.sharpe')}</div>
                ${canvasBlock('stockSharpeChart', 220)}
            </div>
        </div>
        <div class="chart-grid-3">
            <div class="chart-wrapper">
                <div class="chart-title">${t('res.stockPrice')}</div>
                ${canvasBlock('stockPriceChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">${t('res.profit')+'/${lbl} ($)'}</div>
                ${canvasBlock('stockProfitChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">${t('res.risk')+'/${lbl} ($)'}</div>
                ${canvasBlock('stockAbsRiskChart', 220)}
            </div>
        </div>`);
}


// ================================================================
// BEGINNER — рендеринг результатов
// ================================================================

function renderBeginnerResults(data, container) {
    const best = getBestPortfolio(data);
    const tickers = data.all_portfolios?.[0]?.tickers || [];
    const nTickers = tickers.length;
    const budgetStr = data.input_portfolio ? fmtMoney(data.input_portfolio.metrics?.budget) : '';

    let html = '';

    // 1. Оценка входного портфеля
    if (data.input_portfolio) {
        const inputExpl = nTickers
            ? t('res.inputPortfolioDesc').replace('{n}', `<strong>${nTickers}</strong>`).replace('{budget}', budgetStr ? ` ${t('res.for')} <strong>${budgetStr}</strong>` : '')
            : t('res.inputMetricsOnly');
        html += blockInputPieChart(data);
        html += `<div class="card animate-in" style="margin-bottom:24px;">
            <div class="card-header"><h2 class="card-title">📋 ${t('res.yourPortfolio')}</h2></div>
            ${explanationBlock(inputExpl)}
            ${portfolioMetricsTable(data.input_portfolio)}
        </div>`;
    }

    // 2. Анализ отдельных акций
    if (data.stock_stats?.length) {
        html += `<div class="card animate-in" style="margin-bottom:24px;">
            <div class="card-header"><h2 class="card-title">📈 ${t('res.stockAnalysis')}</h2></div>
            ${explanationBlock(t('res.stockAnalysisDesc'))}
            ${blockStockCharts(data).replace(/^.*?<div class="card[^>]*>.*?<\/div>\s*/s, '')}
        </div>`;
    } else {
        html += blockStockCharts(data);
    }

    // 3. Лучший портфель — метрики
    if (best) {
        const bestName = best.name || data.best_portfolio || t('res.bestFallback');
        html += section('✅ ' + t('res.optimPortfolio'), t('res.best'),
            portfolioMetricsTable(best),
            t('res.bestAlgoDesc').replace('{name}', `<strong>${bestName}</strong>`) + ' ' +
            `${t('res.keyMetrics')}`);
    }

    // 4. Состав оптимизированного портфеля — диаграмма
    if (best) {
        html += section(`🥧 ${t('res.optPieTitle')}`, null,
            canvasBlock('optPieChart', 280),
            t('res.pieChartDesc'));
    }

    // 5. Сравнение портфелей
    if (best) {
        html += section(`🔀 ${t('res.compareTitle')}`, null, `
        <div class="chart-grid-3" style="margin-bottom:20px;">
            <div class="chart-wrapper">
                <div class="chart-title">💰 ${t('res.budget')} ($)</div>
                ${canvasBlock('cmpBudgetChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">📈 ${t('res.return')}/${periodLabel()} (%)</div>
                ${canvasBlock('cmpReturnChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">💵 ${t('res.profit')}/${periodLabel()} ($)</div>
                ${canvasBlock('cmpProfitChart', 220)}
            </div>
        </div>
        <div class="chart-grid-3">
            <div class="chart-wrapper">
                <div class="chart-title">⚡ ${t('res.risk')}/${periodLabel()} (%)</div>
                ${canvasBlock('cmpRiskChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">🎯 ${t('modal.sharpe')}</div>
                ${canvasBlock('cmpSharpeChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">⏱ ${t('res.payback')} (${periodLabel()})</div>
                ${canvasBlock('cmpPaybackChart', 220)}
            </div>
        </div>`,
        t('res.compareDesc'));
    }

    // Итоговые рекомендации
    if (best) {
        const bestSharpe  = best.metrics?.sharpe ?? 0;
        const inputSharpe = data.input_portfolio?.metrics?.sharpe ?? 0;
        const inputVol    = data.input_portfolio?.metrics?.monthly_risk ?? 0;
        const bestVol     = best.metrics?.monthly_risk ?? 0;
        const volReducePct = inputVol > 0 ? Math.round((1 - bestVol / inputVol) * 100) : null;
        const volStr = volReducePct !== null && volReducePct > 0
            ? `${t('res.reducesVol').replace('{pct}', volReducePct)}` : t('res.optimizes');
        const sharpeStr = bestSharpe > inputSharpe && inputSharpe > 0
            ? t('dash.sharpeGrew').replace('{from}', `<strong>${inputSharpe.toFixed(2)}</strong>`).replace('{to}', `<strong>${bestSharpe.toFixed(2)}</strong>`)
            : '';

        html += `<div class="card animate-in" style="margin-bottom:24px;background:rgba(161,163,100,0.07);border:1px solid var(--accent,#a1a364);">
            <div class="card-header">
                <h2 class="card-title">💡 ${t('res.summaryTitle')}</h2>
                <span class="badge">${t('res.conclusionBadge')}</span>
            </div>
            <div style="font-size:14px;line-height:1.7;color:var(--text-muted);padding:4px 0;">
                Оптимизированный портфель <strong>${best.name}</strong> ${volStr}.
                ${sharpeStr ? `<br>${sharpeStr}` : ''}
                <br><br>
                <strong>${t('res.nextStep')}
            </div>
        </div>`;
    }

    container.innerHTML = html;

    // Инициализация графиков (в charts.js)
    initInputPieChart(data);
    initStockCharts(data);
    if (best) initOptPieChart(best, 'optPieChart');
    if (data.input_portfolio && best) initCompareChart(data, [best]);
}


// ================================================================
// PROFESSIONAL — рендеринг результатов
// ================================================================

function renderProResults(data, container) {
    const portfolios = data.all_portfolios || [];
    const best       = getBestPortfolio(data);

    let html = '';
    html += blockInputPieChart(data);
    html += blockInputTable(data);
    html += blockStockCharts(data);

    if (data.correlation) html += section('🔗 ' + t('res.corrMatrix'), null,
        matrixTable(data.correlation, 4),
        t('res.corrMatrixDesc'));

    if (data.covariance) html += section('📐 ' + t('res.covMatrix'), null,
        matrixTable(data.covariance, 6),
        t('res.covMatrixDesc'));

    portfolios.forEach(p => {
        const isBest = p.name === data.best_portfolio;
        html += section(
            `✅ ${t('res.portfolio')}: ${p.name}`,
            isBest ? t('res.best') : null,
            portfolioMetricsTable(p),
            isBest
                ? t('res.bestAlgoDesc').replace('{name}', `<strong>${p.name}</strong>`)
                : t('dash.altPortfolio').replace('{name}', `<strong>${p.name}</strong>`)
        );
    });

    if (portfolios.length) {
        const pieSections = portfolios.map((p, i) => `
            <div class="chart-wrapper">
                <div class="chart-title">${p.name}</div>
                ${canvasBlock('optPie_' + i, 240)}
            </div>`).join('');
        html += section(`🥧 ${t('res.allPieTitle')}`, null,
            `<div class="chart-grid">${pieSections}</div>`,
            t('res.allPieDesc'));
    }

    if (data.input_portfolio && portfolios.length) {
        html += section(`🔀 ${t('res.allCompareTitle')}`, null, `
        <div class="chart-grid-3" style="margin-bottom:20px;">
            <div class="chart-wrapper">
                <div class="chart-title">💰 ${t('res.budget')} ($)</div>
                ${canvasBlock('cmpBudgetChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">📈 ${t('res.return')}/${periodLabel()} (%)</div>
                ${canvasBlock('cmpReturnChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">💵 ${t('res.profit')}/${periodLabel()} ($)</div>
                ${canvasBlock('cmpProfitChart', 220)}
            </div>
        </div>
        <div class="chart-grid-3">
            <div class="chart-wrapper">
                <div class="chart-title">⚡ ${t('res.risk')}/${periodLabel()} (%)</div>
                ${canvasBlock('cmpRiskChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">🎯 ${t('modal.sharpe')}</div>
                ${canvasBlock('cmpSharpeChart', 220)}
            </div>
            <div class="chart-wrapper">
                <div class="chart-title">⏱ ${t('res.payback')} (${periodLabel()})</div>
                ${canvasBlock('cmpPaybackChart', 220)}
            </div>
        </div>`,
        t('res.allCompareDesc'));
    }


    if (portfolios.length) {
        html += section(`📊 ${t('res.finalTableTitle')}`, null,
            allPortfoliosTable(data),
            t('res.finalTableDesc'));
    }

    // Итоговые рекомендации
    if (best) {
        const bestSharpe   = best.metrics?.sharpe ?? 0;
        const inputSharpe  = data.input_portfolio?.metrics?.sharpe ?? 0;
        const sharpeDelta  = (bestSharpe - inputSharpe).toFixed(2);
        const inputVol     = data.input_portfolio?.metrics?.monthly_risk ?? 0;
        const bestVol      = best.metrics?.monthly_risk ?? 0;
        const volReducePct = inputVol > 0 ? Math.round((1 - bestVol / inputVol) * 100) : null;
        const volStr       = volReducePct !== null && volReducePct > 0
            ? `${t('res.reducesVol').replace('{pct}', volReducePct)}` : t('res.optimizesRiskReturn');
        const sharpeStr    = sharpeDelta > 0
            ? t('dash.sharpeGrew').replace('{from}', `<strong>${inputSharpe.toFixed(2)}</strong>`).replace('{to}', `<strong>${bestSharpe.toFixed(2)}</strong>`) + ` (+${sharpeDelta}).`
            : '';

        html += `<div class="card animate-in" style="margin-bottom:24px;background:rgba(161,163,100,0.07);border:1px solid var(--accent,#a1a364);">
            <div class="card-header">
                <h2 class="card-title">💡 ${t('res.summaryTitle')}</h2>
                <span class="badge">${t('res.aiAnalysis')}</span>
            </div>
            <div style="font-size:14px;line-height:1.7;color:var(--text-muted);padding:4px 0;">
                Оптимизированный портфель <strong>${best.name}</strong> ${volStr} при сохранении сопоставимой доходности.
                ${sharpeStr ? `<br>${sharpeStr} Это означает что каждая единица принятого риска теперь приносит больше дохода.` : ''}
                <br><br>
                <strong>${t('res.proRecommendations')}
            </div>
        </div>`;
    }

    container.innerHTML = html;

    // Инициализация графиков
    initInputPieChart(data);
    initStockCharts(data);
    portfolios.forEach((p, i) => initOptPieChart(p, 'optPie_' + i));
    if (data.input_portfolio && portfolios.length) initCompareChart(data, portfolios);
}


// ================================================================
// ВСПОМОГАТЕЛЬНЫЕ
// ================================================================

function getBestPortfolio(data) {
    const portfolios = data.all_portfolios || [];
    if (!portfolios.length) return null;
    return portfolios.find(p => p.name === data.best_portfolio) || portfolios[0];
}
