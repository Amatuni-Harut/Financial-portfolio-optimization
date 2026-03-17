/**
 * dashboard.js — Главный оркестратор дашборда AssetAlpha.
 *
 * Содержит встроенные копии критических функций из api.js
 * (_dash_request, _dash_runOptimization, _dash_searchStocks)
 * для защиты от проблем с браузерным кешированием api.js.
 */

// ================================================================
// ВСТРОЕННЫЕ API-ФУНКЦИИ (не зависят от api.js)
// ================================================================

async function _dash_request(endpoint, method = 'GET', data = null) {
    const token    = localStorage.getItem('auth_token');
    const currency = localStorage.getItem('currency') || 'usd';
    const level    = localStorage.getItem('auth_level') || 'beginner';
    const headers  = {
        'Content-Type':          'application/json',
        'X-Settings-Currency':   currency,
        'X-Knowledge-Level':     level,
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    };
    const resp = await fetch(endpoint, {
        method,
        headers,
        body: data ? JSON.stringify(data) : null,
    });
    if (resp.status === 401) {
        localStorage.removeItem('auth_token');
        window.location.href = '/login.html';
        throw new Error(t('dash.session'));
    }
    if (!resp.ok) {
        let msg = `HTTP ${resp.status}`;
        try { const e = await resp.json(); msg = e.detail || e.message || msg; } catch(_){}
        throw new Error(msg);
    }
    return resp.json();
}

async function _dash_runOptimization(assets, params, knowledgeLevel) {
    const {
        budget = 10000, startDate = null, endDate = null,
        optimizationModel = 'max_sharpe', riskFreeRate = 0.02,
        maxAssets = null, isManualWeights = false,
    } = params;

    const allocationLimits = {};
    let hasAnyLimit = false;
    assets.forEach(a => {
        const min = a.minWeight != null ? parseFloat(a.minWeight) / 100 : null;
        const max = a.maxWeight != null ? parseFloat(a.maxWeight) / 100 : null;
        if (min != null || max != null) {
            hasAnyLimit = true;
            allocationLimits[a.ticker] = {
                min: min != null ? min : 0.0,
                max: max != null ? max : 1.0,
            };
        }
    });

    const payload = {
        assets: assets.map(a => ({
            ticker:   a.ticker,
            quantity: a.quantity ? parseInt(a.quantity) : null,
            weight:   isManualWeights && a.weight ? parseFloat(a.weight) / 100 : null,
        })),
        budget:             parseFloat(budget),
        start_date:         startDate,
        end_date:           endDate,
        optimization_model: optimizationModel,
        risk_free_rate:     parseFloat(riskFreeRate),
        max_assets:         maxAssets ? parseInt(maxAssets) : null,
        allocation_limits:  hasAnyLimit ? allocationLimits : null,
        manual_weights:     isManualWeights,
        knowledge_level:    knowledgeLevel
            || localStorage.getItem('auth_level')
            || 'beginner',
    };
    return _dash_request('/api/optimize', 'POST', payload);
}

async function _dash_searchStocks(query) {
    return _dash_request(`/api/stocks/search?query=${encodeURIComponent(query)}`);
}



// ================================================================
// ГЛОБАЛЬНОЕ СОСТОЯНИЕ
// ================================================================

const DashboardState = {
    assets:          [],  // { ticker, name, sector, quantity, weight, minWeight, maxWeight }
    charts:          {},  // хранилище Chart.js инстанций (ключ: canvas id)
    isManualWeights: false,
    lastResult:      null,
    dateWarnings:    {},   // { ticker: { level: 'error'|'warn', text: string } }

    /** Сохраняет активы и последний результат в localStorage */
    save() {
        try {
            localStorage.setItem('da_assets', JSON.stringify(this.assets));
            localStorage.setItem('da_manual', String(this.isManualWeights));
            if (this.lastResult) {
                // Не сохраняем efficient_frontier — слишком большой
                const slim = { ...this.lastResult };
                delete slim.efficient_frontier;
                localStorage.setItem('da_result', JSON.stringify(slim));
            }
        } catch (e) {
            console.warn('DashboardState.save failed:', e);
        }
    },

    /** Восстанавливает активы и последний результат из localStorage */
    load() {
        try {
            const a = localStorage.getItem('da_assets');
            if (a) this.assets = JSON.parse(a);
            const m = localStorage.getItem('da_manual');
            if (m !== null) this.isManualWeights = (m === 'true');
            const r = localStorage.getItem('da_result');
            if (r) this.lastResult = JSON.parse(r);
        } catch (e) {
            console.warn('DashboardState.load failed:', e);
        }
    },
};


// ================================================================
// ИНИЦИАЛИЗАЦИЯ
// ================================================================

document.addEventListener('DOMContentLoaded', () => {
    // Восстанавливаем состояние после навигации (настройки, скринер → обратно)
    DashboardState.load();

    initDates();
    initLevelToggle();
    initSurvey();
    applyKnowledgeLevel();
    bindEvents();
    renderAssetList();  // из assetTable.js

    // Если был сохранён результат — восстанавливаем его
    if (DashboardState.lastResult) {
        const level = AppState.get('knowledgeLevel') || 'beginner';
        try {
            renderResults(DashboardState.lastResult, level);
        } catch(e) {
            console.warn('Не удалось восстановить результаты:', e);
            DashboardState.lastResult = null;
        }
    }

    // Отображаем имя пользователя в sidebar если авторизован
    const username = typeof Auth !== 'undefined' ? Auth.getUsername() : null;
    if (username) {
        const el = document.getElementById('sidebarUsername');
        if (el) el.textContent = username;
    }
});

