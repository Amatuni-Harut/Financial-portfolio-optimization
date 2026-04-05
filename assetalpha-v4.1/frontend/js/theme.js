/**
 * theme.js — Единый модуль переключения тёмной/светлой темы. AssetAlpha v3.0
 *
 * Проблема v2.7: кнопка луна/солнце работала только на login.html,
 * на остальных страницах тема не переключалась или не сохранялась.
 *
 * Решение:
 *   - Единый модуль для ВСЕХ страниц
 *   - Тема сохраняется в localStorage['theme']
 *   - Инлайн-скрипт в <head> предотвращает FOUC (мигание при загрузке)
 *   - Все кнопки с id="themeToggle" или class="theme-toggle-btn" работают автоматически
 *
 * Использование: подключить ОДИН РАЗ в любом месте <body>.
 * Инлайн-скрипт в <head> должен быть:
 *   <script>(function(){document.documentElement.setAttribute('data-theme',
 *     localStorage.getItem('theme')||'dark');})()</script>
 */

const ThemeManager = (() => {
    // ── Применить тему к documentElement + синхронизировать все элементы ──────
    function _apply(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('theme', theme);

        // Обновляем aria-label кнопок луна/солнце (#themeToggle, .theme-toggle-btn)
        document.querySelectorAll('.theme-toggle-btn, #themeToggle').forEach(btn => {
            btn.setAttribute('aria-label', theme === 'dark' ? 'Светлая тема' : 'Тёмная тема');
            btn.setAttribute('title',      theme === 'dark' ? 'Светлая тема' : 'Тёмная тема');
        });

        // Синхронизируем CSS-toggle (#themeSwitch) в sidebar
        const sw = document.getElementById('themeSwitch');
        if (sw) sw.setAttribute('aria-checked', String(theme === 'light'));
    }

    // ── Переключить тему ──────────────────────────────────────────────────────
    function toggle() {
        const current = document.documentElement.getAttribute('data-theme') || 'dark';
        const next    = current === 'dark' ? 'light' : 'dark';
        _apply(next);
        return next;
    }

    // ── Получить текущую тему ─────────────────────────────────────────────────
    function getCurrent() {
        return document.documentElement.getAttribute('data-theme') || 'dark';
    }

    // ── Привязать обработчики ко всем кнопкам луна/солнце ────────────────────
    // Намеренно НЕ привязываем #themeSwitch (css-toggle) — им управляет ui.js
    function bindAll() {
        document.querySelectorAll('.theme-toggle-btn, #themeToggle').forEach(btn => {
            if (btn.dataset.themeBound) return; // избегаем двойной привязки
            btn.dataset.themeBound = '1';
            btn.addEventListener('click', toggle);
        });
    }

    // ── Инициализация ─────────────────────────────────────────────────────────
    function init() {
        bindAll();
        _apply(getCurrent()); // синхронизируем aria-атрибуты при загрузке
    }

    // Экспортируем _apply как публичный — используется в ui.js
    return { init, toggle, getCurrent, bindAll, _apply };
})();

// Автоинициализация при загрузке DOM
document.addEventListener('DOMContentLoaded', () => ThemeManager.init());
// Также привязываем после динамической вставки кнопок
document.addEventListener('aa:domUpdated', () => ThemeManager.bindAll());
