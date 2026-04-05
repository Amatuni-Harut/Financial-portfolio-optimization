# AssetAlpha v3.1 — Changelog

## Сводка изменений v3.0 → v3.1

Точечные исправления четырёх багов без изменения архитектуры и математики.

---

## 🔴 Исправленные баги

### Баг #1 — Тема и дублирующийся языковой переключатель

**Причина:** `theme.js` и `ui.js` оба вешали обработчик `click` на `#themeToggle`.
При нажатии кнопки луны тема переключалась дважды (light→dark→light) — net-zero эффект,
визуально ничего не происходило.

Дополнительно: `settings.html` показывал два языковых переключателя — sidebar dropdown
(от `lang-selector.js`) и форму `languageSelect`. Первый был лишним.

**Исправлено в `frontend/js/ui.js`:**
- Удалён дублирующий обработчик `#themeToggle` (его теперь обрабатывает только `theme.js`)
- `#themeSwitch` (CSS-toggle в sidebar) — делегирует через `ThemeManager._apply()`
- `#darkModeToggle` (settings) — также через `ThemeManager.toggle()`
- Добавлен делегированный обработчик для `.mobile-theme-btn` — тема работает в мобильном меню
- `syncThemeSwitch()` — синхронизирует `aria-checked` на CSS-toggle

**Исправлено в `frontend/js/theme.js`:**
- `_apply()` экспортирован публично — используется из `ui.js`
- Добавлена синхронизация `aria-checked` на `#themeSwitch` при смене темы

**Исправлено в `frontend/settings.html`:**
- Убран `<div id="langSelectorMount">` из sidebar (дубль рядом с `languageSelect` в форме)

---

### Баг #2 — Имена команды не локализовались

**Причина:** В `about.html` имена «Карапет» и «Арутюн» были захардкожены как raw-текст
без `data-i18n` атрибутов.

**Исправлено в `frontend/about.html`:**
```html
<!-- Было -->
<div style="...">Карапет</div>
<div style="...">Арутюн</div>

<!-- Стало -->
<div style="..." data-i18n="about.karapetName">Карапет</div>
<div style="..." data-i18n="about.arutiunName">Арутюн</div>
```

**Добавлены ключи в `frontend/locales/*.json`:**

| Ключ | RU | EN | HY |
|------|----|----|-----|
| `about.karapetName` | Карапет | Karapet | Կarapet |
| `about.arutiunName` | Арутюн | Harutyun | Harutyun |

---

### Баг #3 — Сырой CSS на страницах Глоссарий и История

**Причина:** При добавлении KaTeX-правил в v3.0 тег `</style>` был вставлен
преждевременно — сразу после KaTeX-правил, закрыв блок. Весь основной CSS страницы
(~130 строк) оказался вне тега `<style>` и рендерился как текст в начале контентной области.

**Исправлено в `frontend/glossary.html` и `frontend/history.html`:**
- Убран преждевременный `</style>` после KaTeX-правил
- KaTeX-правила влиты в единый `<style>` блок вместе с остальными стилями страницы

```html
<!-- Было (сломано) -->
<style>
  .katex { font-size: 1.1em !important; }
</style>                          ← закрылся слишком рано!
.glossary-search-wrap { ... }     ← этот CSS рендерился как текст

<!-- Стало (исправлено) -->
<style>
  .katex { font-size: 1.1em !important; }
  .glossary-search-wrap { ... }   ← всё внутри одного блока
</style>
```

---

### Баг #4 — Формулы в Глоссарии отображались как raw-текст

**Причина:** Следствие Бага #3. Поскольку `<style>` блок закрывался рано,
CSS-стили для `.glossary-card` и других элементов не применялись. Сам `glossary.js`
корректно проверяет `window.katex` (KaTeX загружается в `<head>` через cdnjs)
и вызывает `katex.renderToString()` — логика была верной.

**Исправлено:** автоматически вместе с Багом #3 — после объединения `<style>` блока
карточки глоссария рендерятся корректно и KaTeX отображает формулы в LaTeX-качестве.

---

## 📁 Изменённые файлы

| Файл | Изменение |
|------|-----------|
| `frontend/js/ui.js` | Убран дубль обработчика темы; добавлен `.mobile-theme-btn`; делегирование через ThemeManager |
| `frontend/js/theme.js` | `_apply()` экспортирован; синхронизация `#themeSwitch` aria |
| `frontend/settings.html` | Убран лишний `langSelectorMount` из sidebar |
| `frontend/about.html` | Имена команды получили `data-i18n` атрибуты |
| `frontend/glossary.html` | Исправлен преждевременный `</style>` |
| `frontend/history.html` | Исправлен преждевременный `</style>` |
| `frontend/locales/ru.json` | +`about.karapetName`, +`about.arutiunName` |
| `frontend/locales/en.json` | +`about.karapetName`, +`about.arutiunName` |
| `frontend/locales/hy.json` | +`about.karapetName`, +`about.arutiunName` |
| `app/__version__.py` | `3.0.0` → `3.1.0` |