function initDates() {
    const endEl   = document.getElementById('endDate');
    const startEl = document.getElementById('startDate');

    // Fix: restore saved dates from localStorage, fall back to default (3 years)
    const savedStart = localStorage.getItem('da_start_date');
    const savedEnd   = localStorage.getItem('da_end_date');

    if (savedStart && savedEnd) {
        if (startEl) startEl.value = savedStart;
        if (endEl)   endEl.value   = savedEnd;
    } else {
        const end   = new Date();
        const start = new Date();
        start.setFullYear(end.getFullYear() - 3);
        if (endEl)   endEl.valueAsDate   = end;
        if (startEl) startEl.valueAsDate = start;
    }

    // Persist dates on change
    startEl?.addEventListener('change', () => localStorage.setItem('da_start_date', startEl.value));
    endEl?.addEventListener('change',   () => localStorage.setItem('da_end_date',   endEl.value));

    // Восстанавливаем сохранённые параметры алгоритма (после входа с аккаунтом)
    const lastAlgo = localStorage.getItem('da_last_algo');
    const lastRfr  = localStorage.getItem('da_last_rfr');
    if (lastAlgo) {
        const algoEl = document.getElementById('algorithm');
        if (algoEl) algoEl.value = lastAlgo;
    }
    if (lastRfr) {
        const rfrEl = document.getElementById('riskFreeRate');
        if (rfrEl) rfrEl.value = lastRfr;
    }

    // При изменении дат — автоматически перепроверяем совместимость акций
    let _dateCheckTimer = null;
    const triggerCheck = () => {
        clearTimeout(_dateCheckTimer);
        _dateCheckTimer = setTimeout(() => checkAssetDates(), 600);
    };
    document.getElementById('startDate')?.addEventListener('change', triggerCheck);
    document.getElementById('endDate')?.addEventListener('change',   triggerCheck);
}


// ================================================================
// АВТОМАТИЧЕСКАЯ ПРОВЕРКА ДАТ АКЦИЙ (показывается под каждой акцией)
// ================================================================

let _checkDateAbort = null;  // для отмены параллельных запросов

async function checkAssetDates() {
    const startVal = document.getElementById('startDate')?.value;
    const endVal   = document.getElementById('endDate')?.value;
    const assets   = DashboardState.assets;

    // Сброс предыдущих предупреждений
    DashboardState.dateWarnings = {};
    renderAssetList();

    if (!assets.length || !startVal) return;

    // Показываем индикатор «проверка...» в таблице
    assets.forEach(a => {
        DashboardState.dateWarnings[a.ticker] = { level: 'checking', text: t('dash.checking') };
    });
    renderAssetList();

    let ranges;
    try {
        const tickers = assets.map(a => a.ticker).join(',');
        const resp = await fetch(`/api/stocks/date-range?tickers=${tickers}`);
        if (!resp.ok) { DashboardState.dateWarnings = {}; renderAssetList(); return; }
        ranges = await resp.json();
    } catch (e) {
        DashboardState.dateWarnings = {};
        renderAssetList();
        return;
    }

    // Вычисляем предупреждения
    const warnings = {};
    for (const info of (ranges || [])) {
        const { ticker, first_date, last_date } = info;
        if (!first_date) continue;

        const firstYear = first_date.slice(0, 4);
        const lastYear  = last_date  ? last_date.slice(0, 4) : null;

        if (startVal && startVal < first_date) {
            warnings[ticker] = {
                level: 'error',
                text:  t('dash.dataOnlyFrom').replace('{first}', firstYear),
            };
        } else if (startVal && last_date && startVal > last_date) {
            warnings[ticker] = {
                level: 'error',
                text:  t('dash.noDataPeriod').replace('{last}', lastYear),
            };
        } else if (endVal && last_date && endVal > last_date) {
            warnings[ticker] = {
                level: 'warn',
                text:  t('dash.dataUntil').replace('{end}', endVal.slice(0,4)).replace(/\{last\}/g, lastYear),
            };
        } else {
            // Данные есть — всё в порядке
            warnings[ticker] = { level: 'ok', text: t('dash.dataFrom').replace('{first}', firstYear).replace('{last}', lastYear || '—') };
        }
    }

    DashboardState.dateWarnings = warnings;
    renderAssetList();
}



function applyKnowledgeLevel() {
    const isPro = AppState.get('knowledgeLevel') === 'professional';

    const proBlock = document.getElementById('proFeatures');
    if (proBlock) proBlock.style.display = isPro ? 'block' : 'none';

    // Модели оптимизации: для новичка скрываем сложные
    if (!isPro) {
        ['risk_parity', 'min_cvar', 'all'].forEach(val => {
            const opt = document.querySelector(`#algorithm option[value="${val}"]`);
            if (opt) opt.remove();
        });
    }
}



// ================================================================
// ПЕРЕКЛЮЧАТЕЛЬ УРОВНЯ ЗНАНИЙ (v1.2)
// ================================================================

