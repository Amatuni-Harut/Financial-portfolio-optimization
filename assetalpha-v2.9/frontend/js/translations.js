/**
 * translations.js — Система локализации AssetAlpha v2.5
 *
 * Источник правды: /locales/ru.json, /locales/en.json, /locales/hy.json
 * Редактируйте JSON-файлы — этот файл трогать не нужно.
 *
 * API (без изменений — обратно совместимо):
 *   t('nav.portfolio')               → строка
 *   applyTranslations('en')          → применяет язык к DOM
 *   AppState.applyLanguage('hy')     → через appState.js
 */

// ─── Внутреннее хранилище загруженных переводов ───────────────────────────
let _cache = {};          // { ru: {flat keys}, en: {...}, hy: {...} }
let _currentLang = 'hy';
let _loadPromises = {};   // deduplicate concurrent loads

// ─── Загрузка JSON-файла ─────────────────────────────────────────────────
async function _loadLocale(lang) {
  if (_cache[lang]) return _cache[lang];
  if (_loadPromises[lang]) return _loadPromises[lang];

  _loadPromises[lang] = fetch(`/locales/${lang}.json?v=2.6`)
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r.json();
    })
    .then(nested => {
      // Разворачиваем { nav: { main: "..." } } → { "nav.main": "..." }
      const flat = {};
      for (const [section, keys] of Object.entries(nested)) {
        if (typeof keys === 'object' && keys !== null) {
          for (const [key, val] of Object.entries(keys)) {
            flat[`${section}.${key}`] = val;
          }
        } else {
          flat[section] = keys;
        }
      }
      _cache[lang] = flat;
      return flat;
    })
    .catch(err => {
      console.warn(`[i18n] Не удалось загрузить /locales/${lang}.json — используется fallback.`, err);
      _cache[lang] = _FALLBACK[lang] || _FALLBACK['hy'] || _FALLBACK['ru'] || {};
      return _cache[lang];
    });

  return _loadPromises[lang];
}

// ─── Основная функция перевода ───────────────────────────────────────────
/**
 * t(key) — синхронный доступ к переводу.
 * Требует, чтобы язык был уже загружен (через ensureLanguage/applyTranslations).
 * Если перевод не найден — возвращает ключ.
 */
function t(key) {
  const flat = _cache[_currentLang] || _cache['hy'] || _cache['ru'] || {};
  return flat[key] !== undefined ? flat[key] : key;
}

// ─── Применение переводов к DOM ──────────────────────────────────────────
/**
 * applyTranslations(lang) — загружает JSON и обновляет все data-i18n элементы.
 * Возвращает Promise — дожидайтесь его перед рендером.
 */
async function applyTranslations(lang) {
  lang = lang || _currentLang;
  const flat = await _loadLocale(lang);
  _currentLang = lang;

  // Обновляем DOM — textContent (безопасно, без HTML-тегов)
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (flat[key] !== undefined) {
      el.textContent = flat[key];
    }
  });

  // Обновляем DOM — innerHTML (для строк с <strong>, <em> и т.д.)
  document.querySelectorAll('[data-i18n-html]').forEach(el => {
    const key = el.getAttribute('data-i18n-html');
    if (flat[key] !== undefined) {
      el.innerHTML = flat[key];
    }
  });

  // Обновляем placeholder-атрибуты
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    const key = el.getAttribute('data-i18n-placeholder');
    if (flat[key] !== undefined) {
      el.placeholder = flat[key];
    }
  });

  // Обновляем title-атрибуты
  document.querySelectorAll('[data-i18n-title]').forEach(el => {
    const key = el.getAttribute('data-i18n-title');
    if (flat[key] !== undefined) {
      el.title = flat[key];
    }
  });

  // Always keep html[lang] in sync with the active language
  document.documentElement.setAttribute('lang', lang);

  document.dispatchEvent(new CustomEvent('aa:languageChanged', { detail: { lang } }));
  return flat;
}

/**
 * ensureLanguage(lang) — гарантирует загрузку без обновления DOM.
 * Используется для предзагрузки.
 */
async function ensureLanguage(lang) {
  return _loadLocale(lang || _currentLang);
}

// ─── Инициализация при загрузке страницы ────────────────────────────────
(async function init() {
  const saved = localStorage.getItem('aa_lang') || 'hy';
  await applyTranslations(saved);
})();

// ─── Fallback (минимальный) — на случай если fetch недоступен ────────────
// Этот объект используется ТОЛЬКО если JSON-файл не загрузился.
// В нормальной работе он не нужен — не редактируйте его вручную.
const _FALLBACK = {
  ru: {
    'nav.main': 'Главное', 'nav.portfolio': 'Портфель', 'common.save': 'Сохранить',
    'common.loading': 'Загрузка...', 'common.error': 'Ошибка',
  },
  en: {
    'nav.main': 'Dashboard', 'nav.portfolio': 'Portfolio', 'common.save': 'Save',
    'common.loading': 'Loading...', 'common.error': 'Error',
  },
  hy: {
    'nav.main': 'Գլխավոր', 'nav.portfolio': 'Պորտֆել', 'common.save': 'Պահպանել',
    'common.loading': 'Բեռնվում է...', 'common.error': 'Սխալ',
  },
};
