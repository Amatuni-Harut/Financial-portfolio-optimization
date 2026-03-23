# AssetAlpha v2.0 — Portfolio Optimization Platform

Веб-платформа для количественного анализа и оптимизации инвестиционного портфеля. FastAPI backend + vanilla JS frontend. Поддержка языков: 🇷🇺 RU / 🇬🇧 EN / 🇦🇲 HY.

---

## Быстрый старт

```bash
# 1. Виртуальное окружение
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\Activate.ps1       # Windows

# 2. Зависимости
pip install -r requirements.txt

# 3. Конфигурация
cp .env.example .env
# Отредактируйте .env: заполните DB_URL и SECRET_KEY (обязательно)

# 4. Миграции БД
alembic upgrade head

# 5. Запуск
uvicorn main:app --reload --port 8000
```

Открыть: http://localhost:8000 | Swagger: http://localhost:8000/docs

---

## Переменные окружения

| Переменная | Обязательная | По умолчанию | Описание |
|------------|:---:|-------------|---------|
| `SECRET_KEY` | ✅ | — | JWT ключ, ≥32 символа. Генерация: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DB_URL` | ✅ | — | `postgresql://user:pass@host:5432/dbname` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | — | `60` | Время жизни JWT токена |
| `CORS_ORIGINS` | — | `http://localhost:8000` | Разрешённые origins |
| `CACHE_TTL_HOURS` | — | `4` | TTL кэша данных |
| `LOG_LEVEL` | — | `INFO` | DEBUG / INFO / WARNING / ERROR |
| `RATE_LIMIT_AUTH` | — | `5` | Макс. запросов к /login и /register в минуту с одного IP |

---

## Загрузка исторических данных

```bash
# Загрузить данные по умолчанию (5 тикеров)
python connect.py

# Или указать тикеры вручную — отредактируйте TICKERS_DEFAULT в connect.py
```

---

## Структура проекта

```
assetalpha/
├── .env.example              ← Шаблон конфигурации
├── requirements.txt          ← Зависимости Python
├── alembic.ini               ← Конфиг миграций
├── alembic/versions/         ← Миграции БД
├── main.py                   ← Точка входа FastAPI
├── config.py                 ← Настройки приложения
├── connect.py                ← ETL: загрузка котировок из yfinance в БД
├── app/
│   ├── database.py           ← SQLAlchemy engine
│   ├── models.py             ← Pydantic схемы
│   ├── constants.py          ← Константы
│   ├── routers/
│   │   ├── auth.py           ← Регистрация, вход, rate limiting
│   │   ├── optimize.py       ← Оптимизация портфеля (6 алгоритмов)
│   │   ├── markets.py        ← Рыночные данные и курсы валют
│   │   ├── assets.py         ← Поиск тикеров
│   │   ├── history.py        ← История оптимизаций
│   │   ├── explain.py        ← AI-анализ результатов
│   │   ├── user.py           ← Уровень и настройки пользователя
│   │   └── system.py         ← Health check
│   └── services/
│       ├── data_service.py   ← DB-first загрузка, thread-safe кэш
│       └── optimizer.py      ← Алгоритмы оптимизации
└── frontend/                 ← HTML/CSS/JS интерфейс
    ├── index.html            ← Главная (портфель)
    ├── markets.html          ← Скринер рынка
    ├── history.html          ← История оптимизаций
    ├── settings.html         ← Настройки
    ├── glossary.html         ← Словарь терминов
    ├── about.html            ← О проекте
    ├── login.html            ← Вход / регистрация
    ├── css/                  ← Стили
    └── js/
        ├── translations.js   ← i18n: RU / EN / HY
        ├── appState.js       ← Глобальное состояние
        ├── dashboard.js      ← Логика главной страницы
        ├── results.js        ← Рендеринг результатов оптимизации
        ├── glossary.js       ← Словарь с формулами
        ├── history.js        ← История сессий
        ├── market.js         ← Скринер рынка
        ├── charts.js         ← Chart.js визуализации
        ├── assetTable.js     ← Таблица активов
        ├── ui.js             ← Toast, confirm модалы
        ├── api.js            ← HTTP клиент
        └── login.js          ← Авторизация
```

---

## Алгоритмы оптимизации

| Алгоритм | Описание |
|----------|---------|
| Max Sharpe Ratio | Максимизация отношения доходность/риск (Марковиц) |
| Min Volatility | Минимизация дисперсии портфеля |
| Risk Parity | Равный вклад каждого актива в риск |
| Min CVaR | Минимизация среднего убытка в худших 5% сценариев |
| Monte Carlo | 10 000 случайных портфелей, лучший по Sharpe |
| Equal Weight | Равные веса (бенчмарк) |
