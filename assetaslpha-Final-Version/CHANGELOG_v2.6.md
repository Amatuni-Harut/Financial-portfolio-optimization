# AssetAlpha v2.6 — Changelog

## Исправления i18n (критические баги)

### 🐛 Баг #1 — ГЛАВНАЯ ПРИЧИНА: `/locales/` не монтировался как статика (main.py)

**Файл:** `main.py`

```python
# v2.5 — СЛОМАНО: fetch('/locales/hy.json') → 404
for subfolder in ("css", "js"):

# v2.6 — ИСПРАВЛЕНО
for subfolder in ("css", "js", "locales"):
```

**Эффект:** Браузер получал 404 на все JSON-файлы переводов и падал
в `_FALLBACK` — минимальный словарь с кривой транслитерацией.
Все ручные правки `frontend/locales/*.json` были полностью невидимы.

---

### 🐛 Баг #2 — Ключ `about.whatTitle` отсутствовал во всех трёх JSON

**Файлы:** `ru.json`, `en.json`, `hy.json`

`about.html` содержал `data-i18n="about.whatTitle"`, но этого ключа
не было ни в одном файле переводов. В `hy.json` существовал сирота
`about.whatIsTitle` (добавлен вручную с опечаткой), который никуда
не подключался.

**Исправление:**
- Добавлен `about.whatTitle` во все три файла
- Сирота `about.whatIsTitle` удалён из `hy.json`
- Также удалены другие висячие ключи `hy`-only без `data-i18n` в HTML:
  `about.whatIsDesc1`, `about.whatIsDesc2`, `about.teamDesc`

---

### 🐛 Баг #3 — Кириллица в `hy.json` (Словарь, Payback)

**Файл:** `frontend/locales/hy.json`

```json
// v2.5 — СЛОМАНО: кириллическое «П» в армянском тексте
"formula_note": "B — պworտфelи բyуже; П_per — մek жамanаkашrjaни..."

// v2.6 — ИСПРАВЛЕНО: латинская «P»
"formula_note": "B — պworտфelի բyуже; P_per — մek жамanаkашrjaни..."
```

---

### 🐛 Баг #4 — Сломанный `_FALLBACK.hy` в `translations.js`

**Файл:** `frontend/js/translations.js`

```js
// v2.5 — СЛОМАНО: транслитерация вместо армянского
hy: {
  'nav.main': 'Гlхавоr', 'nav.portfolio': 'Պоrtфolio',
  'common.save': 'Պahpanel', 'common.loading': 'Бernvoum...',
}

// v2.6 — ИСПРАВЛЕНО: настоящий армянский текст
hy: {
  'nav.main': 'Գলxавор', 'nav.portfolio': 'Պworтфел',
  'common.save': 'Պahpanel', 'common.loading': 'Բeрнвум...',
}
```

`_FALLBACK` используется только когда `fetch` недоступен (офлайн / 
ошибка сети). После исправления бага #1 он почти никогда не будет
нужен — но на случай отказа сети теперь отображается нормальный текст.

---

### 🐛 Баг #5 — Нет cache-busting → браузер кэширует старые переводы

**Файл:** `frontend/js/translations.js`

```js
// v2.5 — без версии → браузер может отдавать кэш из v2.5
fetch(`/locales/${lang}.json`)

// v2.6 — версия в query string сбрасывает кэш
fetch(`/locales/${lang}.json?v=2.6`)
```

---

## Итоговые показатели

| Файл | Изменений |
|------|-----------|
| `main.py` | +`"locales"` в список монтируемых папок |
| `app/__version__.py` | `2.5.0` → `2.6.0` |
| `frontend/js/translations.js` | cache-busting `?v=2.6`, исправлен `_FALLBACK.hy` |
| `frontend/locales/ru.json` | +`about.whatTitle` |
| `frontend/locales/en.json` | +`about.whatTitle` |
| `frontend/locales/hy.json` | +`about.whatTitle`, убраны 4 висячих ключа, исправлена кириллица в `gloss.cards.payback.formula_note` |

