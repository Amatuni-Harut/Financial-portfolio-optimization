# AssetAlpha v3.0 — Changelog

## Сводка изменений v2.7 → v3.0

Версия 3.0 — крупное обновление, исправляющее системные проблемы с i18n,
авторизацией, темой и формулами. Добавлена бэкенд-система языков,
гостевые серверные сессии и профессиональный рендеринг формул через KaTeX.

---

## 🆕 Новый функционал

### Блок 1 — Бэкенд-система языков (i18n)

**`app/middleware/i18n.py`** — новый I18nMiddleware
- Определяет язык запроса по приоритету: `?lang=` → Cookie `aa_lang` → `Accept-Language` → дефолт `ru`
- Кладёт `request.state.lang` — все роутеры могут читать язык
- Автоматически сохраняет Cookie на 365 дней при переключении через URL
- Поддержка кодов: `ru`, `en`, `hy` (+ алиасы `am`, `hyw`, `hye` для армянского)

**`app/routers/i18n_router.py`** — новые API-эндпоинты переводов
- `GET /api/i18n/translations` — возвращает плоский словарь всех переводов для текущего языка (JSON)
- `GET /api/i18n/lang` — текущий язык сессии (для JS-инициализации)
- `POST /api/i18n/set-lang/{lang}` — сохраняет выбор языка в Cookie (вызывается из JS)
- Переводы кэшируются в памяти через `@lru_cache` — файлы читаются один раз

**`frontend/js/i18n-sync.js`** — единый JS-модуль синхронизации языка
- Устраняет «смешивание» языков между страницами
- При загрузке: быстрое чтение из Cookie → асинхронная верификация у бэкенда
- `I18nSync.setLang(lang)` — переключение + сохранение на сервере через `/api/i18n/set-lang`
- `I18nSync.getLang()` — текущий язык (единый источник правды)
- Диспатчит событие `aa:languageChanged` для перерисовки зависимых компонентов

### Блок 2 — Гостевые сессии

**`app/routers/guest.py`** — новый роутер гостевых сессий
- `POST /api/guest/session` — создание/возобновление in-memory сессии
- `GET /api/guest/history` — история гостя (по cookie `aa_guest_sid`)
- `POST /api/guest/history` — добавить запись
- `DELETE /api/guest/history/{id}` — удалить запись
- `POST /api/guest/clear` — очистить историю + удалить cookie
- `GET /api/guest/stats` — статистика активных сессий (мониторинг)

Гарантии изоляции данных:
- Данные гостей хранятся **только в памяти** (не в PostgreSQL)
- При `POST /api/guest/clear` cookie удаляется, данные очищаются немедленно
- TTL сессии: 24 часа с lazy GC
- Лимит: 50 записей на сессию (старые удаляются автоматически)
- Данные зарегистрированных пользователей хранятся в PostgreSQL (history.py) — **без пересечений**

**`frontend/js/history.js`** — обновлён v3.0
- `GuestHistory` переключён с `localStorage` на `/api/guest/*`
- Все методы `GuestHistory` теперь `async` (используют `fetch`)
- Fallback на `localStorage` если бэкенд недоступен
- `GuestHistory.clear()` вызывает `POST /api/guest/clear` → cookie удаляется

### Блок 3 — Фронтенд и UI/UX

**`frontend/login.html`** — полная переработка
- Split-screen layout: левая панель (брендинг) + правая панель (форма)
- Декоративный radial-gradient фон с glow-эффектом
- Glassmorphism-карточки режимов (Новичок / Профессионал)
- Поля ввода с focus-ring через `box-shadow: 0 0 0 3px var(--accent-glow)`
- Адаптивный дизайн: левая панель скрывается на экранах < 860px
- Кнопка темы и языковой переключатель интегрированы в верхний угол
- Enter → submit на полях пароля

**`frontend/js/theme.js`** — новый модуль темы
- Единый модуль для ВСЕХ страниц (раньше тема работала только на login)
- `ThemeManager.init()` — привязывает все `.theme-toggle-btn` автоматически
- `ThemeManager.toggle()` — переключение + сохранение в `localStorage`
- Обновляет `aria-label` кнопок при переключении
- Слушает `aa:domUpdated` для динамически вставленных кнопок

