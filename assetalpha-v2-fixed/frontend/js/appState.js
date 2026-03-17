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
        language: 'ru',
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
        const val = localStorage.getItem(key);
        if (val === null) return this.defaults[key];
        if (val === 'true') return true;
        if (val === 'false') return false;
        return val;
    },

    set(key, value) {
        localStorage.setItem(key, String(value));
    },

    reset() {
        Object.keys(this.defaults).forEach(key => localStorage.removeItem(key));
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
        const target = lang || this.get('language') || 'ru';
        if (typeof applyTranslations === 'function') {
            applyTranslations(target);
        }
        // Fix: use actual language code for the lang attribute, not just ru/en binary
        const langMap = { ru: 'ru', en: 'en', hy: 'hy' };
        document.documentElement.setAttribute('lang', langMap[target] || target);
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