function initLevelToggle() {
    const track = document.getElementById('levelToggle');
    const thumb = document.getElementById('levelToggleThumb');
    const hint  = document.getElementById('levelToggleHint');
    if (!track || !thumb) return;

    const opts = track.querySelectorAll('.level-toggle-opt');
    const HINTS = {
        beginner:     t('dash.beginner'),
        professional: t('dash.professional'),
    };

    function positionThumb(level) {
        const active = track.querySelector(`[data-level="${level}"]`);
        if (!active) return;
        thumb.style.width     = active.offsetWidth + 'px';
        thumb.style.transform = `translateX(${active.offsetLeft - 4}px)`;
    }

    function setLevel(level, save) {
        opts.forEach(o => o.classList.toggle('active', o.dataset.level === level));
        if (hint) hint.textContent = HINTS[level] || '';
        // Небольшой delay чтобы DOM отрисовал шрифт перед измерением
        requestAnimationFrame(() => positionThumb(level));

        if (save) {
            AppState.setKnowledgeLevel(level);
            applyKnowledgeLevel();
            renderAssetList();

            // Сохраняем на сервер если залогинен
            const token = typeof Auth !== 'undefined' ? Auth.getToken() : null;
            if (token) {
                fetch(`/api/auth/level?level=${level}`, {
                    method: 'PATCH',
                    headers: { 'Authorization': `Bearer ${token}` }
                })
                .then(r => r.ok ? r.json() : null)
                .then(data => {
                    if (data?.access_token) {
                        Auth.setToken(data.access_token);
                        Auth.setLevel(level);
                    }
                    showToast(level === 'professional' ? (typeof t==='function'?'🎓 '+t('dash.professional'):'🎓 Pro') : (typeof t==='function'?'📘 '+t('dash.beginner'):'📘 Beginner'), 'success');
                })
                .catch(() => showToast('Режим изменён локально', 'info'));
            } else {
                showToast(level === 'professional' ? (typeof t==='function'?'🎓 '+t('dash.professional'):'🎓 Pro') : (typeof t==='function'?'📘 '+t('dash.beginner'):'📘 Beginner'), 'success');
            }
        }
    }

    // Клик по треку
    track.addEventListener('click', e => {
        const opt = e.target.closest('[data-level]');
        if (!opt) return;
        const newLevel = opt.dataset.level;
        const cur = AppState.get('knowledgeLevel') || 'beginner';
        if (newLevel !== cur) setLevel(newLevel, true);
    });

    // Инициализация позиции из текущего состояния
    const cur = AppState.get('knowledgeLevel') || 'beginner';
    // Wait for full layout
    setTimeout(() => setLevel(cur, false), 50);
}

// ================================================================
// МИНИ-ОПРОС — ПРОФИЛЬ ИНВЕСТОРА (v1.3)
// ================================================================

/**
 * Конфигурация: как ответы влияют на параметры оптимизации.
 *
 * risk:
 *   low    → min_volatility, risk_free_rate=4%, ограничение max_weight=30%
 *   medium → max_sharpe,     risk_free_rate=3%
 *   high   → monte_carlo,    risk_free_rate=2%
 *
 * horizon:
 *   1  → period=year, dates: 1 год
 *   3  → period=year, dates: 3 года
 *   5  → period=year, dates: 5 лет  (default)
 *   10 → period=year, dates: 10 лет
 */
const SurveyConfig = {
    risk: {
        low:    { model: 'min_volatility', rfr: 4.0, label: t('algo.minVol') },
        medium: { model: 'max_sharpe',     rfr: 3.0, label: t('algo.maxSharpe') },
        high:   { model: 'monte_carlo',    rfr: 2.0, label: 'Monte Carlo' },
    },
    horizon: {
        '1':  1,
        '3':  3,
        '5':  5,
        '10': 10,
    }
};

// Текущий профиль (хранится в sessionStorage)
const SurveyState = {
    risk:    'medium',   // 'low' | 'medium' | 'high' — совпадает с HTML default
    stocks:  true,
    horizon: '5',    // '1' | '3' | '5' | '10'
    applied: false,  // true после нажатия "Применить" или "Пропустить"

    load() {
        try {
            const s = localStorage.getItem('aa_survey');
            if (s) Object.assign(this, JSON.parse(s));
        } catch(e) {}
    },
    save() {
        try {
            localStorage.setItem('aa_survey', JSON.stringify({
                risk: this.risk, stocks: this.stocks,
                horizon: this.horizon, applied: this.applied
            }));
        } catch(e) {}
    },
    isComplete() { return !!this.risk; }
};

