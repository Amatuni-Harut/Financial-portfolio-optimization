# AssetAlpha v4.1.0 — Changelog

## Сводка: v4.0 → v4.1

Исправлены три бага UI/UX и локализации по скриншотам.

---

## Баг 1 — Перекрытие иконок темы и языка на login.html (Скриншот 2)

**Причина:** `.login-top-controls` не имел `flex-direction:row`, а `.theme-toggle-btn`
отсутствовали `flex-shrink:0` и `line-height:1` — кнопка сдвигалась.

**Исправлено в `login.html` (inline CSS):**
- `flex-direction:row` + `gap:10px` на `.login-top-controls`
- `flex-shrink:0; line-height:1` на `.theme-toggle-btn`

---

## Баг 2 — Язык сбрасывается после логина (Скриншот 2 → 3)

**Причина:** `selectLevel()` в `login.js` делал редирект на `index.html`
без явного сохранения текущего языка.

**Исправлено в `login.js`:**
```js
// Перед setTimeout → redirect сохраняем язык явно
if (typeof I18nSync !== 'undefined') {
    localStorage.setItem('aa_lang', I18nSync.getLang());
}
```

---

## Баг 3 — Язык отсутствует в разделе Settings (Скриншот 1)

**Причина:** `languageSelect` был удалён в предыдущих промптах (очистка дублей).
Но пользователь ожидает увидеть языковой выбор в форме «Параметры отображения».

**Исправлено:**

**`settings.html`** — возвращён `<select id="languageSelect" class="form-select lang-select">`:
- `class="lang-select"` → `i18n-sync.js` автоматически привязывает
  изменения к `I18nSync.setLang()` через `_bindSelectors()`

**`settings.js`** — восстановлена полная логика языка:
- `els.language` снова в объекте `els`
- `loadSettings()` синхронизирует select с `I18nSync.getLang()`
- `change` listener явно вызывает `I18nSync.setLang()`
- `resetBtn` вызывает `I18nSync.setLang('ru')` при сбросе

---

## Изменённые файлы

| Файл | Изменение |
|------|-----------|
| `frontend/login.html` | CSS: flex-direction, flex-shrink, gap |
| `frontend/settings.html` | Возвращён `languageSelect` с `class="lang-select"` |
| `frontend/js/login.js` | Сохранение `aa_lang` перед редиректом |
| `frontend/js/settings.js` | Восстановлена языковая логика через I18nSync |
| `app/__version__.py` | `4.0.0` → `4.1.0` |
