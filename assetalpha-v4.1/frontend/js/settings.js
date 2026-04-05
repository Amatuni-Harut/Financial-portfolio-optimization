/**
 * settings.js — Логика страницы настроек.
 *
 * ИСПРАВЛЕНО (Задача Settings & Localization):
 * - Возвращён #languageSelect в форму настроек (class="lang-select").
 * - i18n-sync.js автоматически привязывает .lang-select к I18nSync.setLang().
 * - loadSettings() синхронизирует select с текущим языком из I18nSync.getLang().
 * - Сброс настроек восстанавливает язык через I18nSync.
 */
document.addEventListener('DOMContentLoaded', () => {
    const els = {
        currency:      document.getElementById('currencySelect'),
        language:      document.getElementById('languageSelect'),   // возвращён
        timezone:      document.getElementById('timezoneSelect'),
        dateFormat:    document.getElementById('dateFormatSelect'),
        compactToggle: document.getElementById('compactToggle'),
        saveBtn:       document.getElementById('saveSettingsBtn'),
        resetBtn:      document.getElementById('resetSettingsBtn'),
    };

    loadSettings();

    function loadSettings() {
        if (els.currency)   els.currency.value   = AppState.get('currency');
        if (els.timezone)   els.timezone.value   = AppState.get('timezone');
        if (els.dateFormat) els.dateFormat.value = AppState.get('dateFormat');
        if (els.compactToggle) els.compactToggle.classList.toggle('active', AppState.get('compactMode') === true);
        // Синхронизируем языковой select с текущим языком (I18nSync → select)
        if (els.language && typeof I18nSync !== 'undefined') {
            els.language.value = I18nSync.getLang();
        }
    }

    // Live-preview языка при изменении select — через I18nSync (сохраняет в cookie + backend)
    // (i18n-sync.js уже привязывает .lang-select автоматически через _bindSelectors,
    //  но дополнительно вызываем явно для надёжности)
    els.language?.addEventListener('change', () => {
        if (typeof I18nSync !== 'undefined') {
            I18nSync.setLang(els.language.value);
        }
    });

    // Live-preview формата дат — сразу обновляет все [data-date-iso] на странице
    els.dateFormat?.addEventListener('change', () => {
        AppState.set('dateFormat', els.dateFormat.value);
        AppState.applyDateFormat();
    });

    // Автосохранение валюты сразу при изменении — без кнопки Save
    els.currency?.addEventListener('change', () => {
        const cur = els.currency.value || 'usd';
        localStorage.setItem('currency', cur);
        AppState.set('currency', cur);
        if (typeof showToast === 'function') showToast(t('currency.changed').replace('{val}', cur.toUpperCase()), 'success');
    });

    // Сохранить
    els.saveBtn?.addEventListener('click', () => {
        AppState.set('currency',    els.currency?.value   || 'usd');
        AppState.set('timezone',    els.timezone?.value   || 'utc');
        AppState.set('dateFormat',  els.dateFormat?.value || 'ymd');
        AppState.set('compactMode', els.compactToggle?.classList.contains('active') ?? false);

        AppState.applyCompactMode();
        // Язык сохраняется через хедерный переключатель (lang-selector.js → I18nSync.setLang),
        // поэтому явный вызов AppState.applyLanguage() здесь не нужен.
        AppState.applyDateFormat();

        // Визуальный фидбек кнопки
        if (els.saveBtn) {
            const originalText = els.saveBtn.textContent;
            els.saveBtn.disabled = true;
            els.saveBtn.textContent = t('settings.saved');
            setTimeout(() => {
                els.saveBtn.disabled = false;
                els.saveBtn.textContent = originalText;
            }, 1500);
        }

        if (typeof showToast === 'function') {
            showToast(t('toast.settingsSaved'), 'success');
        }
    });

    // Сбросить
    els.resetBtn?.addEventListener('click', async () => {
        const confirmMsg = t('settings.confirmReset');
        const ok = typeof showConfirm === 'function'
            ? await showConfirm(confirmMsg)
            : confirm(confirmMsg);

        if (!ok) return;
        AppState.reset();
        loadSettings();
        AppState.applyCompactMode();
        // Сброс языка — восстанавливаем 'ru' и синхронизируем через I18nSync
        if (typeof I18nSync !== 'undefined') {
            await I18nSync.setLang('ru');
        } else {
            AppState.applyLanguage();
        }

        if (typeof showToast === 'function') {
            showToast(t('toast.settingsReset'), 'info');
        }
    });

    // Переключатель компактного режима
    els.compactToggle?.addEventListener('click', () => {
        els.compactToggle.classList.toggle('active');
    });
});
