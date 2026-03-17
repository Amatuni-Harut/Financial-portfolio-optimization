/**
 * translations.js — Система локализации интерфейса AssetAlpha.
 * v9: реализован полноценный i18n через data-i18n атрибуты.
 *
 * Использование:
 *   <span data-i18n="nav.portfolio">Портфель</span>
 *   applyTranslations('en') — применит английский
 */

const TRANSLATIONS = {
    ru: {
        // Навигация
        "nav.main":        "Главное",
        "nav.account":     "Аккаунт",
        "nav.portfolio":   "Портфель",
        "nav.screener":    "Скринер рынка",
        "nav.history":     "История",
        "nav.reference":   "Справочник",
        "nav.glossary":    "Словарь",
        "nav.about":       "О проекте",
        "nav.settings":    "Настройки",
        "nav.theme":       "Тема",
        "nav.logout":      "Выход",

        // Общие
        "common.save":     "Сохранить",
        "common.reset":    "Сбросить",
        "common.loading":  "Загрузка...",
        "common.error":    "Ошибка",
        "common.search":   "Поиск...",

        // Настройки
        "settings.title":            "Настройки",
        "settings.subtitle":         "Параметры приложения и отображения",
        "settings.display":          "Параметры отображения",
        "settings.currency":         "Валюта",
        "settings.language":         "Язык интерфейса",
        "settings.timezone":         "Часовой пояс",
        "settings.dateFormat":       "Формат дат",
        "settings.darkMode":         "Тёмная тема",
        "settings.darkModeDesc":     "Переключить между тёмным и светлым режимом.",
        "settings.compactMode":      "Компактный режим",
        "settings.compactModeDesc":  "Плотные таблицы для работы с большим количеством тикеров.",
        "settings.saved":            "Настройки сохранены",
        "settings.reset":            "Настройки сброшены",
        "settings.confirmReset":     "Сбросить все настройки до значений по умолчанию?",

        // Скринер рынка
        "market.title":        "Скринер рынка",
        "market.subtitle":     "Цены и статистика по торгуемым инструментам",
        "market.search":       "Поиск по названию или тикеру...",
        "market.all":          "Все",
        "market.favorites":    "Избранное",
        "market.trending":     "Топ активы",
        "market.rank":         "#",
        "market.asset":        "Актив",
        "market.price":        "Цена",
        "market.change":       "Изм. (мес.)",
        "market.volume":       "Мар. кап.",
        "market.error":        "⚠️ Ошибка загрузки данных. Попробуйте позже.",
        "market.empty":        "Ничего не найдено",

        // Портфель (dashboard)
        "dashboard.title":        "Мой портфель",
        "dashboard.optimize":     "Оптимизировать",
        "dashboard.addAsset":     "Добавить актив",
        "dashboard.totalValue":   "Итоговая стоимость",
        "dashboard.monthReturn":  "Доходность/мес",
        "dashboard.risk":         "Риск",
        "dashboard.sharpe":       "Коэф. Шарпа",

        // Тосты

        // Секторы рынка
        "sector.all":               "🌐 Все сектора",
        "sector.technology":        "💻 Технологии",
        "sector.financial":         "🏦 Финансы",
        "sector.healthcare":        "🏥 Здравоохранение",
        "sector.consumerCyclical":  "🛒 Потреб. цикличные",
        "sector.consumerDefensive": "🛡️ Потреб. защитные",
        "sector.energy":            "⚡ Энергетика",
        "sector.industrials":       "🏭 Промышленность",
        "sector.communications":    "📡 Коммуникации",
        "sector.realEstate":        "🏢 Недвижимость",
        "sector.utilities":         "💡 Коммунальные",

        // Боковая панель рынка
        "market.topGainers": "Лидеры роста",
        "market.sectors":    "Секторы",

        // Модальное окно актива
        "modal.currentPrice":  "Текущая цена",
        "modal.change":        "Изменение (мес.)",
        "modal.maxPrice":      "Макс. цена (5 лет)",
        "modal.monthlyReturn": "Доходность/мес",
        "modal.risk":          "Риск (σ)",
        "modal.sharpe":        "Sharpe Ratio",

        // Результаты оптимизации
        "res.budget":       "Бюджет",
        "res.profit":       "Прибыль",
        "res.risk":         "Риск",
        "res.return":       "Доходность",
        "res.payback":      "Окупаемость",
        "res.ticker":       "Тикер",
        "res.shares":       "Кол-во акций",
        "res.weight":       "Доля",
        "res.portfolio":    "Портфель",
        "res.best":         "ЛУЧШИЙ",
        "res.noData":       "Нет данных",
        "res.corrMatrix":   "Матрица корреляций",
        "res.covMatrix":    "Матрица ковариаций",
        "res.covMatrixDesc":    "Ковариация показывает совместную изменчивость активов в абсолютных единицах. Используется оптимизатором для построения эффективной границы Марковица.",
        "res.inputPieTitle":    "Введённый портфель — распределение",
        "res.inputMetricsTitle":"Введённый портфель — метрики",
        "res.stockAnalysis":    "Анализ акций",
        "res.optimPortfolio":   "Оптимизированный портфель — метрики",
        "res.bestAlgoDesc":     "Алгоритм {name} выбран как лучший по соотношению доходности к риску.",
        "res.stockPrice":       "Цена акции ($)",
        "res.corrMatrixDesc": "Матрица корреляций показывает насколько активы двигаются синхронно. Значения близкие к +1 означают высокую корреляцию — такие пары не дают диверсификации. Идеально иметь низкие или отрицательные корреляции между активами.",

        // История
        "hist.title":          "История оптимизаций",
        "hist.refresh":        "🔄 Обновить",
        "hist.records":        "записей",
        "hist.recordsSession": "записей (сессия)",
        "hist.empty":          "История пуста — запустите первую оптимизацию",
        "hist.sessionNote":    "История сессии хранится локально.",
        "hist.sessionLocal":   "История сессии (локальная).",
        "hist.login":          "Войдите",
        "hist.loginNote":      "чтобы сохранять историю между сессиями.",
        "hist.persistNote":    "для постоянного хранения.",
        "hist.loadError":      "Ошибка загрузки",
        "hist.date":           "Дата",
        "hist.tickers":        "Тикеры",
        "hist.model":          "Модель",
        "hist.return":         "Доходность",
        "hist.volatility":     "Волатильность",
        "hist.loadingDetails": "Загрузка деталей...",
        "hist.annualReturn":   "Доходность (г)",
        "hist.bestModel":      "Лучшая модель",
        "hist.tickerCount":    "Тикеров",
        "hist.optimalWeights": "Оптимальные веса",
        "hist.confirmDelete":  "Удалить эту запись из истории?",
        "hist.deleted":        "Запись удалена",
        "hist.deleteError":    "Ошибка удаления",
        "hist.notFound":       "Запись не найдена",

        // Словарь
        "gloss.title":             "Словарь терминов",
        "gloss.searchPlaceholder": "Поиск термина... (Sharpe, волатильность, ...)",
        "gloss.notFound":          "Термин не найден",

        // О проекте
        "about.title":           "О проекте",
        "about.subtitle":        "AssetAlpha — платформа для количественного анализа и оптимизации инвестиционного портфеля",
        "about.version":         "⏳ версия...",
        "about.whatTitle":       "🎯 Что такое AssetAlpha",
        "about.algoTitle":       "⚙️ Алгоритмы оптимизации",
        "about.sourcesTitle":    "📡 Источники данных",
        "about.stackTitle":      "🛠 Технологический стек",
        "about.desc1":           "веб-терминал для построения и оптимизации инвестиционного портфеля на основе математических моделей. Система загружает исторические данные котировок, рассчитывает ковариационные матрицы и применяет численные методы оптимизации для поиска наилучшего распределения активов.",
        "about.desc2":           "В отличие от большинства финансовых приложений, AssetAlpha показывает реальную математику — не просто «диверсифицируй портфель», а конкретные веса, Sharpe Ratio, CVaR и другие метрики, на которых строятся решения профессиональных управляющих.",
        "about.algoMaxSharpe":   "Классический подход Марковица. Максимизирует отношение избыточной доходности к волатильности. Решается через SLSQP.",
        "about.algoMinVol":      "Минимизирует дисперсию портфеля. Аналитическое решение через обратную ковариационную матрицу. Идеален для консервативных стратегий.",
        "about.algoRiskParity":  "Выравнивает вклад каждого актива в общий риск портфеля. Активы с низкой волатильностью получают больший вес.",
        "about.algoMinCvar":     "Минимизирует средний убыток в худших 5% сценариев. Защита от хвостовых рисков — важно в кризисные периоды.",
        "about.algoMonteCarlo":  "Генерирует 10 000 случайных портфелей и выбирает лучший по Sharpe. Строит эффективную границу. Seed=42 для воспроизводимости.",
        "about.algoEqualWeight": "Наивная стратегия — поровну между всеми активами. Используется как бенчмарк для сравнения с оптимальными методами.",
        "about.srcYfinance":     "Исторические котировки акций (Yahoo Finance). Основной источник для загрузки и обновления цен.",
        "about.srcPostgres":     "Локальная БД — кэш исторических цен для быстрого запуска оптимизации без повторных запросов к API.",
        "about.srcCache":        "Thread-safe кэш с TTL 4 часа. Позволяет обслуживать одновременные запросы без нагрузки на БД.",
        "about.stackFastapi":    "Backend API + async",
        "about.stackPostgres":   "Хранение данных",
        "about.stackScipy":      "Математическая оптимизация",
        "about.stackPandas":     "Обработка временных рядов",
        "about.stackChartjs":    "Визуализация данных",
        "about.stackJwt":        "Аутентификация",
        "about.stackDocker":     "Контейнеризация",
        "about.stackAlembic":    "Миграции БД",

        // Результаты — новые ключи
        "res.inputLabel":         "Введённый",
        "res.inputBadge":         "ВВЕДЁН",
        "res.yourPortfolio":      "Ваш текущий портфель",
        "res.inputPortfolioDesc": "Вы ввели портфель из <strong>{n}</strong> активов{budget}. Ниже показано текущее распределение вашего капитала и ключевые метрики.",
        "res.for":                "на сумму",
        "res.inputMetricsOnly":   "Ниже показаны метрики вашего входного портфеля.",
        "res.stockAnalysisDesc":  "Сравните доходность, риск и Sharpe Ratio каждой акции. Чем выше Sharpe — тем лучше соотношение прибыльности к риску.",
        "res.keyMetrics":         "Вот ключевые показатели результата:",
        "res.bestFallback":       "лучший",
        "res.optPieTitle":        "Оптимизированный портфель — распределение",
        "res.pieChartDesc":       "Круговая диаграмма показывает итоговое распределение капитала. Идеальная диверсификация — когда ни один актив не занимает более 30–35%.",
        "res.compareTitle":       "Сравнение: введённый vs оптимизированный",
        "res.compareDesc":        "Ниже показано как ваш портфель соотносится с оптимизированным вариантом по ключевым метрикам. Лучшие значения выделены зелёным.",
        "res.reducesVol":         "снижает волатильность на <strong>{pct}%</strong>",
        "res.optimizes":          "оптимизирует ваш портфель",
        "res.optimizesRiskReturn":"оптимизирует соотношение риска и доходности",
        "res.summaryTitle":       "Итог и рекомендации",
        "res.conclusionBadge":    "ВЫВОД",
        "res.nextStep":           "<strong>Следующий шаг:</strong> Переключитесь в режим <em>Профессионал</em> чтобы сравнить все 6 алгоритмов и увидеть матрицу корреляций активов.",
        "res.allPieTitle":        "Распределение оптимизированных портфелей",
        "res.allPieDesc":         "Круговые диаграммы показывают итоговое распределение капитала для каждого алгоритма. Идеальная диверсификация — когда ни один актив не занимает более 30–35%.",
        "res.allCompareTitle":    "Сравнение портфелей по метрикам",
        "res.allCompareDesc":     "Ниже показано как ваш портфель соотносится со всеми оптимизированными вариантами по ключевым метрикам. Лучшие значения выделены зелёным.",
        "res.finalTableTitle":    "Итоговое сравнение всех портфелей",
        "res.finalTableDesc":     "Сравнительная таблица всех алгоритмов оптимизации. Лучшее значение Sharpe выделено зелёным — это портфель с максимальной доходностью на единицу риска.",
        "res.proRecommendations": "<strong>Рекомендации:</strong> Рассмотрите добавление защитных активов из секторов Utilities или Healthcare для дальнейшей диверсификации. Следите за корреляциями — при высоких значениях (>0.8) активы не дают реального снижения риска.",
        "res.aiAnalysis":         "AI АНАЛИЗ",

        // Dashboard — validation & warnings
        "dash.session":        "Сессия истекла",
        "dash.addMin2":        "Добавьте минимум 2 актива.",
        "dash.setShares":      "Укажите количество акций для <strong>{ticker}</strong> (> 0).",
        "dash.startBeforeEnd": "Дата начала должна быть раньше даты окончания.",
        "dash.endFuture":      "Дата окончания не может быть в будущем.",
        "dash.minSharesExceed":"Сумма минимальных долей ({val}%) превышает 100%.",
        "dash.dataFrom":       "Данные доступны с {first} по {last}",
        "dash.dataOnlyFrom":   "Данные доступны только с {first} года. Выбранная дата начала слишком ранняя.",
        "dash.noDataPeriod":   "Нет данных за выбранный период (данные только до {last}).",
        "dash.dataUntil":      "Конечная дата ({end}) выходит за пределы данных (есть только до {last}). Будут использованы данные до {last}.",
        "dash.fixStart":       "Измените дату начала на {year} или позже, либо уберите {ticker} из портфеля.",
        "dash.fixEnd":         "Измените конечную дату или уберите {ticker} из портфеля.",
        "dash.dataRefreshed":  "Данные обновлены",
        "dash.beginner":       "Базовые параметры",
        "dash.professional":   "Расширенные инструменты",
        "dash.searching":      "Ничего не найдено",
        "dash.inFavorites":    "В избранном",
        "dash.assetLabel":     "Акции",
        "dash.assetsLabel":    "Активы",
        "dash.checking":       "проверка данных...",
        "dash.applied":        "применён",
        "dash.sharpeGrew":     "Коэффициент Шарпа вырос с {from} до {to} — каждая единица риска теперь приносит больше дохода.",
        "dash.altPortfolio":   "Портфель {name} — альтернативная стратегия оптимизации.",
        "dash.defaultParams":  "Параметры по умолчанию",
        "dash.profile":        "Профиль: {risk} · {assets} · {horizon}",
        "dash.lowRisk":        "Низкий риск",
        "dash.mediumRisk":     "Средний риск",
        "dash.highRisk":       "Высокий риск",
        "dash.dateOff":        "Выключено",
        "dash.dateOn":         "Включено",
        "dash.preparing":      "Подготовка данных для {level}...",
        "dash.levelBeginner":  "новичка",
        "dash.levelPro":       "профессионала",

        // Asset table
        "tbl.clearConfirm":    "Очистить список активов?",
        "tbl.assetCount":      "Активов: {n}",
        "tbl.portValue":       "стоимость портфеля",
        "tbl.realValue":       "реальная стоимость портфеля",
        "tbl.calcByStocks":    "рассчитывается по акциям",
        "tbl.ticker":          "Тикер",
        "tbl.shares":          "Кол-во акций",
        "tbl.weightPct":       "Вес %",
        "tbl.delete":          "Удалить",
        "tbl.search":          "Поиск",
        "tbl.qty":             "шт.",

        // UI modal
        "ui.checkData":        "Проверьте данные",
        "ui.yes":              "Да",

        // API errors
        "api.sessionExpired":  "Сессия истекла. Войдите снова.",
        "api.loginError":      "Ошибка входа",
        "api.regError":        "Ошибка регистрации",

        // Login
        "login.registered":  "Аккаунт создан! Добро пожаловать, {user}",
        "login.welcome":      "Добро пожаловать, {user}!",
        "login.enterCreds":    "Введите логин и пароль",
        "login.enterUsername": "Введите логин",
        "login.passMin6":      "Пароль минимум 6 символов",
        "login.guestWelcome":  "Вы вошли как <strong>гость</strong>",

        // Charts
        "chart.input":         "Введённый",
        "chart.portfolios":    "Портфели",
        "chart.risk":          "Риск, %",
        "chart.return":        "Доходность, %",
        "chart.price":         "Цена",

        // Market
        "mkt.serverError":     "Некорректный ответ от сервера",
        "mkt.cacheEmpty":      "Данные не загружены. Возможно, кеш пуст.",
        "mkt.openGlossary":    "Открыть в словаре",
        "mkt.addFav":          "Добавить в избранное",
        "mkt.removeFav":       "Убрать из избранного",
        "toast.settingsSaved": "Настройки сохранены",
        "toast.settingsReset": "Настройки сброшены",

        // UI / переключатели
        "ui.mode":         "Режим",
        "ui.beginner":     "Новичок",
        "ui.professional": "Профессионал",
        "ui.basicParams":  "Базовые параметры",
        "ui.off":          "Выкл",
        "ui.on":           "Вкл",

        // Опрос
        "survey.title":      "Настройте параметры под себя",
        "survey.skip":       "Пропустить →",
        "survey.edit":       "изменить",
        "survey.hint":       "Заполните профиль — параметры оптимизации подберутся автоматически",
        "survey.riskLabel":  "Толерантность к риску",
        "survey.assetTypes": "Типы активов",
        "survey.horizon":    "Горизонт инвестиций",
        "survey.low":        "🟢 Низкая",
        "survey.medium":     "🟡 Средняя",
        "survey.high":       "🔴 Высокая",

        // Параметры модели
        "model.title":      "Параметры модели",
        "model.required":   "ОБЯЗАТЕЛЬНО",
        "model.startDate":  "Начальная дата",
        "model.endDate":    "Конечная дата",
        "model.riskFree":   "Безрисковая ставка (%)",
        "model.optimModel": "Модель оптимизации",
        "model.calcPeriod": "Период расчётов",
        "model.dateCheck":  "Проверка дат доступности акций",

        // Периоды
        "period.day":   "День",
        "period.month": "Месяц",
        "period.year":  "Год",

        // Алгоритмы
        "algo.maxSharpe":    "Максимальный Sharpe Ratio",
        "algo.minVol":       "Минимальная волатильность",
        "algo.equalWeight":  "Равные веса",
        "algo.allModels":    "Все модели (сравнение)",

        // Активы
        "assets.title":             "Активы портфеля",
        "assets.searchPlaceholder": "Поиск тикеров (например, AAPL, MSFT)...",

        // Действия
        "common.apply":     "Применить",
        "actions.run":      "🚀 Запуск алгоритма",
        "actions.refresh":  "🔄 Обновить данные",
    },

    en: {
        // Navigation
        "nav.main":        "Main",
        "nav.account":     "Account",
        "nav.portfolio":   "Portfolio",
        "nav.screener":    "Market Screener",
        "nav.history":     "History",
        "nav.reference":   "Reference",
        "nav.glossary":    "Glossary",
        "nav.about":       "About",
        "nav.settings":    "Settings",
        "nav.theme":       "Theme",
        "nav.logout":      "Logout",

        // Common
        "common.save":     "Save",
        "common.reset":    "Reset",
        "common.loading":  "Loading...",
        "common.error":    "Error",
        "common.search":   "Search...",

        // Settings
        "settings.title":            "Settings",
        "settings.subtitle":         "Application and display preferences",
        "settings.display":          "Display Options",
        "settings.currency":         "Currency",
        "settings.language":         "Interface Language",
        "settings.timezone":         "Timezone",
        "settings.dateFormat":       "Date Format",
        "settings.darkMode":         "Dark Theme",
        "settings.darkModeDesc":     "Toggle between dark and light mode.",
        "settings.compactMode":      "Compact Mode",
        "settings.compactModeDesc":  "Dense tables for working with many tickers.",
        "settings.saved":            "Settings saved",
        "settings.reset":            "Settings reset",
        "settings.confirmReset":     "Reset all settings to defaults?",

        // Market screener
        "market.title":        "Market Screener",
        "market.subtitle":     "Prices and statistics for tradeable instruments",
        "market.search":       "Search by name or ticker...",
        "market.all":          "All",
        "market.favorites":    "Favorites",
        "market.trending":     "Top Assets",
        "market.rank":         "#",
        "market.asset":        "Asset",
        "market.price":        "Price",
        "market.change":       "Change (mo.)",
        "market.volume":       "Mkt Cap",
        "market.error":        "⚠️ Failed to load data. Please try again.",
        "market.empty":        "Nothing found",

        // Dashboard
        "dashboard.title":        "My Portfolio",
        "dashboard.optimize":     "Optimize",
        "dashboard.addAsset":     "Add Asset",
        "dashboard.totalValue":   "Total Value",
        "dashboard.monthReturn":  "Monthly Return",
        "dashboard.risk":         "Risk",
        "dashboard.sharpe":       "Sharpe Ratio",

        // Toasts

        // Market sectors
        "sector.all":               "🌐 All Sectors",
        "sector.technology":        "💻 Technology",
        "sector.financial":         "🏦 Financials",
        "sector.healthcare":        "🏥 Healthcare",
        "sector.consumerCyclical":  "🛒 Consumer Cyclical",
        "sector.consumerDefensive": "🛡️ Consumer Defensive",
        "sector.energy":            "⚡ Energy",
        "sector.industrials":       "🏭 Industrials",
        "sector.communications":    "📡 Communications",
        "sector.realEstate":        "🏢 Real Estate",
        "sector.utilities":         "💡 Utilities",

        // Market sidebar
        "market.topGainers": "Top Gainers",
        "market.sectors":    "Sectors",

        // Asset modal
        "modal.currentPrice":  "Current Price",
        "modal.change":        "Change (mo.)",
        "modal.maxPrice":      "Max Price (5yr)",
        "modal.monthlyReturn": "Monthly Return",
        "modal.risk":          "Risk (σ)",
        "modal.sharpe":        "Sharpe Ratio",

        // Optimization results
        "res.budget":       "Budget",
        "res.profit":       "Profit",
        "res.risk":         "Risk",
        "res.return":       "Return",
        "res.payback":      "Payback",
        "res.ticker":       "Ticker",
        "res.shares":       "Shares",
        "res.weight":       "Weight",
        "res.portfolio":    "Portfolio",
        "res.best":         "BEST",
        "res.noData":       "No data",
        "res.corrMatrix":   "Correlation Matrix",
        "res.covMatrix":    "Covariance Matrix",
        "res.covMatrixDesc":    "Covariance shows the joint variability of assets in absolute units. Used by the optimizer to build the Markowitz efficient frontier.",
        "res.inputPieTitle":    "Input Portfolio — Distribution",
        "res.inputMetricsTitle":"Input Portfolio — Metrics",
        "res.stockAnalysis":    "Stock Analysis",
        "res.optimPortfolio":   "Optimized Portfolio — Metrics",
        "res.bestAlgoDesc":     "Algorithm {name} was selected as the best by return-to-risk ratio.",
        "res.stockPrice":       "Stock Price ($)",
        "res.corrMatrixDesc": "The correlation matrix shows how synchronously assets move. Values close to +1 indicate high correlation — such pairs don't provide diversification. Ideally keep low or negative correlations between assets.",

        // History
        "hist.title":          "Optimization History",
        "hist.refresh":        "🔄 Refresh",
        "hist.records":        "records",
        "hist.recordsSession": "records (session)",
        "hist.empty":          "History is empty — run your first optimization",
        "hist.sessionNote":    "Session history is stored locally.",
        "hist.sessionLocal":   "Session history (local).",
        "hist.login":          "Log in",
        "hist.loginNote":      "to save history across sessions.",
        "hist.persistNote":    "for permanent storage.",
        "hist.loadError":      "Load error",
        "hist.date":           "Date",
        "hist.tickers":        "Tickers",
        "hist.model":          "Model",
        "hist.return":         "Return",
        "hist.volatility":     "Volatility",
        "hist.loadingDetails": "Loading details...",
        "hist.annualReturn":   "Annual Return",
        "hist.bestModel":      "Best Model",
        "hist.tickerCount":    "Tickers",
        "hist.optimalWeights": "Optimal Weights",
        "hist.confirmDelete":  "Delete this history entry?",
        "hist.deleted":        "Entry deleted",
        "hist.deleteError":    "Delete error",
        "hist.notFound":       "Entry not found",

        // Glossary
        "gloss.title":             "Glossary",
        "gloss.searchPlaceholder": "Search term... (Sharpe, volatility, ...)",
        "gloss.notFound":          "Term not found",

        // About
        "about.title":           "About",
        "about.subtitle":        "AssetAlpha — a platform for quantitative portfolio analysis and optimization",
        "about.version":         "⏳ version...",
        "about.whatTitle":       "🎯 What is AssetAlpha",
        "about.algoTitle":       "⚙️ Optimization Algorithms",
        "about.sourcesTitle":    "📡 Data Sources",
        "about.stackTitle":      "🛠 Technology Stack",
        "about.desc1":           "a web terminal for building and optimizing investment portfolios using mathematical models. The system loads historical price data, calculates covariance matrices, and applies numerical optimization methods to find the optimal allocation.",
        "about.desc2":           "Unlike most financial apps, AssetAlpha shows real math — not just 'diversify your portfolio', but concrete weights, Sharpe Ratio, CVaR and other metrics that professional fund managers rely on.",
        "about.algoMaxSharpe":   "Classic Markowitz approach. Maximizes excess return to volatility ratio. Solved via SLSQP.",
        "about.algoMinVol":      "Minimizes portfolio variance. Analytical solution via inverse covariance matrix. Ideal for conservative strategies.",
        "about.algoRiskParity":  "Equalizes each asset's contribution to total portfolio risk. Low-volatility assets receive higher weights.",
        "about.algoMinCvar":     "Minimizes average loss in the worst 5% of scenarios. Protection against tail risks — critical in crisis periods.",
        "about.algoMonteCarlo":  "Generates 10,000 random portfolios and picks the best by Sharpe. Builds the efficient frontier. Seed=42 for reproducibility.",
        "about.algoEqualWeight": "Naive strategy — equal allocation across all assets. Used as a benchmark against optimized methods.",
        "about.srcYfinance":     "Historical stock quotes (Yahoo Finance). Primary source for loading and updating prices.",
        "about.srcPostgres":     "Local DB — cache of historical prices for fast optimization without repeated API calls.",
        "about.srcCache":        "Thread-safe cache with 4-hour TTL. Handles concurrent requests without DB load.",
        "about.stackFastapi":    "Backend API + async",
        "about.stackPostgres":   "Data storage",
        "about.stackScipy":      "Mathematical optimization",
        "about.stackPandas":     "Time series processing",
        "about.stackChartjs":    "Data visualization",
        "about.stackJwt":        "Authentication",
        "about.stackDocker":     "Containerization",
        "about.stackAlembic":    "DB migrations",

        // Results — new keys
        "res.inputLabel":         "Input",
        "res.inputBadge":         "INPUT",
        "res.yourPortfolio":      "Your Current Portfolio",
        "res.inputPortfolioDesc": "You entered a portfolio of <strong>{n}</strong> assets{budget}. Below is the current allocation and key metrics.",
        "res.for":                "worth",
        "res.inputMetricsOnly":   "Below are the metrics of your input portfolio.",
        "res.stockAnalysisDesc":  "Compare return, risk and Sharpe Ratio of each stock. The higher the Sharpe — the better the risk-adjusted return.",
        "res.keyMetrics":         "Here are the key result metrics:",
        "res.bestFallback":       "best",
        "res.optPieTitle":        "Optimized Portfolio — Allocation",
        "res.pieChartDesc":       "The pie chart shows the final capital allocation. Ideal diversification — when no single asset exceeds 30–35%.",
        "res.compareTitle":       "Comparison: input vs optimized",
        "res.compareDesc":        "Below is how your portfolio compares to the optimized version across key metrics. Best values highlighted in green.",
        "res.reducesVol":         "reduces volatility by <strong>{pct}%</strong>",
        "res.optimizes":          "optimizes your portfolio",
        "res.optimizesRiskReturn":"optimizes the risk-return tradeoff",
        "res.summaryTitle":       "Summary & Recommendations",
        "res.conclusionBadge":    "CONCLUSION",
        "res.nextStep":           "<strong>Next step:</strong> Switch to <em>Professional</em> mode to compare all 6 algorithms and see the asset correlation matrix.",
        "res.allPieTitle":        "Optimized Portfolio Allocations",
        "res.allPieDesc":         "Pie charts show the final capital allocation for each algorithm. Ideal diversification — when no single asset exceeds 30–35%.",
        "res.allCompareTitle":    "Portfolio Comparison by Metrics",
        "res.allCompareDesc":     "Below is how your portfolio compares to all optimized variants across key metrics. Best values highlighted in green.",
        "res.finalTableTitle":    "Final Comparison of All Portfolios",
        "res.finalTableDesc":     "Comparison table of all optimization algorithms. Best Sharpe highlighted in green — the portfolio with maximum return per unit of risk.",
        "res.proRecommendations": "<strong>Recommendations:</strong> Consider adding defensive assets from Utilities or Healthcare sectors for further diversification. Watch correlations — at high values (>0.8) assets don't provide real risk reduction.",
        "res.aiAnalysis":         "AI ANALYSIS",

        // Dashboard — validation & warnings
        "dash.session":        "Session expired",
        "dash.addMin2":        "Add at least 2 assets.",
        "dash.setShares":      "Enter share count for <strong>{ticker}</strong> (> 0).",
        "dash.startBeforeEnd": "Start date must be before end date.",
        "dash.endFuture":      "End date cannot be in the future.",
        "dash.minSharesExceed":"Sum of minimum weights ({val}%) exceeds 100%.",
        "dash.dataFrom":       "Data available from {first} to {last}",
        "dash.dataOnlyFrom":   "Data only available from {first}. Selected start date is too early.",
        "dash.noDataPeriod":   "No data for selected period (data only up to {last}).",
        "dash.dataUntil":      "End date ({end}) exceeds data range (only up to {last}). Data up to {last} will be used.",
        "dash.fixStart":       "Change start date to {year} or later, or remove {ticker} from portfolio.",
        "dash.fixEnd":         "Change end date or remove {ticker} from portfolio.",
        "dash.dataRefreshed":  "Data refreshed",
        "dash.beginner":       "Basic parameters",
        "dash.professional":   "Advanced tools",
        "dash.searching":      "Nothing found",
        "dash.inFavorites":    "In favorites",
        "dash.assetLabel":     "Stocks",
        "dash.assetsLabel":    "Assets",
        "dash.checking":       "checking data...",
        "dash.applied":        "applied",
        "dash.sharpeGrew":     "Sharpe Ratio grew from {from} to {to} — each unit of risk now generates more return.",
        "dash.altPortfolio":   "Portfolio {name} — alternative optimization strategy.",
        "dash.defaultParams":  "Default parameters",
        "dash.profile":        "Profile: {risk} · {assets} · {horizon}",
        "dash.lowRisk":        "Low risk",
        "dash.mediumRisk":     "Medium risk",
        "dash.highRisk":       "High risk",
        "dash.dateOff":        "Off",
        "dash.dateOn":         "On",
        "dash.preparing":      "Preparing data for {level}...",
        "dash.levelBeginner":  "beginner",
        "dash.levelPro":       "professional",

        // Asset table
        "tbl.clearConfirm":    "Clear asset list?",
        "tbl.assetCount":      "Assets: {n}",
        "tbl.portValue":       "portfolio value",
        "tbl.realValue":       "actual portfolio value",
        "tbl.calcByStocks":    "calculated from stocks",
        "tbl.ticker":          "Ticker",
        "tbl.shares":          "Shares",
        "tbl.weightPct":       "Weight %",
        "tbl.delete":          "Delete",
        "tbl.search":          "Search",
        "tbl.qty":             "qty",

        // UI modal
        "ui.checkData":        "Check your data",
        "ui.yes":              "Yes",

        // API errors
        "api.sessionExpired":  "Session expired. Please log in again.",
        "api.loginError":      "Login error",
        "api.regError":        "Registration error",

        // Login
        "login.registered":  "Account created! Welcome, {user}",
        "login.welcome":      "Welcome, {user}!",
        "login.enterCreds":    "Enter username and password",
        "login.enterUsername": "Enter username",
        "login.passMin6":      "Password must be at least 6 characters",
        "login.guestWelcome":  "You are logged in as <strong>guest</strong>",

        // Charts
        "chart.input":         "Input",
        "chart.portfolios":    "Portfolios",
        "chart.risk":          "Risk, %",
        "chart.return":        "Return, %",
        "chart.price":         "Price",

        // Market
        "mkt.serverError":     "Invalid server response",
        "mkt.cacheEmpty":      "Data not loaded. Cache may be empty.",
        "mkt.openGlossary":    "Open in glossary",
        "mkt.addFav":          "Add to favorites",
        "mkt.removeFav":       "Remove from favorites",
        "toast.settingsSaved": "Settings saved",
        "toast.settingsReset": "Settings reset",

        // UI / toggles
        "ui.mode":         "Mode",
        "ui.beginner":     "Beginner",
        "ui.professional": "Professional",
        "ui.basicParams":  "Basic parameters",
        "ui.off":          "Off",
        "ui.on":           "On",

        // Survey
        "survey.title":      "Customize your parameters",
        "survey.skip":       "Skip →",
        "survey.edit":       "edit",
        "survey.hint":       "Fill in your profile — optimization parameters will be set automatically",
        "survey.riskLabel":  "Risk tolerance",
        "survey.assetTypes": "Asset types",
        "survey.horizon":    "Investment horizon",
        "survey.low":        "🟢 Low",
        "survey.medium":     "🟡 Medium",
        "survey.high":       "🔴 High",

        // Model params
        "model.title":      "Model Parameters",
        "model.required":   "REQUIRED",
        "model.startDate":  "Start Date",
        "model.endDate":    "End Date",
        "model.riskFree":   "Risk-Free Rate (%)",
        "model.optimModel": "Optimization Model",
        "model.calcPeriod": "Calculation Period",
        "model.dateCheck":  "Check stock availability dates",

        // Periods
        "period.day":   "Day",
        "period.month": "Month",
        "period.year":  "Year",

        // Algorithms
        "algo.maxSharpe":   "Maximum Sharpe Ratio",
        "algo.minVol":      "Minimum Volatility",
        "algo.equalWeight": "Equal Weight",
        "algo.allModels":   "All Models (compare)",

        // Assets
        "assets.title":             "Portfolio Assets",
        "assets.searchPlaceholder": "Search tickers (e.g. AAPL, MSFT)...",

        // Actions
        "common.apply":    "Apply",
        "actions.run":     "🚀 Run Algorithm",
        "actions.refresh": "🔄 Refresh Data",
    },

    hy: {
        // Նավիgация
        "nav.main":        "Գլխավոր",
        "nav.account":     "Հաշիվ",
        "nav.portfolio":   "Պորտֆոլիո",
        "nav.screener":    "Շուկայի սկրիներ",
        "nav.history":     "Պատմություն",
        "nav.reference":   "Տեղեկատու",
        "nav.glossary":    "Բառարան",
        "nav.about":       "Ծրագրի մասին",
        "nav.settings":    "Կարգավորումներ",
        "nav.theme":       "Թեմա",
        "nav.logout":      "Դուրս գալ",

        // Ընդհանուր
        "common.save":     "Պահպանել",
        "common.reset":    "Վերականգնել",
        "common.loading":  "Բեռնվում է...",
        "common.error":    "Սխալ",
        "common.search":   "Որոնել...",

        // Կարգավորումներ
        "settings.title":            "Կարգավորումներ",
        "settings.subtitle":         "Հավելվածի և ցուցադրման կարգավորումներ",
        "settings.display":          "Ցուցադրման պարամետրեր",
        "settings.currency":         "Արժույթ",
        "settings.language":         "Ինտերֆեյսի լեզու",
        "settings.timezone":         "Ժամանակային գոտի",
        "settings.dateFormat":       "Ամսաթվի ձևաչափ",
        "settings.darkMode":         "Մուգ թեմա",
        "settings.darkModeDesc":     "Անցնել մուգ և բաց ռեժիմների միջև:",
        "settings.compactMode":      "Կոմպակտ ռեժիմ",
        "settings.compactModeDesc":  "Խիտ աղյուսակ շատ թիքերների համար:",
        "settings.saved":            "Կարգավորումները պահպանված են",
        "settings.reset":            "Կարգավորումները վերականգնված են",
        "settings.confirmReset":     "Վերականգնե՞լ բոլոր կարգավորումները:",

        // Շուկայի սկրիներ
        "market.title":        "Շուկայի սկրիներ",
        "market.subtitle":     "Գներ և վիճակագրություն",
        "market.search":       "Որոնել անունով կամ թիքերով...",
        "market.all":          "Բոլոր",
        "market.favorites":    "Ընտրյալներ",
        "market.trending":     "Լավագույն ակտիվներ",
        "market.rank":         "#",
        "market.asset":        "Ակտիվ",
        "market.price":        "Գին",
        "market.change":       "Փոփ. (ամս)",
        "market.volume":       "Շուկ. կապ.",
        "market.error":        "⚠️ Տվյալները չբեռնվեցին: Կրկնել:",
        "market.empty":        "Ոչինչ չի գտնվել",

        // Պորտֆոլիո
        "dashboard.title":        "Իմ պորտֆոլիոն",
        "dashboard.optimize":     "Օպտիմալացնել",
        "dashboard.addAsset":     "Ավելացնել ակտիվ",
        "dashboard.totalValue":   "Ընդհանուր արժեք",
        "dashboard.monthReturn":  "Ամսական եկամուտ",
        "dashboard.risk":         "Ռիսկ",
        "dashboard.sharpe":       "Շարպ գործակից",

        // Ծանուցումներ

        // Շուկայի հատվածներ
        "sector.all":               "🌐 Բոլոր հատվածները",
        "sector.technology":        "💻 Տեխնոլոգիա",
        "sector.financial":         "🏦 Ֆինանսներ",
        "sector.healthcare":        "🏥 Առողջապահություն",
        "sector.consumerCyclical":  "🛒 Ցիկլային սպառ.",
        "sector.consumerDefensive": "🛡️ Պաշտպան. սպառ.",
        "sector.energy":            "⚡ Էներգետիկա",
        "sector.industrials":       "🏭 Արդյունաբերություն",
        "sector.communications":    "📡 Հաղորդակցություն",
        "sector.realEstate":        "🏢 Անշարժ գույք",
        "sector.utilities":         "💡 Կոմունալ",

        // Կողային վահանակ
        "market.topGainers": "Աճի առաջատարներ",
        "market.sectors":    "Հատվածներ",

        // Ակտիվի մոդալ
        "modal.currentPrice":  "Ընթացիկ գին",
        "modal.change":        "Փոփոխություն (ամս.)",
        "modal.maxPrice":      "Մաքս. գին (5 տ.)",
        "modal.monthlyReturn": "Ամսական եկամտ.",
        "modal.risk":          "Ռիսկ (σ)",
        "modal.sharpe":        "Sharpe Ratio",

        // Օպտիմալացման արդյունքներ
        "res.budget":       "Բյուջե",
        "res.profit":       "Շահույթ",
        "res.risk":         "Ռիսկ",
        "res.return":       "Եկամտ.",
        "res.payback":      "Մարման ժամ.",
        "res.ticker":       "Թիքեր",
        "res.shares":       "Բաժնետոմս",
        "res.weight":       "Կշիռ",
        "res.portfolio":    "Պորտֆոլիո",
        "res.best":         "ԼԱՎԱԳՈՒՅՆ",
        "res.noData":       "Տվյալ չկա",
        "res.corrMatrix":   "Կոռելյացիայի մատրից",
        "res.covMatrix":    "Կովարիացիայի մատրից",
        "res.covMatrixDesc":    "Կովարիացիան ցույց է տալիս ակտիվների համատեղ փոփոխականությունը բացարձակ մեծություններով։ Օգտագործվում է Մարկովիցի արդյունավետ սահմանը կառուցելու համար։",
        "res.inputPieTitle":    "Մուտքային պորտֆոլիո — բաշխում",
        "res.inputMetricsTitle":"Մուտքային պորտֆոլիո — ցուցիչներ",
        "res.stockAnalysis":    "Բաժնետոմսերի վերլուծություն",
        "res.optimPortfolio":   "Օպտիմալացված պորտֆոլիո — ցուցիչներ",
        "res.bestAlgoDesc":     "{name} ալգորիթմն ընտրվել է որպես լավագույն՝ եկամտի/ռիսկի հարաբերակցությամբ։",
        "res.stockPrice":       "Բաժնետոմսի գին ($)",
        "res.corrMatrixDesc": "Կոռելյացիայի մատրիցը ցույց է տալիս ինչպես են ակտիվները շարժվում համաժամանակ։ +1-ին մոտ արժեքները բարձր կոռելյացիա են նշանակում։ Իդեալական է ունենալ ցածր կամ բացասական կոռելյացիաներ։",

        // Պատմություն
        "hist.title":          "Օպտիմալացման պատմություն",
        "hist.refresh":        "🔄 Թարմացնել",
        "hist.records":        "գրառում",
        "hist.recordsSession": "գրառում (սեսիա)",
        "hist.empty":          "Պատմությունը դատարկ է — գործարկեք առաջին օպտիմալացումը",
        "hist.sessionNote":    "Սեսիայի պատմությունը պահվում է տեղայնորեն:",
        "hist.sessionLocal":   "Սեսիայի պատմություն (տեղային).",
        "hist.login":          "Մուտք գործեք",
        "hist.loginNote":      "սեսիաների միջև պատմությունը պահելու համար:",
        "hist.persistNote":    "մշտական պահպանման համար:",
        "hist.loadError":      "Բեռնման սխալ",
        "hist.date":           "Ամսաթիվ",
        "hist.tickers":        "Թիքերներ",
        "hist.model":          "Մոդել",
        "hist.return":         "Եկամուտ",
        "hist.volatility":     "Վոլատիլ.",
        "hist.loadingDetails": "Բեռնվում են մանրամասները...",
        "hist.annualReturn":   "Տարեկ. եկամուտ",
        "hist.bestModel":      "Լավագույն մոդել",
        "hist.tickerCount":    "Թիքերներ",
        "hist.optimalWeights": "Օպտիմալ կշիռներ",
        "hist.confirmDelete":  "Ջնջե՞լ այս գրառումը պատմությունից:",
        "hist.deleted":        "Գրառումը ջնջված է",
        "hist.deleteError":    "Ջնջման սխալ",
        "hist.notFound":       "Գրառումը չի գտնվել",

        // Բառարան
        "gloss.title":             "Տերմինների բառարան",
        "gloss.searchPlaceholder": "Որոնել տերմին... (Sharpe, վոլատիլություն, ...)",
        "gloss.notFound":          "Տերմինը չի գտնվել",

        // Ծրագրի մասին
        "about.title":           "Ծրագրի մասին",
        "about.subtitle":        "AssetAlpha — ներդրումային պորտֆոլիոյի քանակական վերլուծության հարթակ",
        "about.version":         "⏳ տարբերակ...",
        "about.whatTitle":       "🎯 Ինչ է AssetAlpha-ն",
        "about.algoTitle":       "⚙️ Օպտիմալացման ալգորիթմներ",
        "about.sourcesTitle":    "📡 Տվյալների աղբյուրներ",
        "about.stackTitle":      "🛠 Տեխնոլոգիական փաթեթ",
        "about.desc1":           "վեբ-տերմինալ ներդրումային պորտֆոլիոն մաթեմատիկական մոդելների հիման վրա կառուցելու և օպտիմալացնելու համար:",
        "about.desc2":           "AssetAlpha-ն ցույց է տալիս իրական մաթեմատիկա — ոչ միայն «դիվերսիֆիկացրեք պորտֆոլիոն», այլ կոնկրետ կշիռներ, Sharpe Ratio, CVaR և այլ ցուցիչներ:",
        "about.algoMaxSharpe":   "Մարկովիցի դասական մոտեցում: Մաքսիմալացնում է ռիսկ/եկամտի հարաբերակցությունը: Լուծվում է SLSQP-ով:",
        "about.algoMinVol":      "Նվազագույնացնում է պորտֆոլիոյի դիսպերսիան: Կոնսերվատիվ ռազմավարությունների համար:",
        "about.algoRiskParity":  "Հավասարեցնում է յուրաքանչյուր ակտիվի ռիսկային ներդրումը: Ցածր վոլատիլ ակտիվները ստանում են ավելի բարձր կշիռ:",
        "about.algoMinCvar":     "Նվազագույնացնում է կորուստը վատագույն 5% սցենարներում: Կրիզիսային ժամանակաշրջաններում կարևոր է:",
        "about.algoMonteCarlo":  "Ստեղծում է 10,000 պատահական պորտֆոլիո և ընտրում լավագույնը ըստ Sharpe-ի: Seed=42:",
        "about.algoEqualWeight": "Բոլոր ակտիվների միջև հավասար բաշխում: Օգտագործվում է որպես բենչմարք:",
        "about.srcYfinance":     "Պատմական բաժնետոմսերի գներ (Yahoo Finance): Հիմնական աղբյուր:",
        "about.srcPostgres":     "Տեղային BD — պատմական գների քեշ արագ օպտիմալացման համար:",
        "about.srcCache":        "Thread-safe քեշ 4 ժամ TTL-ով:",
        "about.stackFastapi":    "Backend API + async",
        "about.stackPostgres":   "Տվյալների պահպանում",
        "about.stackScipy":      "Մաթ. օպտիմալացում",
        "about.stackPandas":     "Ժամ. շարքերի մշ.",
        "about.stackChartjs":    "Տվյալների վիզ.",
        "about.stackJwt":        "Նույնականացում",
        "about.stackDocker":     "Կոնտեյներացում",
        "about.stackAlembic":    "BD միգ.",

        // Արդյունքներ — նոր բանալիներ
        "res.inputLabel":         "Մուտքային",
        "res.inputBadge":         "ՄՈՒՏՔ",
        "res.yourPortfolio":      "Ձեր ընթացիկ պորտֆոլիոն",
        "res.inputPortfolioDesc": "Դուք մուտքագրեցիք <strong>{n}</strong> ակտիվ{budget}։",
        "res.for":                "գումարով",
        "res.inputMetricsOnly":   "Մուտքային պ-ի ցուցիչները:",
        "res.stockAnalysisDesc":  "Համ. եկ., ռ. և Sharpe յ. բ-ի:",
        "res.keyMetrics":         "Հիմն. ցուցիչները:",
        "res.bestFallback":       "լավ.",
        "res.optPieTitle":        "Օպտ. պ-ի բաշխ.",
        "res.pieChartDesc":       "Կ-ի բաշխ. դիագ.:",
        "res.compareTitle":       "Մուտք. vs Օպտ.",
        "res.compareDesc":        "Համ. ըստ հ. ց.:",
        "res.reducesVol":         "Նվ. վ-ը <strong>{pct}%</strong>",
        "res.optimizes":          "Օպտ. պ-ն",
        "res.optimizesRiskReturn":"Օպտ. ռ/ե հ.",
        "res.summaryTitle":       "Ամփ. և Առ.",
        "res.conclusionBadge":    "ԵԶRԱԿ.",
        "res.nextStep":           "<strong>Հ. քայ.:</strong> Անց. <em>Մ. ռ.</em>",
        "res.allPieTitle":        "Օպտ. բաշխ.",
        "res.allPieDesc":         "Բ. ալ. կ. բ.:",
        "res.allCompareTitle":    "Պ-ների համ.",
        "res.allCompareDesc":     "Բ. ից. հ.:",
        "res.finalTableTitle":    "Վ. համ. աղ.",
        "res.finalTableDesc":     "Բ. ալ. Sharpe կ. է:",
        "res.proRecommendations": "<strong>Առ.:</strong> Utilities կամ Healthcare ոլ. ակտ. ն.:",
        "res.aiAnalysis":         "AI ՎԵՐԼ.",

        // Վահանակ — վալ. և ն.
        "dash.session":        "Սեսիան ավարտվել է",
        "dash.addMin2":        "Ավ. min 2 ակտ.",
        "dash.setShares":      "Ն. <strong>{ticker}</strong>-ի բ. (> 0).",
        "dash.startBeforeEnd": "Սկ. ա. < Ավ. ա.",
        "dash.endFuture":      "Ավ. ա. ≠ ապ.",
        "dash.minSharesExceed":"Min կ. ({val}%) > 100%.",
        "dash.dataFrom":       "Տ. հ. {first}-{last}",
        "dash.dataOnlyFrom":   "Տ. հ. {first}-ից: Ն. ա. վ. վ.",
        "dash.noDataPeriod":   "Տ. չ. ժ. (մ. {last}).",
        "dash.dataUntil":      "Ա. ա. ({end}) > տ. ս. ({last}): Կ. {last}.",
        "dash.fixStart":       "Փ. {year} կամ հ., կամ հ. {ticker}.",
        "dash.fixEnd":         "Փ. ա. ա. կամ հ. {ticker}.",
        "dash.dataRefreshed":  "Տ. թ.",
        "dash.beginner":       "Հ. պ.",
        "dash.professional":   "Մ. գ.",
        "dash.searching":      "Ոչ. չ. գ.",
        "dash.inFavorites":    "Ընտ.",
        "dash.assetLabel":     "Բ-ներ",
        "dash.assetsLabel":    "Ակ-ներ",
        "dash.checking":       "ստ. տ...",
        "dash.applied":        "կ.",
        "dash.sharpeGrew":     "Sharpe {from}→{to}: ռ. հ. ա. բ. ե.",
        "dash.altPortfolio":   "Պ. {name} — այ. ռ.",
        "dash.defaultParams":  "Լռ. պ.",
        "dash.profile":        "Պ.: {risk} · {assets} · {horizon}",
        "dash.lowRisk":        "Ց. ռ.",
        "dash.mediumRisk":     "Մ. ռ.",
        "dash.highRisk":       "Բ. ռ.",
        "dash.dateOff":        "Ան.",
        "dash.dateOn":         "Մ.",
        "dash.preparing":      "{level}-ի պ...",
        "dash.levelBeginner":  "սկ.",
        "dash.levelPro":       "մ.",

        // Ակ. աղ.
        "tbl.clearConfirm":    "Մ. ա. ցուց.?",
        "tbl.assetCount":      "Ակ.: {n}",
        "tbl.portValue":       "պ. արժ.",
        "tbl.realValue":       "ի. պ. արժ.",
        "tbl.calcByStocks":    "հ. բ-ից",
        "tbl.ticker":          "Թ.",
        "tbl.shares":          "Բ. քան.",
        "tbl.weightPct":       "Կ. %",
        "tbl.delete":          "Ջ.",
        "tbl.search":          "Որ.",
        "tbl.qty":             "հ.",

        // UI
        "ui.checkData":        "Ստ. տ.",
        "ui.yes":              "Այո",

        // API
        "api.sessionExpired":  "Սեսիան ա. Մ. գ.",
        "api.loginError":      "Մ. սխ.",
        "api.regError":        "Գ. սխ.",

        // Մ.
        "login.registered":  "Հ. ստ.! Բ., {user}",
        "login.welcome":      "Բ., {user}!",
        "login.enterCreds":    "Ն. մ. և գ.",
        "login.enterUsername": "Ն. մ.",
        "login.passMin6":      "Գ. min 6 նիշ",
        "login.guestWelcome":  "Դ. մ. <strong>հ.</strong>",

        // Դ.
        "chart.input":         "Մ.",
        "chart.portfolios":    "Պ-ներ",
        "chart.risk":          "Ռ., %",
        "chart.return":        "Եկ., %",
        "chart.price":         "Գ.",

        // Շ.
        "mkt.serverError":     "Սերv. սխ.",
        "mkt.cacheEmpty":      "Տ. չ. բ.",
        "mkt.openGlossary":    "Բ-ում բ.",
        "mkt.addFav":          "Ավ. ընտ.",
        "mkt.removeFav":       "Հ. ընտ.",
        "toast.settingsSaved": "Կարգավորումները պահպանված են",
        "toast.settingsReset": "Կարգավորումները վերականգնված են",

        // UI / ադապտեր
        "ui.mode":         "Ռեժիմ",
        "ui.beginner":     "Սկսնակ",
        "ui.professional": "Մասնագետ",
        "ui.basicParams":  "Հիմնական պարամետրեր",
        "ui.off":          "Անջ",
        "ui.on":           "Միջ",

        // Հարցախույզ
        "survey.title":      "Հարմարեցրեք պարամետրերը",
        "survey.skip":       "Բաց թողնել →",
        "survey.edit":       "փոփոխել",
        "survey.hint":       "Լրացրեք պրոֆիլը — պարամետրերը կկարգավորվեն ավտոմատ",
        "survey.riskLabel":  "Ռիսկի հանդուրժողականություն",
        "survey.assetTypes": "Ակտիվների տեսակներ",
        "survey.horizon":    "Ներդրումային հորիզոն",
        "survey.low":        "🟢 Ցածր",
        "survey.medium":     "🟡 Միջին",
        "survey.high":       "🔴 Բարձր",

        // Մոդելի պարամետրեր
        "model.title":      "Մոդելի պարամետրեր",
        "model.required":   "ՊԱՐՏԱԴԻՐ",
        "model.startDate":  "Սկզբի ամսաթիվ",
        "model.endDate":    "Վերջի ամսաթիվ",
        "model.riskFree":   "Անռիսկ տոկոսադրույք (%)",
        "model.optimModel": "Օպտիմալացման մոդել",
        "model.calcPeriod": "Հաշվարկի ժամանակաշրջան",
        "model.dateCheck":  "Ստուգել բաժնետոմսերի հասանելիության ամսաթվերը",

        // Ժամանակաշրջաններ
        "period.day":   "Օր",
        "period.month": "Ամիս",
        "period.year":  "Տարի",

        // Ալգորիթմներ
        "algo.maxSharpe":   "Մաքսիմալ Sharpe Ratio",
        "algo.minVol":      "Նվազագույն վոլատիլություն",
        "algo.equalWeight": "Հավասար կշիռ",
        "algo.allModels":   "Բոլոր մոդելները (համեմատություն)",

        // Ակտիվներ
        "assets.title":             "Պորտֆոլիոյի ակտիվներ",
        "assets.searchPlaceholder": "Որոնել թիքեր (օր․ AAPL, MSFT)...",

        // Գործողություններ
        "common.apply":    "Կիրառել",
        "actions.run":     "🚀 Գործարկել ալգորիթմ",
        "actions.refresh": "🔄 Թարմացնել տվյալները",
    }
};

/**
 * t(key) — возвращает перевод для текущего языка (или fallback на ru).
 */
function t(key) {
    const lang = (typeof AppState !== 'undefined' ? AppState.get('language') : null) || 'ru';
    const dict = TRANSLATIONS[lang] || TRANSLATIONS['ru'] || {};
    return dict[key] ?? TRANSLATIONS['ru']?.[key] ?? key;
}

/**
 * applyTranslations(lang) — обновляет все элементы с data-i18n атрибутом.
 */
function applyTranslations(lang) {
    const target = lang || (typeof AppState !== 'undefined' ? AppState.get('language') : 'ru') || 'ru';
    const dict = TRANSLATIONS[target] || TRANSLATIONS['ru'] || {};

    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        const val = dict[key] ?? TRANSLATIONS['ru']?.[key];
        if (val !== undefined) {
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.placeholder = val;
            } else {
                el.textContent = val;
            }
        }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        const val = dict[key] ?? TRANSLATIONS['ru']?.[key];
        if (val !== undefined) el.placeholder = val;
    });

    // Notify glossary and other dynamic components to re-render
    document.dispatchEvent(new CustomEvent('aa:languageChanged', { detail: { lang: target } }));
}