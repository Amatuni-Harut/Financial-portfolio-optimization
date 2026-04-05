/**
 * results.js — Рендеринг блоков результатов оптимизации. AssetAlpha v2.2
 *
 * Каждый блок данных сразу сопровождается inline-оценкой (assessBlock).
 * Оценки детерминированы, не требуют API-запроса.
 * Пороги масштабируются под выбранный период (день / месяц / год).
 *
 * НОВИЧОК:
 *   1. Диаграмма исходного портфеля
 *   2. Метрики исходного портфеля  → ОЦЕНКА A
 *   3. Анализ акций                → ОЦЕНКА B
 *   4. Метрики лучшего портфеля    → ОЦЕНКА A (переиспользование)
 *   5. Диаграмма состава
 *   6. Графики сравнения
 *
 * ПРОФЕССИОНАЛ:
 *   1. Диаграмма исходного портфеля
 *   2. Метрики исходного портфеля  → ОЦЕНКА A
 *   3. Анализ акций                → ОЦЕНКА B
 *   4. Матрица корреляций          → ОЦЕНКА D
 *   5. Матрица ковариаций          → ОЦЕНКА E
 *   6. Каждый портфель-результат   → ОЦЕНКА A (для каждого)
 *   7. Диаграммы состава
 *   8. Графики сравнения
 *   9. Итоговая таблица            → ОЦЕНКА F
 */


// ================================================================
// КЛИКАБЕЛЬНЫЕ ТЕРМИНЫ
// ================================================================

function termLink(label, termId) {
    // ИЗМЕНЕНО v3.2.2: добавлена иконка ℹ и более информативный title
    const hint = typeof t === 'function'
        ? (t('metricModal.clickHint') || t('mkt.openGlossary') || 'Open in glossary')
        : 'Click to learn more';
    return `<span class="term-link" data-term="${termId}" title="${hint}" style="cursor:pointer;color:inherit;"><span style="border-bottom:1px dashed var(--accent,#a1a364);">${label}</span><sup style="font-size:9px;color:var(--accent,#a1a364);margin-left:2px;opacity:0.8;">ℹ</sup></span>`;
}

document.addEventListener('click', e => {
    const el = e.target.closest('[data-term]');
    if (el && window.GlossaryModal) window.GlossaryModal.open(el.dataset.term);
});


// ================================================================
// ПЕРИОД РАСЧЁТОВ
// ================================================================

function getCalcPeriod() {
    return document.getElementById('calcPeriod')?.value || 'month';
}

function getPeriodMultiplier() {
    const p = getCalcPeriod();
    if (p === 'day')  return { money: 1/21, pct: 1/21, payback: 21,   label: t('period.day')   };
    if (p === 'year') return { money: 12,   pct: null,  payback: 1/12, label: t('period.year')  };
    return                   { money: 1,    pct: 1,     payback: 1,    label: t('period.month') };
}

function annualizeReturnPct(monthlyPct) {
    if (monthlyPct == null || isNaN(monthlyPct)) return null;
    return ((1 + monthlyPct / 100) ** 12 - 1) * 100;
}
function annualizeRiskPct(monthlyRiskPct) {
    if (monthlyRiskPct == null || isNaN(monthlyRiskPct)) return null;
    return monthlyRiskPct * Math.sqrt(12);
}
function dailyReturnPct(monthlyPct) {
    if (monthlyPct == null || isNaN(monthlyPct)) return null;
    return ((1 + monthlyPct / 100) ** (1/21) - 1) * 100;
}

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
        if (m.monthly_risk != null && m.budget > 0) {
            const monthlyRiskPct = (m.monthly_risk / m.budget) * 100;
            risk = annualizeRiskPct(monthlyRiskPct) / 100 * m.budget;
        }
    } else if (period === 'day') {
        returnPct = dailyReturnPct(m.return_pct);
    }
    return { budget: m.budget, monthly_profit: profit, monthly_risk: risk, return_pct: returnPct, sharpe: m.sharpe, payback_months: payback };
}

function periodLabel() {
    const map = { day: t('period.day'), month: t('period.month'), year: t('period.year') };
    return map[getCalcPeriod()] || t('period.month');
}


// ================================================================
// ПОРОГИ ОЦЕНОК — масштабируются под период
// ================================================================

const INSIGHT_THRESHOLDS = {
    day:   { return: [0.024, 0.1],  riskPct: [0.05,  0.19] },
    month: { return: [0.5,   2.0],  riskPct: [1.0,   4.0]  },
    year:  { return: [6.0,  24.0],  riskPct: [12.0, 45.0]  },
};
const SHARPE_THR = [0.5, 1.5];
const CORR_THR   = [0.3, 0.7];

function _getThr() { return INSIGHT_THRESHOLDS[getCalcPeriod()] || INSIGHT_THRESHOLDS.month; }

function _classify(value, thr) {
    if (value == null || isNaN(value)) return null;
    if (value < thr[0]) return 'low';
    if (value < thr[1]) return 'mid';
    return 'high';
}


// ================================================================
// ВИЗУАЛЬНЫЕ ПРИМИТИВЫ ОЦЕНКИ
// ================================================================