function initSurvey() {
    SurveyState.load();

    // Восстанавливаем кнопки из сохранённого состояния
    _restoreSurveyUI();

    // Если опрос уже применён — показываем строку-итог
    if (SurveyState.applied) {
        _collapseSurveyToSummary();
    }

    // Клики по survey-кнопкам
    document.querySelectorAll('.survey-btn[data-group]').forEach(btn => {
        btn.addEventListener('click', () => {
            const group = btn.dataset.group;
            const value = btn.dataset.value;
            document.querySelectorAll(`.survey-btn[data-group="${group}"]`)
                .forEach(b => b.classList.remove('survey-btn--active'));
            btn.classList.add('survey-btn--active');
            if (group === 'risk')    SurveyState.risk    = value;
            if (group === 'horizon') SurveyState.horizon = value;
            SurveyState.save();
            // Fix: immediately apply to form so algorithm/dates update on every click,
            // not only after pressing "Применить"
            if (SurveyState.isComplete()) _applySurveyToForm();
        });
    });

    // Чекбоксы типов активов
    const cbStocks = document.getElementById('cbStocks');
    if (cbStocks) cbStocks.addEventListener('change', () => {
        SurveyState.stocks = cbStocks.checked;
        SurveyState.save();
    });

    // Кнопка "Применить"
    document.getElementById('surveyApplyBtn')?.addEventListener('click', () => {
        SurveyState.applied = true;
        SurveyState.save();
        _applySurveyToForm();
        _collapseSurveyToSummary();
    });

    // Кнопка "Пропустить →"
    document.getElementById('surveySkipBtn')?.addEventListener('click', () => {
        SurveyState.applied = true;
        SurveyState.save();
        _collapseSurveyToSummary(true);
    });

    // Кнопка "изменить" в строке-итоге
    document.getElementById('surveyEditBtn')?.addEventListener('click', () => {
        document.getElementById('surveyProfileSummary').style.display = 'none';
        document.getElementById('surveyForm').style.display = 'block';
        SurveyState.applied = false;
        SurveyState.save();
    });

    // Если опрос уже заполнен — применяем параметры
    if (SurveyState.isComplete()) _applySurveyToForm();
}

function _collapseSurveyToSummary(skipped = false) {
    const form    = document.getElementById('surveyForm');
    const summary = document.getElementById('surveyProfileSummary');
    const text    = document.getElementById('surveyProfileText');
    if (!form || !summary) return;

    form.style.display    = 'none';
    summary.style.display = 'flex';

    if (skipped) {
        if (text) text.textContent = t('dash.defaultParams');
        return;
    }

    const riskLabels    = { low: t('dash.lowRisk'), medium: t('dash.mediumRisk'), high: t('dash.highRisk') };
    const horizonLabels = { '1': '1 год', '3': '3 года', '5': '5 лет', '10': '10+ лет' };
    const riskLabel    = riskLabels[SurveyState.risk]    || t('dash.mediumRisk');
    const horizonLabel = horizonLabels[SurveyState.horizon] || '5 лет';
    const assetLabel   = SurveyState.stocks ? t('dash.assetLabel') : t('dash.assetsLabel');

    if (text) text.textContent = t('dash.profile').replace('{risk}', riskLabel).replace('{assets}', assetLabel).replace('{horizon}', horizonLabel);
}



function _restoreSurveyUI() {
    // Кнопки
    if (SurveyState.risk) {
        document.querySelectorAll('.survey-btn[data-group="risk"]')
            .forEach(b => b.classList.toggle('survey-btn--active', b.dataset.value === SurveyState.risk));
    }
    document.querySelectorAll('.survey-btn[data-group="horizon"]')
        .forEach(b => b.classList.toggle('survey-btn--active', b.dataset.value === SurveyState.horizon));

    // Чекбоксы
    const cbS = document.getElementById('cbStocks');
}

function _applySurveyToForm() {
    if (!SurveyState.isComplete()) return;

    const riskCfg    = SurveyConfig.risk[SurveyState.risk];
    const horizonYrs = SurveyConfig.horizon[SurveyState.horizon] || 5;

    // 1. Модель оптимизации
    const algoEl = document.getElementById('algorithm');
    if (algoEl) algoEl.value = riskCfg.model;

    // 2. Безрисковая ставка
    const rfrEl = document.getElementById('riskFreeRate');
    if (rfrEl) rfrEl.value = riskCfg.rfr;

    // 3. Даты (горизонт)
    const endDate   = new Date();
    const startDate = new Date();
    startDate.setFullYear(endDate.getFullYear() - horizonYrs);
    const endEl   = document.getElementById('endDate');
    const startEl = document.getElementById('startDate');
    if (endEl)   endEl.valueAsDate   = endDate;
    if (startEl) startEl.valueAsDate = startDate;
    // Fix: persist dates applied from survey profile
    if (startEl) localStorage.setItem('da_start_date', startEl.value);
    if (endEl)   localStorage.setItem('da_end_date',   endEl.value);

    // 4. Badge и подсказка
    const badge = document.getElementById('surveyBadge');
    const hint  = document.getElementById('surveyHint');
    if (badge) { badge.textContent = t('dash.applied'); badge.style.background = 'rgba(161,163,100,0.2)'; }
    if (hint) {
        const assetStr = [
            SurveyState.stocks ? t('dash.assetLabel').toLowerCase() : null,
        ].filter(Boolean).join(' + ');
        hint.textContent = `✅ ${t('model.optimModel')}: ${riskCfg.label} · ${t('model.riskFree')}: ${riskCfg.rfr}% · ${t('survey.horizon')}: ${horizonYrs}г · ${t('dash.assetsLabel')}: ${assetStr || '—'}`;
        hint.classList.add('survey-hint--applied');
    }
}

// Экспорт для использования в runOptimize
function getSurveyState() { return SurveyState; }


// ================================================================
// СОБЫТИЯ
// ================================================================

