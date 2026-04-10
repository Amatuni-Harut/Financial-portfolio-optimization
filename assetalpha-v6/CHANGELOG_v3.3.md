# AssetAlpha v3.3.0 — Финальный релиз

## Сводка: v3.1.0 → v3.3.0

Объединены все изменения промптов 1–4.

---

## ✅ Промпт 1 — Очистка UI и навигации

### Языковой переключатель — единая точка
- Удалён `<div id="langSelectorMount">` из `sidebar-footer` на всех 6 страницах
- Удалён `<select id="languageSelect">` из формы `settings.html`
- `lang-selector.js` монтируется в `#headerLangSelector` (хедер страницы)
- Добавлен единый `.page-header` с `[🌐 lang] [🌙 theme]` на каждой странице

### Кнопка темы — стабильная
- Удалён `#darkModeToggle` из `settings.html`
- Удалён конфликтующий обработчик из `ui.js`
- `#themeToggle` обрабатывается ТОЛЬКО в `theme.js` — нет двойных срабатываний
- Видна в десктопной и мобильной версии через `.page-header`

**Изменённые файлы:** `index.html`, `settings.html`, `markets.html`, `history.html`,
`glossary.html`, `about.html`, `js/ui.js`, `js/lang-selector.js`, `js/settings.js`,
`css/style.css`

---

## ✅ Промпт 2 — Интерактивные метрики и модальные окна

### Все метрики в блоках «Оценка» и «Входной портфель» кликабельны

| Блок | Метрика | termId | Модал: формула |
|------|---------|--------|----------------|
| Оценка | Доходность | `return` | E[R] = (1/T)∑rₜ |
| Оценка | Риск | `volatility` | σ = √(1/(T-1)∑(rₜ−r̄)²) |
| Оценка | Sharpe | `sharpe` | S = (R−rf)/σ |
| Входной портфель | Доходность | `return` | ↑ |
| Входной портфель | Риск | `volatility` | ↑ |
| Входной портфель | Sharpe | `sharpe` | ↑ |
| Входной портфель | Окупаемость | `payback` | T = B/Π |
| Сравнение | Sharpe | `sharpe` | ↑ |

### KaTeX подключён в index.html
- Формулы рендерятся мгновенно без дополнительной загрузки
- `GlossaryModal._render()` выделен отдельно — гарантирует загрузку KaTeX перед показом
- Плавные CSS-анимации появления модала

**Изменённые файлы:** `js/results.js`, `js/glossary.js`, `index.html`, `css/style.css`,
`locales/ru.json`, `locales/en.json`, `locales/hy.json`

---

## ✅ Промпт 3 — Исправление багов локализации

### Имена команды (about.html)
Все поля локализованы через `data-i18n` на трёх языках:

| Ключ | RU | EN | HY |
|------|----|----|-----|
| `about.karapetName` | Карапет | Karapet | Կarapet |
| `about.arutiunName` | Арутюн | Harutyun | Harutyun |

### Смешанный язык в карточках метрик — устранён
Все 9 захардкоженных строк заменены через `t()`:

| Было | Стало |
|------|-------|
| `'Sharpe Ratio'` | `t('res.sharpeLabel')` |
| `'Sharpe'` | `t('res.sharpeLabel')` / `t('assess.cmp.sharpe')` |
| `['НИЗКАЯ','low']` | `[t('assess.ret.low'),'low']` |
| `['НИЗКИЙ','low']` | `[t('assess.risk.low'),'low']` |
| `'MAX'` / `'MIN'` | `t('assess.cov.pill.max/min')` |

### Символ армянского драма ֏ (U+058F)
- Ставится ПОСЛЕ числа: `12 500 ֏` (армянская конвенция)
- Форматирование через `toLocaleString('hy-AM')`
- Оборачивается в `<span font-family='Noto Sans Armenian'>` — рендерится везде

**Изменённые файлы:** `js/results.js`, `locales/ru.json`, `locales/en.json`, `locales/hy.json`

---

## ✅ Промпт 4 — Устранение утечки CSS

### history.html → style.css
Перенесены ~130 строк: `.history-table`, `.ticker-chip`, `.model-badge`,
`.history-detail-inner`, `.detail-metric`, `.hist-del-btn`, `.history-empty`

### glossary.html → style.css
Перенесены ~140 строк: `.glossary-search`, `.glossary-card`, `.glossary-term`,
`.glossary-formula-block`, `.glossary-tabs`, `.glossary-tab`, `.glossary-empty`

KaTeX-правила не дублировались — они уже присутствовали в `style.css`.

**Изменённые файлы:** `history.html`, `glossary.html`, `css/style.css`

---

## 📁 Полный список изменённых файлов

| Файл | Промпты |
|------|---------|
| `frontend/index.html` | П1, П2 |
| `frontend/settings.html` | П1 |
| `frontend/markets.html` | П1 |
| `frontend/history.html` | П1, П4 |
| `frontend/glossary.html` | П1, П4 |
| `frontend/about.html` | П1 |
| `frontend/css/style.css` | П1, П2, П4 |
| `frontend/js/ui.js` | П1 |
| `frontend/js/lang-selector.js` | П1 |
| `frontend/js/settings.js` | П1 |
| `frontend/js/theme.js` | без изменений |
| `frontend/js/results.js` | П2, П3 |
| `frontend/js/glossary.js` | П2 |
| `frontend/locales/ru.json` | П2, П3 |
| `frontend/locales/en.json` | П2, П3 |
| `frontend/locales/hy.json` | П2, П3 |
| `app/__version__.py` | П5 |
