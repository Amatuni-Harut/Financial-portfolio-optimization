# AssetAlpha v4.0.0 — Релиз

## История версий: v3.1 → v4.0

---

## Промпт 1 — Очистка UI и навигации
- Единый языковой переключатель в хедере каждой страницы (`#headerLangSelector`)
- Удалён дублирующий `langSelectorMount` из sidebar на всех страницах
- Удалён `languageSelect` из формы настроек
- Удалён `darkModeToggle` из settings.html
- Кнопка темы (🌙/☀️) работает стабильно без конфликтов
- Добавлен `.page-header` с Flexbox на всех 6 страницах

## Промпт 2 — Интерактивные метрики и модальные окна (KaTeX)
- Все метрики кликабельны: Доходность, Риск, Sharpe, Окупаемость
- При клике открывается модал с LaTeX-формулой (KaTeX)
- KaTeX подключён в index.html; lazy-load для остальных страниц
- Плавные анимации модала (fadeIn + slideUp)

## Промпт 3 — Исправление локализации
- Имена команды (`karapetName`, `arutiunName`) во всех 3 языках
- Все pill-метки через `t()` — нет hardcoded RU/EN строк
- AMD ֏ после числа, `hy-AM` locale, fallback-шрифт для символа
- Новые i18n-ключи: `res.sharpeLabel`, `assess.cov.pill.*`, `metricModal.clickHint`

## Промпт 4 — Устранение утечки CSS
- `history.html` и `glossary.html`: убраны inline `<style>` блоки
- Все стили перенесены в `style.css`

## Промпт 5 — KaTeX формулы в «О проекте»
- Модель Марковица: `max (μᵀw − rf) / √(wᵀΣw)` → KaTeX
- Монте-Карло: `w ~ Dirichlet, N=10000` → KaTeX
- Ключевые метрики: `S = (Rp−rf)/σp` + Sortino → KaTeX

## Промпт 6 — Выравнивание хедера
- `page-header-actions`: gap 10px, оба элемента в одном flex-контейнере
- Кнопки lang и theme одинаковой высоты (38px, box-sizing: border-box)
- Мобильные: padding-top 74px под hamburger-кнопку
- Нормализован HTML всех 6 страниц

---
Версия: 4.0.0