function _pill(text, type) {
    const S = {
        low:    'background:rgba(56,189,128,0.15);color:#36b37e;border:1px solid rgba(56,189,128,0.3);',
        mid:    'background:rgba(255,171,0,0.15);color:#e6a817;border:1px solid rgba(255,171,0,0.3);',
        high:   'background:rgba(224,92,92,0.15);color:#e05c5c;border:1px solid rgba(224,92,92,0.3);',
        good:   'background:rgba(56,189,128,0.15);color:#36b37e;border:1px solid rgba(56,189,128,0.3);',
        warn:   'background:rgba(255,171,0,0.15);color:#e6a817;border:1px solid rgba(255,171,0,0.3);',
        bad:    'background:rgba(224,92,92,0.15);color:#e05c5c;border:1px solid rgba(224,92,92,0.3);',
        info:   'background:rgba(161,163,100,0.15);color:var(--accent,#a1a364);border:1px solid rgba(161,163,100,0.3);',
        neutral:'background:rgba(255,255,255,0.06);color:var(--text-muted);border:1px solid var(--border);',
    };
    return `<span style="display:inline-block;font-size:11px;font-weight:700;padding:2px 9px;border-radius:5px;letter-spacing:.03em;${S[type]||S.neutral}">${text}</span>`;
}

function _irow(icon, label, valueStr, badge) {
    return `<div style="display:flex;align-items:center;gap:8px;padding:6px 0;border-bottom:1px solid var(--border,rgba(255,255,255,0.06));">
        <span style="font-size:14px;width:20px;text-align:center;flex-shrink:0;">${icon}</span>
        <span style="font-size:13px;color:var(--text-muted);flex:1;">${label}</span>
        <span style="font-size:13px;font-weight:600;color:var(--text);margin-right:6px;">${valueStr}</span>
        ${badge}
    </div>`;
}

function insightBlock(rows, summary) {
    return `<div style="margin:-4px 0 24px;padding:14px 18px 12px;background:rgba(161,163,100,0.05);border:1px solid rgba(161,163,100,0.18);border-top:none;border-radius:0 0 12px 12px;">
        <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--accent,#a1a364);margin-bottom:10px;">💡 ${t('assess.header')}</div>
        ${rows.join('')}
        ${summary ? `<div style="margin-top:10px;font-size:12px;line-height:1.6;color:var(--text-muted);">${summary}</div>` : ''}
    </div>`;
}


// ================================================================
// ОЦЕНКА A — метрики портфеля
// ================================================================

function assessPortfolio(rawMetrics, label, isBest) {
    if (!rawMetrics) return '';
    const m   = adaptMetrics(rawMetrics);
    const thr = _getThr();
    const lbl = periodLabel();

    const retPct  = m.return_pct;
    const retCls  = _classify(retPct, thr.return);
    const retPillMap = { low:[t('assess.ret.low'),'low'], mid:[t('assess.ret.mid'),'mid'], high:[t('assess.ret.high'),'high'] };
    const retTxtMap  = { low:t('assess.ret.txt.low'), mid:t('assess.ret.txt.mid'), high:t('assess.ret.txt.high') };

    let riskPct = null;
    if (m.monthly_risk != null && rawMetrics.budget > 0)
        riskPct = (m.monthly_risk / rawMetrics.budget) * 100;
    const riskCls = _classify(riskPct, thr.riskPct);
    const riskPillMap = { low:[t('assess.risk.low'),'low'], mid:[t('assess.risk.mid'),'mid'], high:[t('assess.risk.high'),'high'] };
    const riskTxtMap  = { low:t('assess.risk.txt.low'), mid:t('assess.risk.txt.mid'), high:t('assess.risk.txt.high') };

    const sharpe    = rawMetrics.sharpe;
    const sharpeCls = _classify(sharpe, SHARPE_THR);
    const sharpePillMap = { low:[t('assess.sharpe.low'),'bad'], mid:[t('assess.sharpe.mid'),'mid'], high:[t('assess.sharpe.high'),'good'] };
    const sharpeTxtMap  = {
        low:  t('assess.sharpe.txt.low'),
        mid:  t('assess.sharpe.txt.mid'),
        high: t('assess.sharpe.txt.high'),
    };

    const rows = [];
    if (retPct != null && retCls) {
        const [pt, ptype] = retPillMap[retCls] || ['—','neutral'];
        rows.push(_irow('📈', termLink(t('assess.return'), 'return') + ' / ' + lbl, fmt(retPct, 2, '%'), _pill(pt, ptype)));
    }
    if (riskPct != null && riskCls) {
        const [pt, ptype] = riskPillMap[riskCls] || ['—','neutral'];
        rows.push(_irow('⚡', termLink(t('assess.risk'), 'volatility') + ' / ' + lbl, fmt(riskPct, 2, '%'), _pill(pt, ptype)));
    }
    if (sharpe != null && sharpeCls) {
        const [pt, ptype] = sharpePillMap[sharpeCls] || ['—','neutral'];
        rows.push(_irow('🎯', termLink(t('res.sharpeLabel'), 'sharpe'), fmt(sharpe, 3), _pill(pt, ptype)));
    }

    const parts = [];
    if (retCls)    parts.push(`${t('assess.return')} ${retTxtMap[retCls] || ''}`);
    if (riskCls)   parts.push(riskTxtMap[riskCls] || '');
    if (sharpeCls) parts.push(sharpeTxtMap[sharpeCls] || '');
    if (isBest)    parts.push(t('assess.best'));
    const summary = parts.join('. ') + (parts.length ? '.' : '');

    return insightBlock(rows, summary);
}