**`frontend/js/lang-selector.js`** — выпадающий список языка для sidebar
- Монтируется в `<div id="langSelectorMount">` на каждой странице
- Флаги: 🇷🇺 Русский / 🇬🇧 English / 🇦🇲 Հայerен
- При выборе вызывает `I18nSync.setLang()` → Cookie обновляется через API
- Обновляется при `aa:languageChanged`
- Dropdown открывается вверх (над кнопкой), закрывается при клике вне

**Добавлен `id="langSelectorMount"` в sidebar всех внутренних страниц:**
- `index.html`, `glossary.html`, `history.html`, `settings.html`

### Блок 4 — Математические формулы (KaTeX)

**KaTeX v0.16.9** подключён через cdnjs (вместо jsdelivr — надёжнее):
- `glossary.html` — `<link>` KaTeX CSS + `<script>` KaTeX JS добавлены в `<head>`
- `history.html` — KaTeX подключён для рендеринга формул в деталях записей
- `auto-render.min.js` — автоматический рендеринг `$...$` и `$$...$$` в тексте

`glossary.js` уже использовал KaTeX через динамическую загрузку — теперь
библиотека загружается синхронно из `<head>`, что устраняет мигание и
задержку рендеринга формул при первом открытии страницы.

Функция `renderHistoryFormulas(container)` в `history.html` рендерит
элементы `.formula-latex[data-latex="..."]` в раскрытых деталях записей.

---

## 🔧 Исправленные баги

| # | Файл | Проблема | Решение |
|---|------|----------|---------|
| B1 | `translations.js` + все страницы | Языки «смешивались» между страницами | `I18nSync` синхронизирует через Cookie + `/api/i18n/lang` |
| B2 | `history.js` | Гостевая история попадала в общую БД | `GuestHistory` переведён на `/api/guest/*` (in-memory) |
| B3 | Все страницы | Кнопка темы работала только на login.html | Единый `theme.js`, монтируется на всех страницах |
| B4 | `main.py` + все страницы | Нет выбора языка в интерфейсе (только на login) | `lang-selector.js` + `langSelectorMount` на всех страницах |
| B5 | `glossary.html` | KaTeX грузился из jsdelivr через динамический script | Перенесён в `<head>` через cdnjs |
| B6 | `history.html` | Формулы в деталях отображались как raw-текст | KaTeX подключён + `renderHistoryFormulas()` |

---

## 📁 Новые файлы

| Файл | Описание |
|------|----------|
| `app/middleware/__init__.py` | Пакет middleware |
| `app/middleware/i18n.py` | I18nMiddleware — бэкенд-определение языка |
| `app/routers/i18n_router.py` | API переводов (/api/i18n/*) |
| `app/routers/guest.py` | Гостевые сессии (/api/guest/*) |
| `frontend/js/i18n-sync.js` | JS-модуль синхронизации языка |
| `frontend/js/theme.js` | Единый модуль переключения темы |
| `frontend/js/lang-selector.js` | Выпадающий список языка для sidebar |

## 📝 Изменённые файлы

| Файл | Что изменено |
|------|-------------|
| `main.py` | +I18nMiddleware, +i18n_router, +guest router |
| `app/__version__.py` | `2.7.0` → `3.0.0` |
| `frontend/login.html` | Полная переработка UI |
| `frontend/index.html` | +langSelectorMount, +новые скрипты |
| `frontend/glossary.html` | +langSelectorMount, +KaTeX, +новые скрипты |
| `frontend/history.html` | +langSelectorMount, +KaTeX, +новые скрипты |
| `frontend/settings.html` | +langSelectorMount, +новые скрипты |
| `frontend/js/history.js` | GuestHistory → /api/guest/* |
| `frontend/locales/ru.json` | +6 новых ключей v3.0 |
| `frontend/locales/en.json` | +6 новых ключей v3.0 |
| `frontend/locales/hy.json` | +6 новых ключей v3.0 |

## Ключей переводов

| Файл | v2.7 | v3.0 |
|------|------|------|
| `ru.json` | 403 | 409 |
| `en.json` | 403 | 409 |
| `hy.json` | 426 | 432 |
