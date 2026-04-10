"""
app/routers/i18n_router.py — API эндпоинт переводов. AssetAlpha v3.0

GET /api/i18n/translations  → возвращает плоский словарь переводов для текущего языка.
    Язык определяется через I18nMiddleware (request.state.lang).
    Поддерживает ?lang=ru для явного переопределения.

GET /api/i18n/lang  → текущий язык сессии (для JS-инициализации).

Переводы читаются из /frontend/locales/{lang}.json.
Кэшируются в памяти — файлы читаются один раз при старте.
"""
import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Dict

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/i18n", tags=["i18n"])

# Путь к файлам локалей
_LOCALES_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "locales"


@lru_cache(maxsize=8)
def _load_flat(lang: str) -> Dict[str, str]:
    """
    Загружает и кэширует плоский словарь переводов.
    nested { "nav": { "portfolio": "Портфель" } } → { "nav.portfolio": "Портфель" }
    """
    fpath = _LOCALES_DIR / f"{lang}.json"
    if not fpath.exists():
        logger.warning(f"i18n: файл {fpath} не найден, используем ru")
        fpath = _LOCALES_DIR / "ru.json"

    try:
        nested = json.loads(fpath.read_text(encoding="utf-8"))
    except Exception as e:
        logger.error(f"i18n: ошибка чтения {fpath}: {e}")
        return {}

    # Разворачиваем двухуровневый JSON в плоский словарь
    flat: Dict[str, str] = {}
    for section, keys in nested.items():
        if isinstance(keys, dict):
            for key, val in keys.items():
                flat[f"{section}.{key}"] = val
        else:
            flat[section] = str(keys)

    return flat


def _get_lang(request: Request) -> str:
    """Читает язык из state (выставляет I18nMiddleware) или из query."""
    # Query-параметр имеет наивысший приоритет (явный запрос клиента)
    q = request.query_params.get("lang", "").lower().strip()
    if q in {"ru", "en", "hy"}:
        return q
    # Язык из middleware
    return getattr(request.state, "lang", "ru")


@router.get("/translations")
async def get_translations(request: Request):
    """
    Возвращает плоский словарь всех переводов для текущего языка.
    Фронтенд может использовать этот endpoint вместо прямого чтения JSON.
    Cache-Control: no-cache — язык может меняться между запросами.
    """
    lang = _get_lang(request)
    translations = _load_flat(lang)
    return JSONResponse(
        content={"lang": lang, "translations": translations},
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@router.get("/lang")
async def get_current_lang(request: Request):
    """Возвращает текущий язык сессии. Используется JS при инициализации."""
    lang = _get_lang(request)
    return {"lang": lang}


@router.post("/set-lang/{lang}")
async def set_language(lang: str, request: Request):
    """
    Сохраняет выбор языка в Cookie.
    Вызывается JS при ручном переключении языка пользователем.
    """
    supported = {"ru", "en", "hy"}
    if lang not in supported:
        return JSONResponse(
            status_code=400,
            content={"error": f"Язык '{lang}' не поддерживается. Доступны: {sorted(supported)}"},
        )

    response = JSONResponse(content={"lang": lang, "ok": True})
    response.set_cookie(
        key="aa_lang",
        value=lang,
        max_age=365 * 24 * 3600,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return response