// ================================================================
// ОЦЕНКА B — показатели отдельных акций
// ================================================================

function assessStockStats(stockStats) {
    if (!stockStats?.length) return '';
    const lbl = periodLabel();
    const thr = _getThr();

    const bySharpe = [...stockStats].sort((a,b) => (b.sharpe??-Infinity)-(a.sharpe??-Infinity));
    const byReturn = [...stockStats].sort((a,b) => (b.mean_ret_pct??-Infinity)-(a.mean_ret_pct??-Infinity));
    const byRisk   = [...stockStats].filter(s=>s.std_ret_pct>0).sort((a,b)=>a.std_ret_pct-b.std_ret_pct);

    const topSharpe = bySharpe[0];
    const topReturn = byReturn[0];
    const topSafe   = byRisk[0];

    const rows = [];

    if (topSharpe) {
        const cls  = _classify(topSharpe.sharpe, SHARPE_THR);
        const ptype = {low:'bad',mid:'mid',high:'good'}[cls]||'neutral';
        rows.push(_irow('🏆', `${t('assess.stocks.sharpe')}: <strong>${topSharpe.ticker}</strong>`, fmt(topSharpe.sharpe,3), _pill(fmt(topSharpe.sharpe,2), ptype)));
    }
    if (topReturn) {
        const cls = _classify(topReturn.mean_ret_pct, thr.return);
        const [pt,ptype] = {low:[t('assess.ret.low'),'low'],mid:[t('assess.ret.mid'),'mid'],high:[t('assess.ret.high'),'high']}[cls]||['—','neutral'];
        rows.push(_irow('📈', `${t('assess.stocks.return')} / ${lbl}: <strong>${topReturn.ticker}</strong>`, fmt(topReturn.mean_ret_pct,3,'%'), _pill(pt,ptype)));
    }
    if (topSafe) {
        const cls = _classify(topSafe.std_ret_pct, thr.riskPct);
        const [pt,ptype] = {low:[t('assess.risk.low'),'low'],mid:[t('assess.risk.mid'),'mid'],high:[t('assess.risk.high'),'high']}[cls]||['—','neutral'];
        rows.push(_irow('🛡️', `${t('assess.stocks.risk')} / ${lbl}: <strong>${topSafe.ticker}</strong>`, fmt(topSafe.std_ret_pct,3,'%'), _pill(pt,ptype)));
    }

    const hasAggressive = topReturn && (topReturn.mean_ret_pct > thr.return[1]);
    const hasDefensive  = topSafe   && (topSafe.std_ret_pct < thr.riskPct[0]);
    let summary = '';
    if (hasAggressive && hasDefensive)
        summary = t('assess.stocks.mixed').replace('{agg}',topReturn.ticker).replace('{def}',topSafe.ticker);
    else if (hasAggressive)
        summary = t('assess.stocks.aggr').replace('{ticker}',topReturn.ticker);
    else if (hasDefensive)
        summary = t('assess.stocks.cons').replace('{ticker}',topSafe.ticker);
    else
        summary = t('assess.stocks.bal').replace('{ticker}',topSharpe?.ticker||'—');

    return insightBlock(rows, summary);
}


// ================================================================
// ОЦЕНКА D — матрица корреляций
// ================================================================

function assessCorrelation(correlation) {
    if (!correlation?.tickers || !correlation?.matrix) return '';
    const { tickers, matrix } = correlation;

    const pairs = [];
    for (let i = 0; i < tickers.length; i++)
        for (let j = i+1; j < tickers.length; j++)
            pairs.push({ a: tickers[i], b: tickers[j], rho: matrix[i][j] });
    if (!pairs.length) return '';

    pairs.sort((x,y) => Math.abs(y.rho)-Math.abs(x.rho));
    const topPairs = pairs.slice(0,3);

    const corrInfo = (rho) => {
        const abs = Math.abs(rho);
        if (abs >= CORR_THR[1]) return [t('assess.corr.high.lbl'),'high','🔴'];
        if (abs >= CORR_THR[0]) return [t('assess.corr.mid.lbl'),'mid','🟡'];
        return                          [t('assess.corr.low.lbl'),'low','🟢'];
    };

    const rows = topPairs.map(p => {
        const [pt,ptype,icon] = corrInfo(p.rho);
        const sign = p.rho >= 0 ? '+' : '';
        return _irow(icon, `<strong>${p.a}</strong> / <strong>${p.b}</strong>`, `ρ = ${sign}${p.rho.toFixed(3)}`, _pill(pt,ptype));
    });

    const highCount = pairs.filter(p=>Math.abs(p.rho)>=CORR_THR[1]).length;
    const total     = pairs.length;
    const ratio     = highCount/total;
    let summary = '';
    if (ratio > 0.5)
        summary = t('assess.corr.high').replace('{n}',highCount).replace('{total}',total);
    else if (ratio > 0.2)
        summary = t('assess.corr.mid').replace('{n}',highCount).replace('{total}',total);
    else
        summary = t('assess.corr.low');

    return insightBlock(rows, summary);
}


