/**
 * lang-selector.js — Языковой переключатель для хедера страниц. AssetAlpha v3.2
 *
 * ИЗМЕНЕНИЯ v3.2:
 * - Монтируется в #headerLangSelector (хедер страницы), а не в #langSelectorMount (sidebar).
 * - Удалён из sidebar полностью — единственная точка переключения языка в приложении.
 * - Стили адаптированы под размещение в горизонтальном хедере.
 *
 * При выборе языка вызывает I18nSync.setLang() — язык сохраняется в Cookie
 * через бэкенд (/api/i18n/set-lang/{lang}) и применяется к DOM немедленно.
 */

(function () {
    const LANG_OPTIONS = [
        { code: 'ru', label: 'Русский',  flag: '🇷🇺' },
        { code: 'en', label: 'English',  flag: '🇬🇧' },
        { code: 'hy', label: 'Հայerен', flag: '🇦🇲' },
    ];

    // Вставка стилей (однократно на страницу)
    function _injectStyles() {
        if (document.getElementById('lang-selector-styles')) return;
        const style = document.createElement('style');
        style.id = 'lang-selector-styles';
        style.textContent = `
            /* ── Языковой переключатель в хедере ── */
            .header-lang-wrapper {
                position: relative;
                display: inline-flex;
            }
            .header-lang-btn {
                display: flex;
                align-items: center;
                gap: 6px;
                padding: 0 12px;
                /* Высота 38px — точно совпадает с .theme-toggle-btn */
                height: 38px;
                box-sizing: border-box;
                border-radius: 10px;
                border: 1px solid var(--border);
                background: var(--bg-card);
                color: var(--text-secondary);
                font-size: 13px;
                font-weight: 500;
                cursor: pointer;
                font-family: inherit;
                transition: background 0.18s, color 0.18s, border-color 0.18s;
                white-space: nowrap;
                /* Убираем браузерный padding у button */
                line-height: 1;
            }
            .header-lang-btn:hover {
                background: var(--bg-card-hover);
                color: var(--text-primary);
                border-color: var(--accent-dark);
            }
            .header-lang-btn .lang-flag { font-size: 16px; flex-shrink: 0; }
            .header-lang-btn .lang-code {
                font-family: 'DM Mono', monospace;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 0.05em;
                text-transform: uppercase;
            }
            .header-lang-btn .lang-chevron {
                font-size: 9px;
                color: var(--text-muted);
                transition: transform 0.2s;
            }
            .header-lang-wrapper.open .lang-chevron { transform: rotate(180deg); }

            /* Выпадающий список */
            .header-lang-dropdown {
                position: absolute;
                top: calc(100% + 6px);
                right: 0;
                min-width: 160px;
                background: var(--bg-card);
                border: 1px solid var(--border);
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0,0,0,0.4);
                overflow: hidden;
                display: none;
                z-index: 300;
            }
            .header-lang-wrapper.open .header-lang-dropdown { display: block; }

            .header-lang-option {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 10px 14px;
                cursor: pointer;
                font-size: 13px;
                font-family: inherit;
                color: var(--text-secondary);
                transition: background 0.15s, color 0.15s;
                background: transparent;
                border: none;
                width: 100%;
                text-align: left;
            }
            .header-lang-option:hover {
                background: var(--bg-card-hover);
                color: var(--text-primary);
            }
            .header-lang-option.active {
                color: var(--accent-light);
                font-weight: 600;
            }
            .header-lang-option .opt-flag { font-size: 16px; }
            .header-lang-option .opt-code {
                font-family: 'DM Mono', monospace;
                font-size: 11px;
                font-weight: 700;
                color: var(--text-muted);
                letter-spacing: 0.05em;
                margin-left: auto;
            }
        `;
        document.head.appendChild(style);
    }

    // Рендер компонента
    function _render(mount) {
        const currentLang = (typeof I18nSync !== 'undefined')
            ? I18nSync.getLang()
            : (localStorage.getItem('aa_lang') || 'ru');

        const current = LANG_OPTIONS.find(o => o.code === currentLang) || LANG_OPTIONS[0];

        mount.innerHTML = `
            <div class="header-lang-wrapper" id="headerLangWrapper">
                <button class="header-lang-btn" id="headerLangBtn" aria-haspopup="listbox">
                    <span class="lang-flag">${current.flag}</span>
                    <span class="lang-code">${current.code.toUpperCase()}</span>
                    <span class="lang-chevron">▼</span>
                </button>
                <div class="header-lang-dropdown" role="listbox">
                    ${LANG_OPTIONS.map(opt => `
                        <button class="header-lang-option ${opt.code === currentLang ? 'active' : ''}"
                                data-lang="${opt.code}" role="option"
                                aria-selected="${opt.code === currentLang}">
                            <span class="opt-flag">${opt.flag}</span>
                            <span>${opt.label}</span>
                            <span class="opt-code">${opt.code.toUpperCase()}</span>
                        </button>
                    `).join('')}
                </div>
            </div>
        `;

        const wrapper  = document.getElementById('headerLangWrapper');
        const btn      = document.getElementById('headerLangBtn');
        const dropdown = wrapper.querySelector('.header-lang-dropdown');

        // Открыть/закрыть dropdown
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            wrapper.classList.toggle('open');
        });

        // Закрыть при клике вне компонента
        document.addEventListener('click', () => wrapper.classList.remove('open'));

        // Выбор языка
        dropdown.querySelectorAll('.header-lang-option').forEach(opt => {
            opt.addEventListener('click', async (e) => {
                e.stopPropagation();
                const lang = opt.dataset.lang;
                wrapper.classList.remove('open');

                if (typeof I18nSync !== 'undefined') {
                    await I18nSync.setLang(lang);
                }

                // Перерисовываем кнопку с новым флагом
                _render(mount);
            });
        });

        // Обновляем при смене языка из другого источника (например, AppState)
        document.addEventListener('aa:languageChanged', () => {
            _render(mount);
        });
    }

    // Монтирование в #headerLangSelector
    function mount() {
        _injectStyles();
        const el = document.getElementById('headerLangSelector');
        if (el) {
            _render(el);
        } else {
            // Ждём появления элемента (если хедер рендерится позже)
            const observer = new MutationObserver(() => {
                const target = document.getElementById('headerLangSelector');
                if (target) {
                    observer.disconnect();
                    _render(target);
                }
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }
    }

    // Автомонтирование
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', mount);
    } else {
        mount();
    }

    window.LangSelector = { mount };
})();
