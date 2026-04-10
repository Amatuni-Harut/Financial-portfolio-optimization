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
    dateWarnings:    {},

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

document.addEventListener('DOMContentLoaded', async () => {
    // Восстанавливаем состояние после навигации (настройки, скринер → обратно)
    DashboardState.load();

    initDates();
    initLevelToggle();
    applyKnowledgeLevel();
    bindEvents();

    // Ждём загрузки переводов прежде чем рисовать таблицу —
    // renderAssetList() использует t(), которая требует загруженный _cache.
    if (typeof ensureLanguage === 'function') {
        await ensureLanguage();
    }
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

}


// ================================================================
// АВТОМАТИЧЕСКАЯ ПРОВЕРКА ДАТ АКЦИЙ (показывается под каждой акцией)
// ================================================================

let _checkDateAbort = null;  // для отмены параллельных запросов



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
                .catch(() => showToast(typeof t==='function'?t('dash.localMode'):'Mode changed locally', 'info'));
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
        ? `<div class="search-section-header">⭐ ${typeof t==='function'?t('dash.favorites'):'Favorites'}</div>`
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
            return typeof t==='function'
                ? t('dash.maxSharesExceed').replace('{ticker}', a.ticker)
                : `${a.ticker}: maximum share count is 1000.`;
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
                return typeof t==='function'
                    ? t('dash.minMaxConflict').replace('{ticker}',a.ticker).replace('{min}',a.minWeight).replace('{max}',a.maxWeight)
                    : `${a.ticker}: min (${a.minWeight}%) > max (${a.maxWeight}%)`;
        }
        if (totalMin > 100)
            return t('dash.minSharesExceed').replace('{val}', totalMin.toFixed(1));
    }

    return null;
}




// ================================================================
// ОПТИМИЗАЦИЯ
// ================================================================

async function runOptimize() {
    // Шаг 1: синхронная валидация формы
    const err = validateForm();
    if (err) { showError(err); return; }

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
        showError(t('dash.optimError').replace('{msg}', err.message));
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
    btn.textContent = t('dash.refreshing');
    try {
        await refreshMarket();
        showToast(t('dash.dataRefreshed'), 'success');
    } catch (err) {
        showToast(t('dash.refreshError').replace('{msg}', err.message), 'error');
    } finally {
        btn.disabled    = false;
        btn.textContent = t('dash.refreshData');
    }
}


// ================================================================
// ВЫХОД — сохранение данных для авторизованных, очистка для гостей
// ================================================================

async function handleLogout() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.disabled = true;
        logoutBtn.innerHTML = `<span style="opacity:.6">⏳ \${typeof t === 'function' ? t('common.saving') : 'Сохранение...'}</span>`;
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
            };

            await (typeof apiRequest !== 'undefined' ? apiRequest('/api/user/save-all','POST',{assets,favorites,last_params:lastParams}) : _dash_request('/api/user/save-all','POST',{assets,favorites,last_params:lastParams}));
            showToast(typeof t==='function'?'✅ '+t('toast.dataSaved'):'✅ Data saved', 'success');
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
        // Удаляем избранные текущего пользователя
        `favorites_${localStorage.getItem('auth_username') || 'guest'}`,
    ];
    // Гость — очищаем всё включая настройки и историю сессии
    if (!isLoggedIn) {
        clearKeys.push('currency', 'language', 'aa_lang', 'knowledgeLevel', 'aa_guest_history');
        if (typeof AppState !== 'undefined') AppState.reset();
    }
    clearKeys.forEach(k => localStorage.removeItem(k));

    window.location.href = 'login.html';
}