// ================================================================
// ОЦЕНКА E — матрица ковариаций
// ================================================================

function assessCovariance(covariance) {
    if (!covariance?.tickers || !covariance?.matrix) return '';
    const { tickers, matrix } = covariance;

    const variances = tickers.map((tk,i) => ({ ticker:tk, variance:matrix[i][i] }));
    variances.sort((a,b) => b.variance-a.variance);
    const mostRisky  = variances[0];
    const leastRisky = variances[variances.length-1];

    const covPairs = [];
    for (let i=0; i<tickers.length; i++)
        for (let j=i+1; j<tickers.length; j++)
            covPairs.push({ a:tickers[i], b:tickers[j], cov:matrix[i][j] });
    covPairs.sort((a,b) => Math.abs(b.cov)-Math.abs(a.cov));
    const topCov = covPairs.slice(0,2);

    const rows = [];
    if (mostRisky)
        rows.push(_irow('⚡', `${t('assess.cov.max')}: <strong>${mostRisky.ticker}</strong>`, `σ² = ${mostRisky.variance.toFixed(5)}`, _pill(t('assess.cov.pill.max'),'high')));
    if (leastRisky && leastRisky.ticker !== mostRisky?.ticker)
        rows.push(_irow('🛡️', `${t('assess.cov.min')}: <strong>${leastRisky.ticker}</strong>`, `σ² = ${leastRisky.variance.toFixed(5)}`, _pill(t('assess.cov.pill.min'),'good')));
    topCov.forEach(p => {
        const sign = p.cov >= 0 ? '+' : '';
        rows.push(_irow('🔗', `${t('assess.cov.joint')}: <strong>${p.a}</strong> / <strong>${p.b}</strong>`, `${sign}${p.cov.toFixed(5)}`, _pill(p.cov>0?t('assess.cov.joint.pos'):t('assess.cov.joint.neg'), p.cov>0?'warn':'good')));
    });

    const varRatio = leastRisky&&mostRisky&&leastRisky.variance>0 ? (mostRisky.variance/leastRisky.variance).toFixed(1) : null;
    const summary  = mostRisky && leastRisky
        ? (varRatio ? t('assess.cov.summary.ratio').replace('{r}',varRatio).replace('{max}',mostRisky.ticker).replace('{min}',leastRisky.ticker) : t('assess.cov.summary').replace('{max}',mostRisky.ticker).replace('{min}',leastRisky.ticker))
        : 'Ковариационная структура проанализирована.';

    return insightBlock(rows, summary);
}


// ================================================================
// ОЦЕНКА F — сравнительная таблица портфелей
// ================================================================

function assessComparison(data) {
    const portfolios = data.all_portfolios || [];
    if (!portfolios.length) return '';
    const lbl = periodLabel();

    const bySharpePf = [...portfolios].sort((a,b) => (b.metrics?.sharpe??-Infinity)-(a.metrics?.sharpe??-Infinity))[0];
    const byReturnPf = [...portfolios].sort((a,b) => {
        const am = adaptMetrics(a.metrics||{}); const bm = adaptMetrics(b.metrics||{});
        return (bm.return_pct??-Infinity)-(am.return_pct??-Infinity);
    })[0];
    const byRiskPf = [...portfolios].sort((a,b) => {
        const am = adaptMetrics(a.metrics||{}); const bm = adaptMetrics(b.metrics||{});
        return (am.monthly_risk??Infinity)-(bm.monthly_risk??Infinity);
    })[0];
    const bestPf = portfolios.find(p => p.name === data.best_portfolio) || portfolios[0];

    const rows = [];

    if (bySharpePf) {
        const cls   = _classify(bySharpePf.metrics?.sharpe, SHARPE_THR);
        const ptype = {low:'bad',mid:'mid',high:'good'}[cls]||'neutral';
        rows.push(_irow('🎯', `${termLink(t('assess.cmp.sharpe'),'sharpe')}: <strong>${bySharpePf.name}</strong>`, fmt(bySharpePf.metrics?.sharpe,3), _pill(fmt(bySharpePf.metrics?.sharpe,2),ptype)));
    }
    if (byReturnPf) {
        const m   = adaptMetrics(byReturnPf.metrics||{});
        const cls = _classify(m.return_pct, _getThr().return);
        const [pt,ptype] = {low:[t('assess.ret.low'),'low'],mid:[t('assess.ret.mid'),'mid'],high:[t('assess.ret.high'),'high']}[cls]||['—','neutral'];
        rows.push(_irow('📈', `${t('assess.cmp.return')} / ${lbl}: <strong>${byReturnPf.name}</strong>`, fmt(m.return_pct,2,'%'), _pill(pt,ptype)));
    }
    if (byRiskPf) {
        const m       = adaptMetrics(byRiskPf.metrics||{});
        const riskPct = (m.monthly_risk!=null&&byRiskPf.metrics?.budget>0) ? (m.monthly_risk/byRiskPf.metrics.budget)*100 : null;
        const cls     = _classify(riskPct, _getThr().riskPct);
        const [pt,ptype] = {low:[t('assess.risk.low'),'low'],mid:[t('assess.risk.mid'),'mid'],high:[t('assess.risk.high'),'high']}[cls]||['—','neutral'];
        rows.push(_irow('🛡️', `${t('assess.cmp.risk')} / ${lbl}: <strong>${byRiskPf.name}</strong>`, m.monthly_risk!=null?fmtMoney(m.monthly_risk):'—', _pill(pt,ptype)));
    }
    if (bestPf) {
        rows.push(_irow('⭐', `${t('assess.cmp.best')}: <strong>${bestPf.name}</strong>`, `${t('res.sharpeLabel')} ${fmt(bestPf.metrics?.sharpe,3)}`, _pill(t('assess.pill.best'),'good')));
    }

    const allSame = bySharpePf?.name===byReturnPf?.name && byReturnPf?.name===bestPf?.name;
    let summary = '';
    if (allSame && bestPf) {
        summary = t('assess.cmp.dominant').replace('{name}',bestPf.name);
    } else {
        const parts = [];
        if (bestPf) parts.push(t('assess.cmp.recommended').replace('{name}',bestPf.name));
        if (byRiskPf&&byRiskPf.name!==bestPf?.name) parts.push(t('assess.cmp.conservative').replace('{name}',byRiskPf.name));
        if (byReturnPf&&byReturnPf.name!==bestPf?.name) parts.push(t('assess.cmp.maxreturn').replace('{name}',byReturnPf.name));
        summary = parts.join('; ') + '.';
    }

    return insightBlock(rows, summary);
}


