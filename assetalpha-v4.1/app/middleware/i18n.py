"""
app/middleware/i18n.py — Бэкенд-middleware для определения языка. AssetAlpha v3.0

Порядок приоритетов:
  1. Query-параметр  ?lang=hy
  2. Cookie          aa_lang=ru
  3. Header          Accept-Language
  4. Дефолт          ru

Добавляет request.state.lang для использования в роутерах.
Также устанавливает Cookie если язык пришёл из query/header.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Поддерживаемые языки
SUPPORTED_LANGS = {"ru", "en", "hy"}
DEFAULT_LANG = "ru"

# Маппинг Accept-Language кодов → наши коды
_ACCEPT_MAP = {
    "ru": "ru",
    "en": "en",
    "hy": "hy",
    "am": "hy",       # ISO 639-1 для армянского
    "hyw": "hy",      # Западно-армянский
    "hye": "hy",      # Восточно-армянский
}


def _detect_lang(request: Request) -> str:
    """Определяет язык из запроса по приоритету."""

    # 1. Query-параметр (?lang=en)
    q = request.query_params.get("lang", "").lower().strip()
    if q in SUPPORTED_LANGS:
        return q

    # 2. Cookie (сохранённый выбор пользователя)
    cookie = request.cookies.get("aa_lang", "").lower().strip()
    if cookie in SUPPORTED_LANGS:
        return cookie

    # 3. Accept-Language header (первый подходящий тег)
    accept = request.headers.get("Accept-Language", "")
    for part in accept.split(","):
        tag = part.split(";")[0].strip().lower()
        # Проверяем полный код и первичный subtag (ru-RU → ru)
        if tag in _ACCEPT_MAP:
            lang = _ACCEPT_MAP[tag]
            if lang in SUPPORTED_LANGS:
                return lang
        primary = tag.split("-")[0]
        if primary in _ACCEPT_MAP:
            lang = _ACCEPT_MAP[primary]
            if lang in SUPPORTED_LANGS:
                return lang

    return DEFAULT_LANG


class I18nMiddleware(BaseHTTPMiddleware):
    """
    Middleware определяет язык и кладёт его в request.state.lang.
    Если язык пришёл из query-параметра — выставляет Cookie на 365 дней.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        lang = _detect_lang(request)
        request.state.lang = lang

        response: Response = await call_next(request)

        # Синхронизируем cookie если язык пришёл из query-параметра
        q_lang = request.query_params.get("lang", "").lower().strip()
        if q_lang in SUPPORTED_LANGS and q_lang != request.cookies.get("aa_lang"):
            response.set_cookie(
                key="aa_lang",
                value=q_lang,
                max_age=365 * 24 * 3600,
                httponly=False,      # JS тоже читает cookie
                samesite="lax",
                path="/",
            )

        return response
