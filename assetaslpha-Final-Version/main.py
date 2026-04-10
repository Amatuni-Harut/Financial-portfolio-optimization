"""
main.py — Точка входа FastAPI приложения AssetAlpha v3.0

Изменения v3.0:
- Добавлен I18nMiddleware — определяет язык из Cookie/Header/URL (?lang=)
- Добавлен роутер /api/i18n — бэкенд-переводы и установка языка через Cookie
- Добавлен роутер /api/guest — гостевые сессии (in-memory, не в БД)
- Все изменения v2.7 сохранены без модификаций
"""
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.routers import assets, markets, optimize, system, user
from app.routers import auth as auth_router
from app.routers import history as history_router
from app.routers import i18n_router           # v3.0: бэкенд i18n API
from app.routers import guest                 # v3.0: гостевые сессии
from app.middleware.i18n import I18nMiddleware  # v3.0: определение языка
from app.services.data_service import configure_cache, startup_preload
from app.database import init_engine, dispose_engine
from config import configure_logging, get_settings

settings = get_settings()
configure_logging(settings)
logger = logging.getLogger(__name__)

BASE_DIR     = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

try:
    from app.__version__ import __version__, APP_TITLE
except ImportError:
    __version__ = "14.0.0"
    APP_TITLE   = "AssetAlpha API"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"AssetAlpha API {__version__} запускается...")

    # Sync engine
    init_engine(settings.db_url)

    # Кэш данных
    configure_cache(settings.cache_ttl_hours)

    # ThreadPoolExecutor в lifespan — корректный lifecycle при --workers N
    # Каждый воркер создаёт свой пул и закрывает его при остановке
    executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="optimizer")
    app.state.executor = executor
    logger.info(f"ThreadPoolExecutor запущен (workers=4)")

    # Предзагрузка данных (DB-first, не блокирует старт)
    asyncio.create_task(startup_preload())

    logger.info("Инициализация завершена")
    yield

    # Graceful shutdown — ждём завершения текущих задач оптимизации
    executor.shutdown(wait=True)
    logger.info("ThreadPoolExecutor остановлен")

    dispose_engine()
    logger.info(f"AssetAlpha API {__version__} остановлен")


app = FastAPI(
    title=APP_TITLE,
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,   # нужно для Cookie aa_lang (i18n) и aa_guest_sid
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# v3.0: I18n middleware — определяет язык из Cookie/Header/URL
app.add_middleware(I18nMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.warning(f"Ошибка валидации 422: {exc.errors()}")
    # Pydantic v2 кладёт объекты ValueError в поле ctx — они не JSON-сериализуемы.
    # Приводим всё к строкам чтобы JSONResponse не падал с TypeError.
    def _serializable(errors):
        result = []
        for e in errors:
            err = {k: v for k, v in e.items() if k != "ctx"}
            if "ctx" in e:
                err["ctx"] = {k: str(v) for k, v in e["ctx"].items()}
            result.append(err)
        return result

    return JSONResponse(
        status_code=422,
        content={"detail": _serializable(exc.errors())},
    )


# Статические файлы
if FRONTEND_DIR.exists():
    for subfolder in ("css", "js"):
        path = FRONTEND_DIR / subfolder
        if path.exists():
            app.mount(f"/{subfolder}", StaticFiles(directory=str(path)), name=subfolder)

    # Locales — отдаём без кэша, чтобы переводы обновлялись немедленно
    locales_path = FRONTEND_DIR / "locales"
    if locales_path.exists():
        from fastapi.responses import Response
        import json as _json

        @app.get("/locales/{filename}", include_in_schema=False)
        async def serve_locale(filename: str):
            fpath = locales_path / filename
            if not fpath.exists() or not filename.endswith(".json"):
                from fastapi import HTTPException
                raise HTTPException(status_code=404)
            data = fpath.read_bytes()
            return Response(
                content=data,
                media_type="application/json",
                headers={"Cache-Control": "no-cache, no-store, must-revalidate",
                         "Pragma": "no-cache", "Expires": "0"},
            )
else:
    logger.warning(f"Папка frontend не найдена: {FRONTEND_DIR}")


# HTML роуты
@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(FRONTEND_DIR / "login.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/index.html", include_in_schema=False)
async def index():
    return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/login.html", include_in_schema=False)
async def login_page():
    return FileResponse(FRONTEND_DIR / "login.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/markets.html", include_in_schema=False)
async def markets_page():
    return FileResponse(FRONTEND_DIR / "markets.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/settings.html", include_in_schema=False)
async def settings_page():
    return FileResponse(FRONTEND_DIR / "settings.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/history.html", include_in_schema=False)
async def history_page():
    return FileResponse(FRONTEND_DIR / "history.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/glossary.html", include_in_schema=False)
async def glossary_page():
    return FileResponse(FRONTEND_DIR / "glossary.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})

@app.get("/about.html", include_in_schema=False)
async def about_page():
    return FileResponse(FRONTEND_DIR / "about.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"})


# API роутеры
app.include_router(system.router)
app.include_router(auth_router.router)
app.include_router(user.router)
app.include_router(assets.router)
app.include_router(optimize.router)
app.include_router(markets.router)
app.include_router(history_router.router)
app.include_router(i18n_router.router)   # v3.0: GET/POST /api/i18n/*
app.include_router(guest.router)          # v3.0: /api/guest/*
