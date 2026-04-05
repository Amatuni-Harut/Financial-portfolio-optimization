/**
 * ui.js — Общие UI-утилиты для всех страниц AssetAlpha.
 *
 * ИЗМЕНЕНИЯ v3.2 (Задача 1 — Очистка UI):
 * - Удалён блок darkModeToggle: элемент убран из settings.html,
 *   тема управляется только через #themeToggle в хедере + #themeSwitch в sidebar.
 * - Убрана функция syncDarkModeToggle (элемент больше не существует).
 * - _updateMobileThemeIcon удалён: иконки кнопок в хедере обновляет theme.js.
 * - #themeSwitch (sidebar CSS-toggle) теперь просто делегирует в ThemeManager.toggle().
 */
(function () {
    'use strict';

    /* -----------------------------------------------
       ТЕМА: тёмная / светлая
    ----------------------------------------------- */
    function initTheme() {
        const html = document.documentElement;

        // Синхронизирует aria-checked на CSS-toggle (#themeSwitch) с текущей темой
        function syncThemeSwitch() {
            const sw = document.getElementById('themeSwitch');
            if (!sw) return;
            const isLight = html.getAttribute('data-theme') === 'light';
            sw.setAttribute('aria-checked', String(isLight));
            sw.setAttribute('role', 'switch');
        }

        // CSS-toggle в sidebar (#themeSwitch) — полностью делегирует в ThemeManager.
        // #themeToggle (кнопка луна/солнце в хедере) — обрабатывается ТОЛЬКО в theme.js,
        // поэтому здесь его НЕ трогаем, чтобы избежать двойного срабатывания.
        const themeSwitch = document.getElementById('themeSwitch');
        if (themeSwitch) {
            themeSwitch.addEventListener('click', () => {
                if (typeof ThemeManager !== 'undefined') {
                    ThemeManager.toggle();
                } else {
                    // Запасной путь если theme.js не подключён
                    const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
                    html.setAttribute('data-theme', next);
                    localStorage.setItem('theme', next);
                }
                syncThemeSwitch();
            });
            syncThemeSwitch();
        }

        // УДАЛЁН: блок #darkModeToggle — элемент удалён из settings.html.
        // Тема на странице настроек теперь переключается через #themeToggle в хедере.

        // Мобильная кнопка темы через делегирование — работает даже при динамической вставке
        document.addEventListener('click', function (e) {
            const btn = e.target.closest('.mobile-theme-btn');
            if (!btn) return;
            if (typeof ThemeManager !== 'undefined') {
                ThemeManager.toggle();
            } else {
                const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
                html.setAttribute('data-theme', next);
                localStorage.setItem('theme', next);
            }
            syncThemeSwitch();
        });

        // Начальная синхронизация при загрузке страницы
        syncThemeSwitch();
    }

    /* -----------------------------------------------
       МОБИЛЬНОЕ МЕНЮ (sidebar)
    ----------------------------------------------- */
    function initMobileMenu() {
        const toggle  = document.getElementById('mobileMenuToggle');
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        if (!toggle || !sidebar || !overlay) return;

        const open  = () => {
            toggle.classList.add('active');
            sidebar.classList.add('active');
            overlay.classList.add('active');
            document.body.style.overflow = 'hidden';
        };
        const close = () => {
            toggle.classList.remove('active');
            sidebar.classList.remove('active');
            overlay.classList.remove('active');
            document.body.style.overflow = '';
        };
        const isOpen = () => sidebar.classList.contains('active');

        toggle.addEventListener('click',  () => isOpen() ? close() : open());
        overlay.addEventListener('click', close);

        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', () => {
                if (window.innerWidth <= 1024 && isOpen()) close();
            });
        });

        window.addEventListener('resize', () => {
            if (window.innerWidth > 1024 && isOpen()) close();
        });
    }

    /* -----------------------------------------------
       ФИЛЬТР-ВКЛАДКИ (markets.html)
    ----------------------------------------------- */
    function initFilterTabs() {
        document.querySelectorAll('.filter-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.filter-tab').forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
            });
        });
    }

    /* -----------------------------------------------
       ИНИЦИАЛИЗАЦИЯ
    ----------------------------------------------- */
    document.addEventListener('DOMContentLoaded', () => {
        initTheme();
        initMobileMenu();
        initFilterTabs();
    });
    // Перепривязываем themeSwitch если DOM был обновлён динамически
    document.addEventListener('aa:domUpdated', () => {
        const sw = document.getElementById('themeSwitch');
        if (sw && !sw.dataset.uiBound) {
            sw.dataset.uiBound = '1';
            sw.addEventListener('click', () => {
                if (typeof ThemeManager !== 'undefined') ThemeManager.toggle();
                const isLight = document.documentElement.getAttribute('data-theme') === 'light';
                sw.setAttribute('aria-checked', String(isLight));
            });
        }
    });

})();