// ================================================================
// ОБЩИЕ УТИЛИТЫ
// ================================================================

function fmt(value, decimals = 2, suffix = '') {
    if (value == null || isNaN(value)) return '—';
    return Number(value).toFixed(decimals) + suffix;
}

function currSym() {
    // ֏ (U+058F) — Армянский драм. Символ поддерживается с Unicode 6.1+,
    // но в некоторых системных шрифтах отсутствует — оборачиваем в span с fallback-шрифтом.
    const map = { usd: '$', eur: '€', amd: '֏', rub: '₽' };
    const cur = (localStorage.getItem('currency') || 'usd').toLowerCase();
    const sym = map[cur] || '$';
    if (cur === 'amd') {
        // AMD: символ идёт ПОСЛЕ числа (армянская конвенция форматирования)
        return sym; // сам символ — позиционирование решается в fmtMoney
    }
    return sym;
}

function fmtMoney(value, decimals = 2) {
    if (value == null || isNaN(value)) return '—';
    const cur = (localStorage.getItem('currency') || 'usd').toLowerCase();
    const v   = Number(value);
    // Форматируем число в зависимости от валюты
    let numStr;
    if (cur === 'rub') {
        numStr = v.toLocaleString('ru-RU', { maximumFractionDigits: 0 });
    } else if (cur === 'amd') {
        numStr = v.toLocaleString('hy-AM', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
    } else {
        numStr = v.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    }
    // AMD: символ ֏ ставится ПОСЛЕ числа (например «12 500 ֏»)
    // Оборачиваем в span чтобы гарантировать рендеринг символа в браузерах без армянских шрифтов
    if (cur === 'amd') {
        return `${numStr} <span style="font-family:'Segoe UI Emoji','Noto Sans Armenian',sans-serif;">֏</span>`;
    }
    return currSym() + numStr;
}

function explanationBlock(text) {
    return `<div style="margin:-8px 0 16px;padding:12px 16px;background:rgba(161,163,100,0.07);border-left:3px solid var(--accent,#a1a364);border-radius:0 8px 8px 0;font-size:13px;line-height:1.6;color:var(--text-muted);">${text}</div>`;
}

function section(title, badge, content, explanation = '') {
    return `
        <div class="card animate-in" style="margin-bottom:4px;">
            <div class="card-header">
                <h2 class="card-title">${title}</h2>
                ${badge ? `<span class="badge">${badge}</span>` : ''}
            </div>
            ${explanation ? explanationBlock(explanation) : ''}
            ${content}
        </div>`;
}

function canvasBlock(id, height = 300) {
    return `<div class="chart-container" style="height:${height}px;position:relative;"><canvas id="${id}"></canvas></div>`;
}

function blockCompareCharts() {
    const lbl = periodLabel();
    return `
        <div class="chart-grid-3" style="margin-bottom:20px;">
            <div class="chart-wrapper"><div class="chart-title">💰 ${t('res.budget')} ($)</div>${canvasBlock('cmpBudgetChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">📈 ${t('res.return')}/${lbl} (%)</div>${canvasBlock('cmpReturnChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">💵 ${t('res.profit')}/${lbl} ($)</div>${canvasBlock('cmpProfitChart',220)}</div>
        </div>
        <div class="chart-grid-3">
            <div class="chart-wrapper"><div class="chart-title">⚡ ${t('res.risk')}/${lbl} (%)</div>${canvasBlock('cmpRiskChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">🎯 ${t('modal.sharpe')}</div>${canvasBlock('cmpSharpeChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">⏱ ${t('res.payback')} (${lbl})</div>${canvasBlock('cmpPaybackChart',220)}</div>
        </div>`;
}


// ================================================================
// ТАБЛИЦА МЕТРИК ПОРТФЕЛЯ
// ================================================================

function portfolioMetricsTable(p) {
    if (!p?.metrics) return `<p class="text-muted">${t('res.noData')}</p>`;
    const raw = p.metrics;
    const m   = adaptMetrics(raw);
    const lbl = periodLabel();

    const rows = [
        [t('res.budget'),                                   m.budget!=null ? fmtMoney(m.budget) : '—'],
        [t('res.profit')+'/'+lbl,                           m.monthly_profit!=null ? fmtMoney(m.monthly_profit) : '—'],
        [termLink(t('res.risk'), 'volatility')+'/'+lbl,                             m.monthly_risk!=null ? fmtMoney(m.monthly_risk) : '—'],
        [termLink(t('res.return'),'return')+'/'+lbl,        fmt(m.return_pct,4,'%')],
        [termLink(t('res.sharpeLabel'),'sharpe'),            fmt(m.sharpe,4)],
        [termLink(t('res.payback'), 'payback'),                                   m.payback_months!=null ? `${fmt(m.payback_months,1)} ${lbl}` : '—'],
    ];

    const tickers   = p.tickers  || [];
    const maxWeight = Math.max(...(p.weights||[0]).map(w=>w*100), 1);

    const compositionRows = tickers.map((tk,i) => {
        const shares = p.shares?.[i]??'—';
        const wPct   = p.weights?.[i]!=null ? p.weights[i]*100 : null;
        const barW   = wPct!=null ? Math.round((wPct/maxWeight)*120) : 0;
        return `<tr>
            <td><span class="comp-ticker">${tk}</span></td>
            <td class="comp-shares">${shares}</td>
            <td class="comp-weight-cell">
                <div class="weight-bar-wrap">
                    <div class="weight-bar" style="width:${barW}px;"></div>
                    <span class="weight-pct">${wPct!=null?wPct.toFixed(1)+'%':'—'}</span>
                </div>
            </td>
        </tr>`;
    }).join('');

    return `
        <div class="metrics-dashboard">
            ${rows.map(([label,val])=>`<div class="metric-card"><div class="metric-label">${label}</div><div class="metric-value">${val}</div></div>`).join('')}
        </div>
        ${compositionRows?`<table class="composition-table"><thead><tr><th>${t('res.ticker')}</th><th class="text-right">${t('res.shares')}</th><th class="text-right">${t('res.weight')}</th></tr></thead><tbody>${compositionRows}</tbody></table>`:''}`;
}


// ================================================================
// МАТРИЦА
// ================================================================

function matrixTable(matrixData, decimals = 4) {
    if (!matrixData?.tickers) return `<p>${t('res.noData')}</p>`;
    const { tickers, matrix } = matrixData;

    const allVals = [];
    matrix.forEach((row,i) => row.forEach((v,j) => { if(i!==j) allVals.push(v); }));
    const minV = Math.min(...allVals);
    const maxV = Math.max(...allVals);

    const heatColor = (v,isDiag) => {
        if (isDiag) return '';
        const tt = maxV===minV ? 0.5 : (v-minV)/(maxV-minV);
        return `background:rgba(${Math.round(161*tt)},${Math.round(100+58*tt)},${Math.round(100*(1-tt))},0.18);`;
    };

    const headerRow = `<tr><th style="text-align:left;min-width:60px;"></th>${tickers.map(tk=>`<th>${tk}</th>`).join('')}</tr>`;
    const rows = tickers.map((tk,i)=>`
        <tr><td class="row-label">${tk}</td>${matrix[i].map((v,j)=>{
            const isDiag=i===j;
            return `<td class="cell-val ${isDiag?'cell-diag':''}" style="${heatColor(v,isDiag)}">${v.toFixed(decimals)}</td>`;
        }).join('')}</tr>`).join('');

    return `<div class="matrix-wrap"><table class="matrix-table"><thead>${headerRow}</thead><tbody>${rows}</tbody></table></div>`;
}


// ================================================================
// ИТОГОВАЯ СРАВНИТЕЛЬНАЯ ТАБЛИЦА ПОРТФЕЛЕЙ
// ================================================================

function allPortfoliosTable(data) {
    const portfolios = data.all_portfolios || [];
    const input      = data.input_portfolio;
    if (!portfolios.length) return '';

    const lbl  = periodLabel();
    const allP = input
        ? [{ name:t('res.inputLabel'), metrics:input.metrics, isInput:true }, ...portfolios]
        : portfolios;

    const getM      = p => adaptMetrics(p.metrics||{});
    const maxSharpe = Math.max(...allP.map(p=>p.metrics?.sharpe??0));
    const maxReturn = Math.max(...allP.map(p=>getM(p).return_pct??0));
    const minRisk   = Math.min(...allP.map(p=>getM(p).monthly_risk??Infinity));

    const rows = allP.map(p => {
        const m      = getM(p);
        const isBest = p.name === data.best_portfolio;
        const isInp  = p.isInput;
        const icon   = isInp?'📋':isBest?'⭐':'✅';
        const nameBadge = isBest
            ? `<span class="cmp-badge cmp-best">${t('res.best')}</span>`
            : isInp?`<span class="cmp-badge cmp-input">${t('res.inputBadge')}</span>`:'';
        const sharpeClass = (!isInp&&p.metrics?.sharpe===maxSharpe)?'cmp-highlight-green':'';
        const retClass    = (!isInp&&m.return_pct===maxReturn)?'cmp-highlight-green':'';
        const riskClass   = (!isInp&&m.monthly_risk===minRisk)?'cmp-highlight-blue':'';
        const sharpeBar   = maxSharpe>0?Math.round(((p.metrics?.sharpe??0)/maxSharpe)*60):0;
        return `
        <tr class="cmp-row ${isBest?'cmp-row-best':''} ${isInp?'cmp-row-input':''}">
            <td class="cmp-name-cell"><div class="cmp-name-wrap"><span class="cmp-icon">${icon}</span><div><div class="cmp-name">${p.name}</div>${nameBadge}</div></div></td>
            <td class="cmp-val"><span class="cmp-dollar">${m.budget!=null?fmtMoney(m.budget,0):'—'}</span></td>
            <td class="cmp-val cmp-positive">${m.monthly_profit!=null?fmtMoney(m.monthly_profit):'—'}</td>
            <td class="cmp-val ${riskClass}">${m.monthly_risk!=null?fmtMoney(m.monthly_risk):'—'}</td>
            <td class="cmp-val ${sharpeClass}"><div class="cmp-sharpe-wrap"><span>${fmt(p.metrics?.sharpe,4)}</span><div class="cmp-bar" style="width:${sharpeBar}px"></div></div></td>
            <td class="cmp-val ${retClass}">${fmt(m.return_pct,4,'%')}</td>
            <td class="cmp-val">${m.payback_months!=null?fmt(m.payback_months,1)+` ${lbl}`:'—'}</td>
        </tr>`;
    }).join('');

    return `<div class="cmp-table-wrap"><table class="cmp-table">
        <thead><tr>
            <th class="cmp-th-name">${t('res.portfolio')}</th>
            <th class="cmp-th">${t('res.budget')}</th>
            <th class="cmp-th">${t('res.profit')+'/'+lbl}</th>
            <th class="cmp-th">${t('res.risk')+'/'+lbl}</th>
            <th class="cmp-th">${termLink(t('res.sharpeLabel'),'sharpe')}</th>
            <th class="cmp-th">${t('res.return')+'/'+lbl}</th>
            <th class="cmp-th">${t('res.payback')}</th>
        </tr></thead>
        <tbody>${rows}</tbody>
    </table></div>`;
}


// ================================================================
// БЛОКИ ГРАФИКОВ
// ================================================================

function blockInputPieChart(data) {
    if (!data.input_portfolio) return '';
    return section('📊 '+t('res.inputPieTitle'), null, canvasBlock('inputPieChart',280));
}

function blockStockCharts(data) {
    if (!data.stock_stats?.length) return '';
    const lbl = periodLabel();
    return section('📈 '+t('res.stockAnalysis'), null, `
        <div class="chart-grid-3" style="margin-bottom:20px;">
            <div class="chart-wrapper"><div class="chart-title">${t('res.return')+'/'+lbl} (%)</div>${canvasBlock('stockReturnChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">${t('res.risk')+'/'+lbl} (%)</div>${canvasBlock('stockRiskChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">${t('modal.sharpe')}</div>${canvasBlock('stockSharpeChart',220)}</div>
        </div>
        <div class="chart-grid-3">
            <div class="chart-wrapper"><div class="chart-title">${t('res.stockPrice')}</div>${canvasBlock('stockPriceChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">${t('res.profit')+'/'+lbl} ($)</div>${canvasBlock('stockProfitChart',220)}</div>
            <div class="chart-wrapper"><div class="chart-title">${t('res.risk')+'/'+lbl} ($)</div>${canvasBlock('stockAbsRiskChart',220)}</div>
        </div>`);
}


// ================================================================
// НОВИЧОК
// ================================================================

function renderBeginnerResults(data, container) {
    const best      = getBestPortfolio(data);
    const nTickers  = (data.all_portfolios?.[0]?.tickers||[]).length;
    const budgetStr = data.input_portfolio ? fmtMoney(data.input_portfolio.metrics?.budget) : '';
    let html = '';

    // 1. Исходный портфель
    if (data.input_portfolio) {
        const inputExpl = nTickers
            ? t('res.inputPortfolioDesc').replace('{n}',`<strong>${nTickers}</strong>`).replace('{budget}', budgetStr?` ${t('res.for')} <strong>${budgetStr}</strong>`:'')
            : t('res.inputMetricsOnly');
        html += blockInputPieChart(data);
        html += section('📋 '+t('res.yourPortfolio'), null, portfolioMetricsTable(data.input_portfolio), inputExpl);
        // ОЦЕНКА A — исходный портфель
        html += assessPortfolio(data.input_portfolio.metrics, t('res.yourPortfolio'), false);
    }

    // 2. Анализ акций
    if (data.stock_stats?.length) {
        html += blockStockCharts(data);
        // ОЦЕНКА B
        html += assessStockStats(data.stock_stats);
    }

    // 3. Лучший портфель
    if (best) {
        const bestName = best.name || data.best_portfolio || t('res.bestFallback');
        html += section('✅ '+t('res.optimPortfolio'), t('res.best'),
            portfolioMetricsTable(best),
            t('res.bestAlgoDesc').replace('{name}',`<strong>${bestName}</strong>`)+' '+t('res.keyMetrics'));
        // ОЦЕНКА A — результат
        html += assessPortfolio(best.metrics, bestName, true);
    }

    // 4. Состав
    if (best) html += section(`🥧 ${t('res.optPieTitle')}`, null, canvasBlock('optPieChart',280), t('res.pieChartDesc'));

    // 5. Графики сравнения
    if (best) html += section(`🔀 ${t('res.compareTitle')}`, null, blockCompareCharts(), t('res.compareDesc'));

    container.innerHTML = html;

    initInputPieChart(data);
    initStockCharts(data);
    if (best) initOptPieChart(best,'optPieChart');
    if (data.input_portfolio && best) initCompareChart(data,[best]);
}


// ================================================================
// ПРОФЕССИОНАЛ
// ================================================================

function renderProResults(data, container) {
    const portfolios = data.all_portfolios || [];
    const best       = getBestPortfolio(data);
    let html = '';

    // 1. Исходный портфель
    html += blockInputPieChart(data);
    if (data.input_portfolio) {
        html += section('📋 '+t('res.inputMetricsTitle'), null, portfolioMetricsTable(data.input_portfolio), '');
        // ОЦЕНКА A — исходный
        html += assessPortfolio(data.input_portfolio.metrics, t('res.inputMetricsTitle'), false);
    }

    // 2. Анализ акций
    html += blockStockCharts(data);
    if (data.stock_stats?.length) html += assessStockStats(data.stock_stats);

    // 3. Матрица корреляций
    if (data.correlation) {
        html += section('🔗 '+t('res.corrMatrix'), null, matrixTable(data.correlation,4), t('res.corrMatrixDesc'));
        // ОЦЕНКА D
        html += assessCorrelation(data.correlation);
    }

    // 4. Матрица ковариаций
    if (data.covariance) {
        html += section('📐 '+t('res.covMatrix'), null, matrixTable(data.covariance,6), t('res.covMatrixDesc'));
        // ОЦЕНКА E
        html += assessCovariance(data.covariance);
    }

    // 5. Каждый портфель-результат
    portfolios.forEach(p => {
        const isBest = p.name === data.best_portfolio;
        html += section(
            `✅ ${t('res.portfolio')}: ${p.name}`,
            isBest ? t('res.best') : null,
            portfolioMetricsTable(p),
            isBest
                ? t('res.bestAlgoDesc').replace('{name}',`<strong>${p.name}</strong>`)
                : t('dash.altPortfolio').replace('{name}',`<strong>${p.name}</strong>`)
        );
        // ОЦЕНКА A — каждый портфель
        html += assessPortfolio(p.metrics, p.name, isBest);
    });

    // 6. Диаграммы состава
    if (portfolios.length) {
        const pieSections = portfolios.map((p,i)=>`<div class="chart-wrapper"><div class="chart-title">${p.name}</div>${canvasBlock('optPie_'+i,240)}</div>`).join('');
        html += section(`🥧 ${t('res.allPieTitle')}`, null, `<div class="chart-grid">${pieSections}</div>`, t('res.allPieDesc'));
    }

    // 7. Графики сравнения
    if (data.input_portfolio && portfolios.length) {
        html += section(`🔀 ${t('res.allCompareTitle')}`, null, blockCompareCharts(), t('res.allCompareDesc'));
    }

    // 8. Итоговая таблица
    if (portfolios.length) {
        html += section(`📊 ${t('res.finalTableTitle')}`, null, allPortfoliosTable(data), t('res.finalTableDesc'));
        // ОЦЕНКА F
        html += assessComparison(data);
    }

    container.innerHTML = html;

    initInputPieChart(data);
    initStockCharts(data);
    portfolios.forEach((p,i) => initOptPieChart(p,'optPie_'+i));
    if (data.input_portfolio && portfolios.length) initCompareChart(data,portfolios);
}


// ================================================================
// ВСПОМОГАТЕЛЬНЫЕ
// ================================================================

function getBestPortfolio(data) {
    const portfolios = data.all_portfolios || [];
    if (!portfolios.length) return null;
    return portfolios.find(p => p.name === data.best_portfolio) || portfolios[0];
}
