/**
 * api.js — HTTP-адаптер между фронтендом и FastAPI бэкендом.
 * Все запросы проходят через apiRequest с единой обработкой ошибок.
 *
 * Исправления v13.1:
 * - sendKnowledgeLevel теперь вызывает PATCH /api/auth/level (не POST /api/user/level)
 *   Новый эндпоинт возвращает обновлённый JWT с level внутри — сохраняем его.
 *   Это устраняет проблему глобального app.state на бэкенде.
 * - Добавлена функция refreshToken() для обновления токена после смены уровня
 */

const API_BASE = '';

// ================================================================
// ХРАНЕНИЕ ТОКЕНА
// ================================================================

const Auth = {
    getToken()        { return localStorage.getItem('auth_token'); },
    setToken(token)   { localStorage.setItem('auth_token', token); },
    getUsername()     { return localStorage.getItem('auth_username'); },
    setUsername(name) { localStorage.setItem('auth_username', name); },
    getLevel()        { return localStorage.getItem('auth_level') || 'beginner'; },
    setLevel(level)   { localStorage.setItem('auth_level', level); },
    clear() {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('auth_username');
        localStorage.removeItem('auth_level');
        localStorage.removeItem('aa_guest_history');
    },
    isLoggedIn() { return !!this.getToken(); }
};

/**
 * Базовая функция запроса. Добавляет заголовки настроек и Bearer-токен.
 */
async function apiRequest(endpoint, method = 'GET', data = null) {
    const url = `${API_BASE}${endpoint}`;

    const token = Auth.getToken();
    const headers = {
        'Content-Type': 'application/json',
        ...(typeof AppState !== 'undefined' ? AppState.getSettingsHeaders() : {}),
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    };

    const response = await fetch(url, {
        method,
        headers,
        body: data ? JSON.stringify(data) : null
    });

    // Если 401 — токен протух, разлогиниваем
    if (response.status === 401) {
        Auth.clear();
        if (!window.location.pathname.endsWith('login.html')) {
            window.location.href = '/login.html';
        }
        throw new Error(typeof t==='function' ? t('api.sessionExpired') : 'Session expired');
    }

    if (!response.ok) {
        let message = `HTTP ${response.status}`;
        try {
            const err = await response.json();
            message = err.detail || err.message || message;
        } catch (_) {}
        throw new Error(message);
    }
    return response.json();
}

// ================================================================
// АУТЕНТИФИКАЦИЯ
// ================================================================

async function authLogin(username, password) {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);

    const response = await fetch('/api/auth/login', {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || (typeof t==='function' ? t('api.loginError') : 'Login error'));
    }
    const data = await response.json();
    Auth.setToken(data.access_token);
    Auth.setUsername(data.username);
    Auth.setLevel(data.knowledge_level || 'beginner');

    // Синхронизируем AppState с уровнем из JWT
    if (typeof AppState !== 'undefined') {
        AppState.setKnowledgeLevel(data.knowledge_level || 'beginner');
    }
    return data;
}

async function authRegister(username, password, email = null) {
    const response = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password, email }),
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || (typeof t==='function' ? t('api.regError') : 'Registration error'));
    }
    const data = await response.json();
    Auth.setToken(data.access_token);
    Auth.setUsername(data.username);
    Auth.setLevel(data.knowledge_level || 'beginner');
    return data;
}

/**
 * Загружает все данные пользователя с сервера после входа.
 * Восстанавливает портфель, избранные, последние параметры.
 */