function bindEvents() {
    // Поиск тикеров
    const searchInput = document.getElementById('searchInput');
    let searchTimer;
    searchInput?.addEventListener('input', e => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => handleSearch(e.target.value), 300);
    });
    searchInput?.addEventListener('focus', () => {
        // При фокусе без текста — показываем избранное
        if (!searchInput.value.trim()) showFavoritesInSearch();
    });
    searchInput?.addEventListener('blur', () => setTimeout(hideSearch, 200));

    // Переключатель периода (День / Месяц / Год)
    document.querySelectorAll('.period-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.period-btn').forEach(b => b.classList.remove('period-btn--active'));
            btn.classList.add('period-btn--active');
            const period = btn.dataset.period;
            document.getElementById('calcPeriod').value = period;
            // Если есть последний результат — перерендерить с новым периодом
            if (DashboardState.lastResult) {
                const level = AppState.get('knowledgeLevel') || 'beginner';
                renderResults(DashboardState.lastResult, level);
            }
        });
    });

    // Кнопки
    document.getElementById('optimizeBtn')?.addEventListener('click', runOptimize);
    document.getElementById('refreshDataBtn')?.addEventListener('click', handleRefreshData);

    // Заголовок таблицы — очистить все
    document.getElementById('clearAssetsBtn')?.addEventListener('click', clearAllAssets);

    // Переключатель диверсификации (pro)
    const divToggle = document.getElementById('diversificationToggle');
    divToggle?.addEventListener('click', () => {
        divToggle.classList.toggle('active');
        DashboardState.isManualWeights = divToggle.classList.contains('active');
        renderAssetList();
    });

    // Переключатель проверки дат (Bloomberg-style Вкл/Выкл)
    const _initDateCheck = () => {
        const checkbox  = document.getElementById('dateCheckToggle');
        const btnOff    = document.getElementById('dateCheckOff');
        const btnOn     = document.getElementById('dateCheckOn');
        const descEl    = document.getElementById('dateCheckDesc');
        const wrap      = document.getElementById('dateCheckToggleWrap');
        if (!checkbox || !btnOff || !btnOn) return;

        const accent = 'var(--accent,#a1a364)';
        const DESC_OFF = `<span style="color:var(--text-muted);">⬤</span>&nbsp;
            <strong style="color:var(--text);">${t('dash.dateOff')}</strong> —
            оптимизация запускается без проверки дат.
            Если данных за выбранный период нет — сервер вернёт ошибку.`;
        const DESC_ON = `<span style="color:${accent};">⬤</span>&nbsp;
            <strong style="color:var(--text);">${t('dash.dateOn')}</strong> —
            система проверяет дату появления каждой акции в базе.
            Если выбранный период начинается раньше доступных данных,
            запуск будет заблокирован с указанием конкретной акции и даты.`;

        const apply = (on) => {
            checkbox.checked = on;
            localStorage.setItem('da_date_check', String(on));
            if (on) {
                btnOn.style.cssText  = `padding:5px 14px;font-size:12px;font-weight:700;
                    background:${accent};color:#fff;transition:all .18s;border-radius:6px;`;
                btnOff.style.cssText = `padding:5px 14px;font-size:12px;font-weight:600;
                    color:var(--text-muted);transition:all .18s;`;
            } else {
                btnOff.style.cssText = `padding:5px 14px;font-size:12px;font-weight:700;
                    background:rgba(255,255,255,0.08);color:var(--text);transition:all .18s;border-radius:6px;`;
                btnOn.style.cssText  = `padding:5px 14px;font-size:12px;font-weight:600;
                    color:var(--text-muted);transition:all .18s;`;
            }
            if (descEl) descEl.innerHTML = on ? DESC_ON : DESC_OFF;
        };

        // Восстанавливаем из localStorage
        apply(localStorage.getItem('da_date_check') === 'true');

        wrap?.addEventListener('click', () => apply(!checkbox.checked));
    };
    _initDateCheck();


    // Переключатель колонок Min/Max
    document.getElementById('colToggleBtn')?.addEventListener('click', toggleExtraColumns);

    // Кнопка "очистить" (trash)
    document.getElementById('clearBtn')?.addEventListener('click', clearAllAssets);
}


// ================================================================
// ПОИСК ТИКЕРОВ
// ================================================================

async function handleSearch(query) {
    if (query.length < 2) { hideSearch(); return; }
    try {
        const results = await (typeof searchStocks !== "undefined" ? searchStocks(query) : _dash_searchStocks(query));
        renderSearchResults(results);
    } catch (err) {
        console.error('Поиск:', err.message);
    }
}

function getFavoriteTickers() {
    const _fk = (() => { const u = localStorage.getItem('auth_username'); return u ? `favorites_${u}` : 'favorites_guest'; })();
    try { return JSON.parse(localStorage.getItem(_fk) || '[]'); }
    catch { return []; }
}

function showFavoritesInSearch() {
    const favs = getFavoriteTickers();
    if (!favs.length) return;

    // Берём данные из fullMarketData если он есть (загружен скринером),
    // иначе строим заглушки только из тикеров
    const marketData = (typeof fullMarketData !== 'undefined' && fullMarketData.length)
        ? fullMarketData
        : [];

    const favItems = favs.map(ticker => {
        const found = marketData.find(m => m.symbol === ticker);
        return {
            ticker,
            name:   found?.name   || ticker,
            sector: found?.sector || '',
        };
    });

    renderSearchResults(favItems, true);
}

