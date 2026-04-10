/**
 * appState.js — единое хранилище состояния приложения.
 * Используется на всех страницах. Загружается первым.
 *
 * Исправления v13.1:
 * - setKnowledgeLevel синхронизирует localStorage И Auth.level (если Auth доступен)
 * - getKnowledgeLevel берёт уровень из Auth.getLevel() приоритетно (там уровень из JWT)
 */
const AppState = {
    defaults: {
        knowledgeLevel: 'beginner',
        currency: 'usd',
        language: 'hy',   // stored under key 'aa_lang' in localStorage
        timezone: 'utc',
        dateFormat: 'ymd',
        compactMode: false,
        theme: 'dark'
    },

    get(key) {
        // Для knowledgeLevel — приоритет у Auth (JWT), потом localStorage
        if (key === 'knowledgeLevel') {
            if (typeof Auth !== 'undefined' && Auth.getLevel) {
                const authLevel = Auth.getLevel();
                if (authLevel) return authLevel;
            }
        }
        // 'language' хранится под ключом 'aa_lang' — единый ключ для всего проекта
        const storageKey = key === 'language' ? 'aa_lang' : key;
        const val = localStorage.getItem(storageKey);
        if (val === null) return this.defaults[key];
        if (val === 'true') return true;
        if (val === 'false') return false;
        return val;
    },

    set(key, value) {
        // 'language' хранится под ключом 'aa_lang' — единый ключ для всего проекта
        const storageKey = key === 'language' ? 'aa_lang' : key;
        localStorage.setItem(storageKey, String(value));
    },

    reset() {
        // Сбрасываем все состояния кроме языка и темы — они глобальные настройки устройства
        const preserve = ['aa_lang', 'theme'];
        Object.keys(this.defaults).forEach(key => {
            const storageKey = key === 'language' ? 'aa_lang' : key;
            if (!preserve.includes(storageKey)) localStorage.removeItem(storageKey);
        });
    },

    setKnowledgeLevel(level) {
        this.set('knowledgeLevel', level);
        // Синхронизируем с Auth если доступен
        if (typeof Auth !== 'undefined' && Auth.setLevel) {
            Auth.setLevel(level);
        }
    },

    getSettingsHeaders() {
        return {
            'X-Settings-Currency':   this.get('currency'),
            'X-Settings-Language':   this.get('language'),
            'X-Settings-Timezone':   this.get('timezone'),
            'X-Settings-DateFormat': this.get('dateFormat'),
            'X-Knowledge-Level':     this.get('knowledgeLevel'),
        };
    },

    applyCompactMode() {
        document.body.classList.toggle('compact', this.get('compactMode') === true);
    },

    applyLanguage(lang) {
        const target = lang || this.get('language') || 'hy';
        if (typeof applyTranslations === 'function') {
            // applyTranslations() now also updates html[lang] internally
            applyTranslations(target);
        } else {
            // fallback if translations.js not yet loaded
            document.documentElement.setAttribute('lang', target);
        }
    },

    /**
     * Форматирует ISO-дату или строку YYYY-MM-DD по текущему dateFormat.
     * Поддерживает форматы:
     *   'ymd'  → YYYY-MM-DD  (ISO, по умолчанию)
     *   'dmy'  → DD/MM/YYYY
     *   'mdy'  → MM/DD/YYYY
     *
     * withTime: если true и isoStr содержит время — добавляет HH:MM
     */
    formatDate(isoStr, withTime = false) {
        if (!isoStr) return '—';
        try {
            const d   = new Date(isoStr);
            if (isNaN(d.getTime())) return isoStr.slice(0, 10);
            const fmt = this.get('dateFormat') || 'ymd';
            const pad = n => String(n).padStart(2, '0');
            const YY  = d.getFullYear();
            const MM  = pad(d.getMonth() + 1);
            const DD  = pad(d.getDate());
            let datePart;
            if (fmt === 'dmy')      datePart = `${DD}/${MM}/${YY}`;
            else if (fmt === 'mdy') datePart = `${MM}/${DD}/${YY}`;
            else                    datePart = `${YY}-${MM}-${DD}`;

            if (withTime) {
                const hh = pad(d.getHours());
                const mi = pad(d.getMinutes());
                return `${datePart} ${hh}:${mi}`;
            }
            return datePart;
        } catch {
            return isoStr.slice(0, 10);
        }
    },

    /**
     * Перерисовывает все элементы с [data-date-iso] на странице.
     * Ставим этот атрибут на любой <span>/<td> где отображается дата —
     * при смене формата они обновятся автоматически.
     */
    applyDateFormat() {
        document.querySelectorAll('[data-date-iso]').forEach(el => {
            const iso      = el.dataset.dateIso;
            const withTime = el.dataset.dateTime === 'true';
            el.textContent = this.formatDate(iso, withTime);
        });
        // Перерисовываем историю если она открыта на этой странице
        if (typeof loadHistory === 'function') {
            loadHistory();
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    AppState.applyCompactMode();
    AppState.applyLanguage();
});

// ── v1.3: Survey profile helpers ─────────────────────────────────
AppState.setSurveyProfile = function(profile) {
    try { sessionStorage.setItem('aa_survey', JSON.stringify(profile)); } catch(e) {}
};
AppState.getSurveyProfile = function() {
    try {
        const s = sessionStorage.getItem('aa_survey');
        return s ? JSON.parse(s) : null;
    } catch(e) { return null; }
};