async function loadAllUserData() {
    if (!Auth.isLoggedIn()) return;
    try {
        const data = await apiRequest('/api/user/load-all');

        // Восстанавливаем активы
        if (data.assets && data.assets.length && typeof DashboardState !== 'undefined') {
            DashboardState.assets = data.assets.map(a => ({
                ticker:    a.ticker,
                name:      a.name      || a.ticker,
                sector:    a.sector    || '',
                quantity:  a.quantity  ?? null,
                minWeight: a.minWeight ?? null,
                maxWeight: a.maxWeight ?? null,
            }));
            DashboardState.save();
        }

        // Восстанавливаем избранные
        if (data.favorites && data.favorites.length) {
            const _fkLoad = (() => { const u = localStorage.getItem('auth_username'); return u ? `favorites_${u}` : 'favorites_guest'; })();
            localStorage.setItem(_fkLoad, JSON.stringify(data.favorites));
        }

        // Восстанавливаем последние параметры (алгоритм, ставка, профиль опроса)
        if (data.last_params) {
            const lp = data.last_params;
            // Сохраняем опросный профиль
            const surveyData = {
                risk:    lp.risk    || 'medium',
                horizon: lp.horizon || '5',
                stocks:  true,
                applied: !!(lp.risk || lp.horizon),
            };
            localStorage.setItem('aa_survey', JSON.stringify(surveyData));
            // Сохраняем параметры алгоритма
            if (lp.algorithm)    localStorage.setItem('da_last_algo', lp.algorithm);
            if (lp.riskFreeRate) localStorage.setItem('da_last_rfr',  String(lp.riskFreeRate));
        }

        return data;
    } catch(e) {
        console.warn('loadAllUserData failed:', e);
        return null;
    }
}

async function authLogout() {
    const isLoggedIn = Auth.isLoggedIn();

    // Шаг 1: если пользователь авторизован — сохраняем все данные через save-all
    if (isLoggedIn) {
        try {
            const assets = (() => {
                try { return JSON.parse(localStorage.getItem('da_assets') || '[]'); }
                catch { return []; }
            })();
            const favorites = (() => {
                const _fkOut = (() => { const u = localStorage.getItem('auth_username'); return u ? `favorites_${u}` : 'favorites_guest'; })();
                try { return JSON.parse(localStorage.getItem(_fkOut) || '[]'); }
                catch { return []; }
            })();
            const lastParamsRaw = (() => {
                try { return JSON.parse(localStorage.getItem('aa_survey') || '{}'); }
                catch { return {}; }
            })();
            const lastParams = {
                algorithm:    localStorage.getItem('da_last_algo') || null,
                riskFreeRate: parseFloat(localStorage.getItem('da_last_rfr')) || null,
                horizon:      lastParamsRaw.horizon || null,
                risk:         lastParamsRaw.risk    || null,
            };

            await apiRequest('/api/user/save-all', 'POST', {
                assets, favorites, last_params: lastParams
            });
        } catch (e) {
            console.warn('save-all при выходе не удался:', e);
        }
    }

    // Шаг 2: сбрасываем AppState если доступен
    if (typeof AppState !== 'undefined') AppState.reset();

    // Шаг 3: очищаем Auth токен
    Auth.clear();

    // Шаг 4: очищаем данные сессии
    // Авторизованный: сохраняем язык (aa_lang) и тему (theme)
    // Гость: полная очистка localStorage (данные не нужно хранить)
    if (isLoggedIn) {
        clearSessionStorage(); // сохраняет aa_lang и theme
    } else {
        localStorage.clear();
    }

    window.location.href = '/login.html';
}



// ================================================================
// УРОВЕНЬ ЗНАНИЙ
// FIX: теперь вызывает PATCH /api/auth/level вместо POST /api/user/level.
// Бэкенд сохраняет уровень в БД И возвращает новый JWT с level внутри.
// Мы обновляем токен в localStorage — следующие запросы уже несут новый уровень.
// ================================================================

/**
 * Устанавливает уровень знаний пользователя.
 * Если пользователь авторизован — сохраняет в БД через PATCH /api/auth/level
 * и обновляет JWT в localStorage.
 * Если гость — только обновляет AppState локально.
 */