function renderSearchResults(stocks, isFavorites = false) {
    const container = document.getElementById('searchResults');
    if (!container) return;

    const favs = getFavoriteTickers();

    const header = isFavorites
        ? '<div class="search-section-header">⭐ Избранное</div>'
        : '';

    container.innerHTML = header + (stocks.length
        ? stocks.map(s => {
            const isFav = favs.includes(s.ticker);
            return `
            <div class="search-item"
                 data-ticker="${escapeAttr(s.ticker)}"
                 data-name="${escapeAttr(s.name)}"
                 data-sector="${escapeAttr(s.sector || '')}"
                 data-asset-type="${escapeAttr(s.asset_type || 'stock')}">
                <div style="display:flex;align-items:center;gap:8px;">
                    ${isFav ? `<span class="search-fav-star" title="${t('dash.inFavorites')}">★</span>` : ''}
                    <span class="search-ticker">${escapeAttr(s.ticker)}</span>
                    <span class="search-name">— ${escapeAttr(s.name)}</span>
                </div>
                ${s.sector ? `<div class="search-sector">${escapeAttr(s.sector)}</div>` : ''}
            </div>`;
          }).join('')
        : `<div class="search-item search-empty">${t('dash.searching')}</div>`);

    container.classList.add('active');

    container.addEventListener('click', e => {
        const item = e.target.closest('[data-ticker]');
        if (item) {
            addAsset(item.dataset.ticker, item.dataset.name, item.dataset.sector, item.dataset.assetType);
        }
    }, { once: true });
}

function hideSearch() {
    document.getElementById('searchResults')?.classList.remove('active');
}


// ================================================================
// ВАЛИДАЦИЯ
// ================================================================

function validateForm() {
    const assets = DashboardState.assets;

    if (assets.length < 2)
        return t('dash.addMin2');

    for (const a of assets) {
        if (!a.quantity || a.quantity <= 0)
            return t('dash.setShares').replace('{ticker}', a.ticker);
        if (a.quantity > 1000)
            return `${a.ticker}: максимальное количество акций — 1000.`;
    }

    // Базовая проверка дат
    const startVal = document.getElementById('startDate')?.value;
    const endVal   = document.getElementById('endDate')?.value;
    if (startVal && endVal && startVal >= endVal)
        return t('dash.startBeforeEnd');
    const now = new Date().toISOString().slice(0, 10);
    if (endVal && endVal > now)
        return t('dash.endFuture');

    if (AppState.get('knowledgeLevel') === 'professional') {
        let totalMin = 0;
        for (const a of assets) {
            if (a.minWeight != null) totalMin += parseFloat(a.minWeight);
            if (a.minWeight != null && a.maxWeight != null &&
                parseFloat(a.minWeight) > parseFloat(a.maxWeight))
                return `${a.ticker}: минимум (${a.minWeight}%) > максимума (${a.maxWeight}%)`;
        }
        if (totalMin > 100)
            return t('dash.minSharesExceed').replace('{val}', totalMin.toFixed(1));
    }

    return null;
}


/**
 * Проверяет совместимость выбранных дат с доступными данными каждой акции.
 * Запрашивает /api/stocks/date-range — возвращает first_date/last_date для тикеров.
 * @returns {string|null} HTML-сообщение об ошибке или null если всё в порядке.
 */
async function validateDates() {
    const startVal = document.getElementById('startDate')?.value;
    const endVal   = document.getElementById('endDate')?.value;
    if (!startVal && !endVal) return null;

    const tickers = DashboardState.assets.map(a => a.ticker);
    if (!tickers.length) return null;

    let ranges;
    try {
        const resp = await fetch(`/api/stocks/date-range?tickers=${tickers.join(',')}`);
        if (!resp.ok) return null;
        ranges = await resp.json();
    } catch (e) {
        return null;
    }

    const errors = [];

    for (const info of ranges) {
        if (!info.first_date) continue;

        const ticker    = info.ticker;
        const firstDate = info.first_date;
        const lastDate  = info.last_date;
        const firstYear = firstDate.slice(0, 4);
        const startYear = startVal ? startVal.slice(0, 4) : null;

        if (startVal && startVal < firstDate) {
            errors.push({
                ticker,
                msg: t('dash.dataOnlyFrom').replace('{first}', `<strong>${firstYear}</strong>`) + ' ' +
                     t('dash.dataOnlyFrom').replace('{first}', startYear),
                fix: t('dash.fixStart').replace('{year}', firstYear).replace('{ticker}', ticker),
            });
        }

        if (startVal && lastDate && startVal > lastDate) {
            errors.push({
                ticker,
                msg: t('dash.noDataPeriod').replace('{last}', '') + ` <strong>${ticker}</strong>: ` +
                     `(доступно только до ${lastDate.slice(0, 7)}).`,
                fix: t('dash.fixEnd').replace('{ticker}', ticker),
            });
        }
    }

    if (!errors.length) return null;

    const blocks = errors.map(e => `
        <div style="
            background:rgba(224,92,92,0.07);
            border-left:3px solid #e05c5c;
            border-radius:0 8px 8px 0;
            padding:10px 14px;
            margin-bottom:8px;
        ">
            <div style="font-size:13px;line-height:1.6;">${e.msg}</div>
            <div style="font-size:11px;color:var(--text-muted);margin-top:4px;">💡 ${e.fix}</div>
        </div>`).join('');

    return `
        <div style="font-weight:700;font-size:14px;margin-bottom:10px;">
            ⛔ Выбранный период начинается раньше доступных данных
        </div>
        ${blocks}
        <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">
            Пожалуйста, измените период анализа или выберите другие акции.
        </div>`;
}