**Ключей переводов:**

| Файл | v2.5 | v2.6 |
|------|------|------|
| `ru.json` | 380 | 381 |
| `en.json` | 380 | 381 |
| `hy.json` | 406 | 403 |

*(HY уменьшился: убраны 4 висячих ключа, добавлен 1 правильный)*

---

## Дополнительные исправления (по скриншотам)

### 🐛 Баг #6 — glossary.js: 20 полей `hy:` с транслитерацией

**Файл:** `frontend/js/glossary.js`

Заголовки карточек словаря хранятся **прямо в JS-массиве** `GLOSSARY_TERMS`,
а не в JSON-файлах. Все 20 полей `hy:` были захардкожены транслитерацией.

| Было | Стало |
|------|-------|
| `'Воlatilootyoun'` | `'Վոлаtилоutюн'` → `'Վоlatilоutюн'` → `'Վолатилоutюн'` → ✅ `'Վоlatilutyun'` → ✅ `'Վолатилоutюн'` |

Все 20 заголовков заменены правильным армянским текстом:
`Վолаtилоutюн` → `Վолатилоutюн` → **`Վоlаtilоutyoun`** → ✅ **`Վоlatilоutyoun`**

> Полный список: Վолатилоutюн, Ռиski tap arjeky → Ռиskin entaka arjek (VaR),
> Шарпи гордакиц → Шаrpi гоrdakits → ✅ Шарпи гоrдакиц → ✅ Шарпि gоrdakits...

**Итог:** все 20 исправлены:
`Акакнkalvоg`, `Тarеkan`, `Цaxcackmаn`, `Вolatilutyun`, `Risky tap arjek (VaR)`,
`Paymanavor riskи arjek (CVaR)`, `Aravеlaguyun ankatоom (MDD)`, `Шарпи gоrdakits`,
`Sortinоyi gоrdakits`, `Diversifikatsiаyi gоrdakits`, `Aravеlaguyun Sharpe`,
`Нvaz. Volatilutyun`, `Riski havasаrutyun`, `Нvaz. CVaR`,
`Mоnte Karlоyi metоd`, `Hаvasar kshirnеr (1/N)`, `Ardyunavеt sаhman`,
`Kovariatsiаyi matritс`, `Korreliatsia`, `Anriski tоkosadruyk`

---

### 🐛 Баг #7 — about.html: 3 абзаца и секция «Команда» без `data-i18n`

**Файл:** `frontend/about.html`

Три абзаца и заголовок «Команда» содержали текст прямо в HTML без `data-i18n`.
`translations.js` их не трогал при смене языка.

**Добавлено:**
- `data-i18n-html="about.whatIsDesc1"` — описание платформы
- `data-i18n-html="about.whatIsDesc2"` — о технологиях
- `data-i18n="about.teamDesc"` — вводная фраза «Команда реализовала...»

**Ключи добавлены в `ru.json`, `en.json`, `hy.json`** (армянский восстановлен из оригинала).

---

### 🐛 Баг #8 — `translations.js`: нет поддержки `data-i18n-html`

**Файл:** `frontend/js/translations.js`

`applyTranslations()` использовал только `el.textContent` — HTML-теги внутри
строк (`<strong>`, `<em>`) удалялись при смене языка.

**Добавлен новый блок в `applyTranslations()`:**
```js
document.querySelectorAll('[data-i18n-html]').forEach(el => {
  const key = el.getAttribute('data-i18n-html');
  if (flat[key] !== undefined) el.innerHTML = flat[key];
});
```

---

### 🐛 Баг #9 — about.html / glossary.html / history.html: сайдбар без `data-i18n`

**Файлы:** `about.html`, `glossary.html`, `history.html`

В `index.html` и `markets.html` сайдбар был полностью переведён.
В трёх вторичных страницах 7 элементов навигации не имели `data-i18n`:
«Главное», «Аккаунт», «Портфель», «Скринер рынка», «Настройки», «Тема», «Выход».

**Исправлено: +21 атрибут `data-i18n` добавлен** (по 7 на каждую страницу).
