/**
 * i18n-sync.js — Синхронизация языка с бэкендом. AssetAlpha v3.0
 *
 * Решает проблему «смешанных» языков:
 *   - Язык хранится в Cookie через /api/i18n/set-lang/{lang}
 *   - При загрузке страницы JS читает текущий язык из бэкенда (/api/i18n/lang)
 *   - applyTranslations() из translations.js вызывается только ПОСЛЕ синхронизации
 *
 * Порядок инициализации:
 *   1. Читаем язык из cookie (быстро, синхронно) — показываем страницу без мигания
 *   2. Подтверждаем язык у бэкенда (асинхронно)
 *   3. Если расхождение — синхронизируем и перерисовываем DOM
 *
 * Экспортирует:
 *   I18nSync.init()                → инициализация при загрузке страницы
 *   I18nSync.setLang(lang)         → переключение языка (сохраняет в Cookie через API)
 *   I18nSync.getLang()             → текущий язык
 *   I18nSync.updateSelector()      → синхронизирует все language-selector на странице
 */

const I18nSync = (() => {
    const SUPPORTED = ['ru', 'en', 'hy'];
    const DEFAULT   = 'ru';
    let _currentLang = DEFAULT;
    let _initialized = false;

    // ── Чтение cookie в JS (без httpOnly — сервер ставит httponly=false) ──────
    function _readCookie(name) {
        const match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
        return match ? decodeURIComponent(match[1]) : null;
    }

    // ── Определить язык локально (до запроса к API) ──────────────────────────
    function _detectLocal() {
        // 1. Cookie (выставляется сервером через I18nMiddleware)
        const cookie = _readCookie('aa_lang');
        if (cookie && SUPPORTED.includes(cookie)) return cookie;
        // 2. localStorage (легаси от v2.7)
        const ls = localStorage.getItem('aa_lang');
        if (ls && SUPPORTED.includes(ls)) return ls;
        return DEFAULT;
    }

    // ── Синхронизируем выбор языка с бэкендом ────────────────────────────────
    async function _syncWithBackend(lang) {
        try {
            await fetch(`/api/i18n/set-lang/${lang}`, { method: 'POST' });
            // Обновляем localStorage как резерв
            localStorage.setItem('aa_lang', lang);
        } catch (e) {
            console.warn('[i18n-sync] Не удалось синхронизировать язык с бэкендом:', e);
        }
    }

    // ── Обновить все language-selector на странице ────────────────────────────
    function _updateSelectors(lang) {
        // Кнопки типа <button data-lang="ru">
        document.querySelectorAll('[data-lang]').forEach(el => {
            el.classList.toggle('active', el.dataset.lang === lang);
        });
        // Выпадающие списки <select class="lang-select">
        document.querySelectorAll('.lang-select, #langSelect, #languageSelect').forEach(el => {
            if (el.tagName === 'SELECT') el.value = lang;
        });
        // Атрибут lang на <html>
        document.documentElement.setAttribute('lang', lang);
    }

    // ── Публичное API ─────────────────────────────────────────────────────────

    async function init() {
        if (_initialized) return;
        _initialized = true;

        // Быстрая инициализация из локального источника (без задержки рендера)
        _currentLang = _detectLocal();
        _updateSelectors(_currentLang);

        // Применяем переводы немедленно
        if (typeof applyTranslations === 'function') {
            await applyTranslations(_currentLang);
        }

        // Асинхронно проверяем язык у бэкенда
        try {
            const resp = await fetch('/api/i18n/lang');
            if (resp.ok) {
                const data = await resp.json();
                const backendLang = data.lang;
                // Если бэкенд знает другой язык — это значит пользователь
                // сменил язык в другой вкладке или через URL. Синхронизируем.
                if (backendLang !== _currentLang && SUPPORTED.includes(backendLang)) {
                    _currentLang = backendLang;
                    localStorage.setItem('aa_lang', backendLang);
                    _updateSelectors(backendLang);
                    if (typeof applyTranslations === 'function') {
                        await applyTranslations(backendLang);
                    }
                }
            }
        } catch (e) {
            // Бэкенд недоступен — работаем с локальным языком
        }

        // Вешаем обработчики на все кнопки языка на странице
        _bindSelectors();
    }

    async function setLang(lang) {
        if (!SUPPORTED.includes(lang)) return;
        if (lang === _currentLang) return;

        _currentLang = lang;
        localStorage.setItem('aa_lang', lang);
        _updateSelectors(lang);

        // Применяем переводы сразу
        if (typeof applyTranslations === 'function') {
            await applyTranslations(lang);
        }

        // Сохраняем на бэкенде (асинхронно, не блокируем UI)
        _syncWithBackend(lang);

        // Диспатчим событие для других модулей (например, history.js)
        document.dispatchEvent(new CustomEvent('aa:languageChanged', { detail: { lang } }));
    }

    function getLang() {
        return _currentLang;
    }

    // ── Привязка обработчиков ко всем кнопкам языка ───────────────────────────
    function _bindSelectors() {
        // Кнопки <button data-lang="hy">
        document.querySelectorAll('[data-lang]').forEach(btn => {
            // Избегаем двойной привязки
            if (btn.dataset.i18nBound) return;
            btn.dataset.i18nBound = '1';
            btn.addEventListener('click', () => setLang(btn.dataset.lang));
        });

        // Выпадающий список <select class="lang-select">
        document.querySelectorAll('.lang-select').forEach(sel => {
            if (sel.dataset.i18nBound) return;
            sel.dataset.i18nBound = '1';
            sel.addEventListener('change', () => setLang(sel.value));
        });
    }

    // ── Публичный метод для динамически добавленных элементов ─────────────────
    function updateSelector() {
        _updateSelectors(_currentLang);
        _bindSelectors();
    }

    return { init, setLang, getLang, updateSelector };
})();

// ── Автоинициализация при загрузке DOM ───────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => I18nSync.init());
