# app/i18n.py  —  AssetAlpha v2.5
"""
Система локализации для FastAPI.

ИСТОЧНИК ПРАВДЫ: frontend/locales/ru.json, en.json, hy.json
Редактируйте JSON-файлы — этот файл трогать не нужно.

Использование в роутере:
    from app.i18n import ui_lang, msg
    from fastapi import Depends

    @router.post("/optimize")
    async def optimize(lang: str = Depends(ui_lang)):
        raise HTTPException(422, detail=msg("errors.budget_zero", lang))

    # С подстановкой переменных:
        detail=msg("errors.asset_duplicate", lang, ticker="AAPL")
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from fastapi import Header as _Header

# ── Пути ─────────────────────────────────────────────────────────────────────
# JSON-файлы лежат в frontend/locales/ и являются единым источником правды.
LOCALES_DIR   = Path(__file__).parent.parent / "frontend" / "locales"
SUPPORTED_LANGS: frozenset[str] = frozenset({"ru", "en", "hy"})
DEFAULT_LANG  = "ru"


# ── Загрузка и кэширование ───────────────────────────────────────────────────
@lru_cache(maxsize=None)
def _load_locale(lang: str) -> dict[str, str]:
    """Читает JSON-файл локали и возвращает плоский словарь {flat_key: value}.

    Вложенная структура {"nav": {"main": "..."}} разворачивается в {"nav.main": "..."}.
    Кэшируется — читается один раз при старте приложения.

    Для принудительного перечитывания (dev-режим):
        from app.i18n import _load_locale
        _load_locale.cache_clear()
    """
    path = LOCALES_DIR / f"{lang}.json"
    if not path.exists():
        path = LOCALES_DIR / f"{DEFAULT_LANG}.json"

    with open(path, encoding="utf-8") as fh:
        nested = json.load(fh)

    # Разворачиваем в плоский словарь
    flat: dict[str, str] = {}
    for section, keys in nested.items():
        if isinstance(keys, dict):
            for subkey, val in keys.items():
                flat[f"{section}.{subkey}"] = str(val)
        else:
            flat[section] = str(keys)
    return flat


# ── Основная функция ─────────────────────────────────────────────────────────
def msg(key: str, lang: str = DEFAULT_LANG, **kwargs) -> str:
    """Возвращает локализованный текст с подстановкой переменных.

    Args:
        key:    Составной ключ, например "errors.budget_zero" или "errors.asset_duplicate".
        lang:   Код языка ('ru', 'en', 'hy').
        **kwargs: Переменные для подстановки: {{ticker}} → ticker="AAPL"

    Returns:
        Локализованная строка. Fallback: ru → ключ как строка.

    Examples:
        msg("errors.budget_zero", "en")
        → "Budget must be greater than zero."

        msg("errors.asset_duplicate", "ru", ticker="AAPL")
        → "Актив AAPL уже добавлен."

        msg("notifications.currency_changed", "hy", currency="USD")
        → "Արժuytn pvokhvel e USD-i."
    """
    if lang not in SUPPORTED_LANGS:
        lang = DEFAULT_LANG

    # Попытка 1: запрошенный язык
    flat = _load_locale(lang)
    value = flat.get(key)

    # Fallback на ru если ключ не найден
    if value is None and lang != DEFAULT_LANG:
        flat_ru = _load_locale(DEFAULT_LANG)
        value = flat_ru.get(key)

    # Финальный fallback — сам ключ
    if value is None:
        return key

    # Подстановка {{переменных}}
    if kwargs:
        value = re.sub(
            r"\{\{(\w+)\}\}",
            lambda m: str(kwargs.get(m.group(1), m.group(0))),
            value,
        )
    return value


# ── Определение языка из заголовков ─────────────────────────────────────────
def get_lang(accept_language: str | None) -> str:
    """Определяет язык из заголовка Accept-Language или X-Settings-Language."""
    if not accept_language:
        return DEFAULT_LANG
    simple = accept_language.strip().lower().split("-")[0]
    if simple in SUPPORTED_LANGS:
        return simple
    for part in accept_language.replace(" ", "").split(","):
        code = part.split(";")[0].split("-")[0].lower()
        if code in SUPPORTED_LANGS:
            return code
    return DEFAULT_LANG


# ── FastAPI Dependency ───────────────────────────────────────────────────────
def ui_lang(
    x_settings_language: str | None = _Header(default=None),
    accept_language:     str | None = _Header(default=None),
) -> str:
    """FastAPI Dependency — определяет язык из заголовков запроса.

    X-Settings-Language (выставляется фронтендом) имеет приоритет.

    Usage:
        @router.post("/optimize")
        async def optimize(lang: str = Depends(ui_lang)):
            return {"msg": msg("notifications.optimized", lang)}
    """
    if x_settings_language and x_settings_language.lower() in SUPPORTED_LANGS:
        return x_settings_language.lower()
    return get_lang(accept_language)


# ── Backward compatibility ───────────────────────────────────────────────────
# Старый код использовал ERROR_MESSAGES["key"]["lang"] напрямую.
# Здесь сохраняем совместимость через прокси-объект.
class _ErrorMessagesProxy:
    """Прокси для backward-совместимости со старым API ERROR_MESSAGES["key"]["lang"]."""
    def __getitem__(self, key: str):
        return {lang: msg(f"errors.{key}", lang) for lang in SUPPORTED_LANGS}
    def get(self, key: str, default=None):
        try: return self[key]
        except Exception: return default

ERROR_MESSAGES = _ErrorMessagesProxy()