// ================================================================
// ОПТИМИЗАЦИЯ
// ================================================================

async function runOptimize() {
    // Шаг 1: синхронная валидация формы
    const err = validateForm();
    if (err) { showError(err); return; }

    // Шаг 2: проверка дат — только если включён чекбокс
    const dateCheckOn = document.getElementById('dateCheckToggle')?.checked ?? false;
    if (dateCheckOn) {
        const optimizeBtn = document.getElementById('optimizeBtn');
        if (optimizeBtn) {
            optimizeBtn.disabled    = true;
            optimizeBtn.textContent = '⏳ Проверка дат...';
        }
        try {
            const dateErr = await validateDates();
            if (dateErr) {
                showError(dateErr);
                return;
            }
        } catch (e) {
            console.warn('validateDates failed:', e);
        } finally {
            if (optimizeBtn) {
                optimizeBtn.disabled    = false;
                optimizeBtn.textContent = '🚀 Запуск алгоритма';
            }
        }
    }

    const loader  = document.getElementById('loader');
    const results = document.getElementById('results');
    if (loader)  loader.classList.add('active');
    if (results) results.style.display = 'none';

    try {
        const params = {
            budget:            999999999,  // бэкенд пересчитает по реальным ценам
            startDate:         document.getElementById('startDate').value    || null,
            endDate:           document.getElementById('endDate').value      || null,
            optimizationModel: document.getElementById('algorithm').value,
            riskFreeRate:      parseFloat(document.getElementById('riskFreeRate').value) / 100,
            calcPeriod:        document.getElementById('calcPeriod')?.value  || 'month',
            isManualWeights:   DashboardState.isManualWeights,
        };
        const level = AppState.get('knowledgeLevel') || 'beginner';
        const data  = await (typeof runOptimization !== "undefined" ? runOptimization(DashboardState.assets, params, level) : _dash_runOptimization(DashboardState.assets, params, level));

        DashboardState.lastResult = data;
        DashboardState.save();   // сохраняем для восстановления после навигации
        updateBudgetDisplay();   // из assetTable.js
        renderResults(data, level);

        // Fix: save to guest history if not logged in
        const isLoggedIn = typeof Auth !== 'undefined' && Auth.isLoggedIn();
        if (!isLoggedIn && window.GuestHistory) {
            const params = {
                budget:    parseFloat(document.getElementById('budgetDisplay')?.textContent?.replace(/[^0-9.]/g, '')) || null,
                startDate: document.getElementById('startDate')?.value || null,
                endDate:   document.getElementById('endDate')?.value   || null,
            };
            window.GuestHistory.add({
                tickers:              DashboardState.assets.map(a => a.ticker),
                model:                document.getElementById('algorithm')?.value || 'max_sharpe',
                best_portfolio:       data.best_portfolio || null,
                sharpe:               data.metrics?.sharpe_ratio ?? data.sharpe ?? null,
                expected_return:      data.metrics?.expected_return ?? data.expected_return ?? null,
                expected_volatility:  data.metrics?.expected_volatility ?? data.expected_volatility ?? null,
                budget:               params.budget,
                result_json:          data,
            });
        }

    } catch (err) {
        showError('Ошибка оптимизации: ' + err.message);
    } finally {
        if (loader) loader.classList.remove('active');
    }
}


// ================================================================
// РОУТЕР РЕНДЕРИНГА РЕЗУЛЬТАТОВ
// ================================================================

function renderResults(data, level) {
    const resultsEl = document.getElementById('results');
    if (!resultsEl) return;

    destroyAllCharts();
    resultsEl.innerHTML = '';

    if (level === 'professional') {
        renderProResults(data, resultsEl);       // в results.js
    } else {
        renderBeginnerResults(data, resultsEl);  // в results.js
    }

    resultsEl.style.display = 'block';
    resultsEl.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // П.8: запускаем AI-анализ после рендера
    _renderAIAnalysis(data, level, resultsEl);
}

// ── П.8: AI-анализ портфеля ───────────────────────────────────────────────────
async function _renderAIAnalysis(data, level, container) {
    // Блок-заглушка пока грузится
    const aiBlock = document.createElement('div');
    aiBlock.id = 'aiAnalysisBlock';
    aiBlock.className = 'card animate-in';
    aiBlock.style.cssText = 'margin-top:16px;animation-delay:.2s;';
    aiBlock.innerHTML = `
        <div class="card-header">
            <h2 class="card-title">🤖 Анализ портфеля</h2>
            <span class="badge" id="aiBadge">⏳ анализ...</span>
        </div>
        <div id="aiContent" style="padding:20px;color:var(--text-muted);font-style:italic;">
            Формируем текстовый анализ...
        </div>`;
    container.appendChild(aiBlock);

    try {
        // Собираем данные для запроса
        const best = (data.all_portfolios || []).find(p => p.name === data.best_portfolio) || {};
        const bm   = best.metrics || {};
        const inp  = data.input_portfolio?.metrics;

        const payload = {
            tickers:               data.stock_stats?.map(s => s.ticker) || [],
            best_portfolio:        data.best_portfolio || 'max_sharpe',
            sharpe:                data.sharpe_ratio,
            expected_return:       data.expected_return,
            expected_volatility:   data.expected_volatility,
            sortino:               data.metrics?.sortino_ratio,
            cvar_95:               data.metrics?.cvar_95,
            diversification_ratio: data.diversification_ratio,
            optimized_weights:     data.optimized_weights,
            input_sharpe:          inp?.sharpe,
            input_return:          inp?.return_pct,
            knowledge_level:       level,
        };

        const res = await (typeof apiRequest !== 'undefined' ? apiRequest('/api/explain','POST',payload) : _dash_request('/api/explain','POST',payload));
        _renderAIContent(res, level, aiBlock);

    } catch(err) {
        aiBlock.querySelector('#aiContent').innerHTML =
            `<span style="color:var(--text-muted);">Анализ временно недоступен.</span>`;
        console.warn('AI explain error:', err);
    }
}