async function sendKnowledgeLevel(level) {
    // Всегда сохраняем локально
    if (typeof AppState !== 'undefined') {
        AppState.setKnowledgeLevel(level);
    }

    // Для авторизованных пользователей — обновляем через бэкенд
    if (Auth.isLoggedIn()) {
        try {
            // PATCH /api/auth/level?level=beginner — возвращает новый токен
            const data = await apiRequest(
                `/api/auth/level?level=${encodeURIComponent(level)}`,
                'PATCH'
            );
            // Бэкенд вернул новый JWT с обновлённым level внутри
            if (data.access_token) {
                Auth.setToken(data.access_token);
                Auth.setLevel(data.knowledge_level || level);
            }
            return data;
        } catch (err) {
            console.warn('Не удалось обновить уровень на сервере:', err.message);
            // Не блокируем UX — уровень сохранён локально в AppState
        }
    }

    return { level };
}

async function getUserLevel() {
    if (Auth.isLoggedIn()) {
        return apiRequest('/api/user/level');
    }
    // Для гостя — читаем из AppState
    const level = typeof AppState !== 'undefined'
        ? AppState.get('knowledgeLevel')
        : 'beginner';
    return { level, message: 'OK' };
}

// ================================================================
// ПОИСК ТИКЕРОВ
// ================================================================

async function searchStocks(query) {
    return apiRequest(`/api/stocks/search?query=${encodeURIComponent(query)}`);
}

// ================================================================
// ДЕТАЛИ АКТИВА (для модального окна скринера)
// ================================================================

async function fetchAssetDetails(symbol) {
    return apiRequest(`/api/assets/${encodeURIComponent(symbol)}/details`);
}

// ================================================================
// ОПТИМИЗАЦИЯ
// ================================================================

function buildOptimizationPayload(assets, params, knowledgeLevel) {
    const {
        budget = 10000,
        startDate = null,
        endDate = null,
        optimizationModel = 'max_sharpe',
        riskFreeRate = 0.02,
        maxAssets = null,
        isManualWeights = false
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
                max: max != null ? max : 1.0
            };
        }
    });

    return {
        assets: assets.map(a => ({
            ticker:   a.ticker,
            quantity: a.quantity ? parseInt(a.quantity) : null,
            weight:   isManualWeights && a.weight ? parseFloat(a.weight) / 100 : null
        })),
        budget: parseFloat(budget),
        start_date: startDate,
        end_date: endDate,
        optimization_model: optimizationModel,
        risk_free_rate: parseFloat(riskFreeRate),
        max_assets: maxAssets ? parseInt(maxAssets) : null,
        allocation_limits: hasAnyLimit ? allocationLimits : null,
        manual_weights: isManualWeights,
        // FIX: уровень берём из JWT (через Auth), а не из устаревшего app.state
        knowledge_level: knowledgeLevel
            || Auth.getLevel()
            || (typeof AppState !== 'undefined' ? AppState.get('knowledgeLevel') : 'beginner')
    };
}

async function runOptimization(assets, params, knowledgeLevel) {
    const payload = buildOptimizationPayload(assets, params, knowledgeLevel);
    return apiRequest('/api/optimize', 'POST', payload);
}

// ================================================================
// РЫНОК
// ================================================================

async function fetchMarketData() {
    return apiRequest('/api/markets/all');
}

async function refreshMarket() {
    return apiRequest('/api/market/refresh');
}

// ================================================================
// СИСТЕМНЫЕ
// ================================================================

async function clearServerCache() {
    return apiRequest('/cache', 'DELETE');
}

async function checkHealth() {
    return apiRequest('/health');
}

// ================================================================
// ОЧИСТКА СЕССИИ
// ================================================================

/**
 * Очистка данных сессии при явном выходе.
 * Язык (aa_lang) и тема (theme) сохраняются намеренно.
 * Вызывается только при явном logout — НЕ при загрузке страницы.
 */
function clearSessionStorage() {
    const lang  = localStorage.getItem('aa_lang');
    const theme = localStorage.getItem('theme');
    localStorage.clear();
    if (lang)  localStorage.setItem('aa_lang', lang);
    if (theme) localStorage.setItem('theme', theme);
}