/* ================================================================
   TOAST УВЕДОМЛЕНИЯ
   Единая точка для всего приложения
================================================================ */

/**
 * Показывает уведомление-тост в правом нижнем углу.
 * @param {string} message  - Текст сообщения
 * @param {'info'|'success'|'error'} type - Тип (влияет на иконку и цвет)
 */
function showToast(message, type = 'info') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const icons = { info: 'ℹ️', success: '✅', error: '❌' };

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<span style="margin-right:8px;">${icons[type] || ''}</span>${message}`;

    if (type === 'error') {
        toast.style.borderColor = 'var(--negative)';
        toast.style.color = 'var(--text-primary)';
    } else if (type === 'success') {
        toast.style.borderColor = 'var(--positive)';
    }

    document.body.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add('visible'));

    setTimeout(() => {
        toast.classList.remove('visible');
        setTimeout(() => toast.remove(), 320);
    }, 3000);
}


/* ================================================================
   VALIDATION MODAL
   Заменяет браузерный alert()
================================================================ */

/**
 * Показывает ошибку валидации в красивом модальном окне.
 * @param {string} message - Сообщение об ошибке
 */
function showError(message) {
    const overlay = document.createElement('div');
    overlay.className = 'v-modal-overlay';
    overlay.innerHTML = `
        <div class="v-modal" role="alertdialog" aria-modal="true" aria-labelledby="vModalTitle">
            <div class="v-modal-icon">⚠️</div>
            <div class="v-modal-title" id="vModalTitle">${typeof t === 'function' ? t('ui.checkData') : 'Check data'}</div>
            <div class="v-modal-msg">${message}</div>
            <button class="v-modal-btn" id="vModalOk">OK</button>
        </div>`;

    document.body.appendChild(overlay);

    const close = () => {
        overlay.style.opacity = '0';
        setTimeout(() => overlay.remove(), 200);
    };

    overlay.querySelector('#vModalOk').addEventListener('click', close);
    overlay.addEventListener('click', e => { if (e.target === overlay) close(); });
    document.addEventListener('keydown', function onKey(e) {
        if (e.key === 'Escape' || e.key === 'Enter') { close(); document.removeEventListener('keydown', onKey); }
    });

    setTimeout(() => overlay.querySelector('#vModalOk').focus(), 50);
}


/**
 * Показывает диалог подтверждения (заменяет confirm()).
 * @param {string} message - Текст вопроса
 * @returns {Promise<boolean>}
 */
function showConfirm(message) {
    return new Promise(resolve => {
        const overlay = document.createElement('div');
        overlay.className = 'v-modal-overlay';
        overlay.innerHTML = `
            <div class="v-modal" role="dialog" aria-modal="true">
                <div class="v-modal-icon">🤔</div>
                <div class="v-modal-msg">${message}</div>
                <div style="display:flex;gap:12px;">
                    <button class="v-modal-btn" id="vConfirmYes" style="flex:1;">${typeof t === 'function' ? t('ui.yes') : 'Yes'}</button>
                    <button class="v-modal-btn" id="vConfirmNo"
                        style="flex:1;background:transparent;border:1px solid var(--border);color:var(--text-secondary);">
                        Отмена
                    </button>
                </div>
            </div>`;

        document.body.appendChild(overlay);

        const close = (value) => {
            overlay.style.opacity = '0';
            setTimeout(() => overlay.remove(), 200);
            resolve(value);
        };

        overlay.querySelector('#vConfirmYes').addEventListener('click', () => close(true));
        overlay.querySelector('#vConfirmNo').addEventListener('click',  () => close(false));
        overlay.addEventListener('click', e => { if (e.target === overlay) close(false); });

        document.addEventListener('keydown', function onKey(e) {
            if (e.key === 'Escape') { close(false); document.removeEventListener('keydown', onKey); }
            if (e.key === 'Enter')  { close(true);  document.removeEventListener('keydown', onKey); }
        });
    });
}