function _renderAIContent(res, level, container) {
    const badge = container.querySelector('#aiBadge');
    if (badge) badge.textContent = '✅ готово';

    // Markdown-like: **bold** → <strong>
    function mdBold(s) {
        return s.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    }

    const recsHtml = (res.recommendations || []).map((r, i) => `
        <div class="ai-rec-item">
            <span class="ai-rec-num">${i + 1}</span>
            <span>${mdBold(r)}</span>
        </div>`).join('');

    container.querySelector('#aiContent').innerHTML = `
        <div class="ai-section">
            <div class="ai-section-label">📊 Оценка текущего портфеля</div>
            <p class="ai-text">${mdBold(res.assessment)}</p>
        </div>
        <div class="ai-section">
            <div class="ai-section-label">⚡ Результат оптимизации</div>
            <p class="ai-text">${mdBold(res.explanation)}</p>
        </div>
        <div class="ai-section">
            <div class="ai-section-label">💡 Рекомендации</div>
            <div class="ai-recs">${recsHtml}</div>
        </div>`;
}

function destroyAllCharts() {
    Object.values(DashboardState.charts).forEach(c => { if (c) c.destroy(); });
    DashboardState.charts = {};
}


// ================================================================
// ВСПОМОГАТЕЛЬНЫЕ ДЕЙСТВИЯ
// ================================================================

async function handleRefreshData() {
    const btn = document.getElementById('refreshDataBtn');
    if (!btn) return;
    btn.disabled    = true;
    btn.textContent = '⏳ Обновление...';
    try {
        await refreshMarket();
        const cs = document.getElementById('cacheStatus');
        if (cs) {
            cs.textContent = 'Cache: Updated';
            setTimeout(() => { cs.textContent = 'Cache: Ready'; }, 3000);
        }
        showToast(t('dash.dataRefreshed'), 'success');
    } catch (err) {
        showToast('Ошибка обновления: ' + err.message, 'error');
    } finally {
        btn.disabled    = false;
        btn.textContent = '🔄 Обновить данные';
    }
}


// ================================================================
// ВЫХОД — сохранение данных для авторизованных, очистка для гостей
// ================================================================

async function handleLogout() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.disabled = true;
        logoutBtn.innerHTML = '<span style="opacity:.6">⏳ Сохранение...</span>';
    }

    const isLoggedIn = typeof Auth !== 'undefined' && Auth.isLoggedIn();

    if (isLoggedIn) {
        // Сохраняем портфель + избранные + параметры в БД
        try {
            const assets    = DashboardState.assets.map(a => ({
                ticker:    a.ticker,
                quantity:  a.quantity  || null,
                minWeight: a.minWeight || null,
                maxWeight: a.maxWeight || null,
            }));
            const _favKey2 = (() => { const u = localStorage.getItem('auth_username'); return u ? `favorites_${u}` : 'favorites_guest'; })();
            const favorites = JSON.parse(localStorage.getItem(_favKey2) || '[]');
            const lastParams = {
                algorithm:    document.getElementById('algorithm')?.value    || null,
                riskFreeRate: parseFloat(document.getElementById('riskFreeRate')?.value) || null,
                horizon:      document.getElementById('endDate')?.value      || null,
                risk:         SurveyState.risk || null,
            };

            await (typeof apiRequest !== 'undefined' ? apiRequest('/api/user/save-all','POST',{assets,favorites,last_params:lastParams}) : _dash_request('/api/user/save-all','POST',{assets,favorites,last_params:lastParams}));
            showToast('✅ Данные сохранены', 'success');
            await new Promise(r => setTimeout(r, 900));
        } catch (e) {
            console.warn('save-all failed:', e);
        }

        // Очищаем Auth
        if (typeof Auth !== 'undefined') Auth.clear();
    }

    // Для всех (гость + авторизованный) — очищаем локальные данные
    const clearKeys = [
        'da_assets', 'da_result', 'da_manual',
        'aa_survey',
        // Удаляем избранные текущего пользователя
        `favorites_${localStorage.getItem('auth_username') || 'guest'}`,
    ];
    // Гость — очищаем всё включая настройки
    if (!isLoggedIn) {
        clearKeys.push('currency', 'language', 'knowledgeLevel');
        if (typeof AppState !== 'undefined') AppState.reset();
    }
    clearKeys.forEach(k => localStorage.removeItem(k));

    window.location.href = 'login.html';
}
