# AssetAlpha v2.5 — Changelog

## Что изменилось

### Архитектура i18n — внешние JSON-файлы

Все тексты перенесены из `translations.js` (JS-объект) во внешние JSON-файлы:

```
frontend/locales/
├── ru.json   ← 357 ключей, 28 разделов
├── en.json
└── hy.json
```

**Как редактировать переводы теперь:**
1. Откройте `frontend/locales/ru.json` (или en/hy) и измените нужный текст.
2. Перезагрузите страницу — браузер загрузит новый файл автоматически.

**Добавить новый ключ:**
```json
// В ru.json:
"errors": {
  "my_new_error": "Новое сообщение об ошибке"
}
```
```json
// В en.json:
"errors": {
  "my_new_error": "New error message"
}
```
```json
// В hy.json:
"errors": {
  "my_new_error": "..."
}
```
На фронтенде: `t('errors.my_new_error')`
На бэкенде: `msg('errors.my_new_error', lang)`

---

### Frontend — translations.js

`frontend/js/translations.js` теперь содержит только загрузчик (~130 строк вместо 1273).
Функции `t()`, `applyTranslations()`, `ensureLanguage()` — **API не изменился**, весь существующий код работает без изменений.

JSON грузится через `fetch('/locales/<lang>.json')` с кэшированием.

---

### Backend — app/i18n.py

`app/i18n.py` теперь читает те же JSON-файлы через `lru_cache`.
API **не изменился**: `msg(key, lang, **kwargs)` и `Depends(ui_lang)` работают как раньше.

Ключи API-ошибок переехали из захардкоженного словаря в раздел `api_errors` JSON-файлов:
```python
# Было: msg("quantity_required", lang, ticker="AAPL")
# Стало: msg("api_errors.quantity_required", lang, ticker="AAPL")
```

---

### Скрипты (scripts/)

| Скрипт | Назначение |
|--------|-----------|
| `json_to_excel.py` | JSON → Excel (для переводчика) |
| `translations_to_json.py` | Excel/CSV → JSON (импорт правок) |

**Рабочий цикл:**
```bash
# 1. Выгрузить все переводы в Excel
python scripts/json_to_excel.py

# 2. Отредактировать translations.xlsx
# 3. Импортировать обратно
python scripts/translations_to_json.py translations.xlsx
```

---

### Структура JSON-ключей

Ключи организованы по разделам (первая часть до точки = раздел):

| Раздел | Описание |
|--------|----------|
| `nav` | Навигация |
| `common` | Общие элементы |
| `settings` | Страница настроек |
| `market` | Скринер рынка |
| `dashboard` | Главный экран |
| `errors` | Ошибки UI |
| `api_errors` | Ошибки бэкенда |
| `assess` | Оценка портфеля |
| `res` | Страница результатов |
| `gloss` | Глоссарий |
| `login` | Авторизация |
| `tbl` | Таблица активов |
| `instr` | Инструкции |
| ... | (всего 28 разделов) |
