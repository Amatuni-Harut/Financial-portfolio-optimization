"""
app/routers/guest.py — Гостевые сессии. AssetAlpha v3.0

Логика:
- Гость получает уникальный session_id через Cookie (server-side, httponly=False).
- История гостя хранится ТОЛЬКО в памяти (in-memory dict) — не в PostgreSQL.
- При закрытии браузера сессия не сохраняется.
- Зарегистрированные пользователи используют свою историю из БД (history.py).
- Данные гостей и пользователей НИКОГДА не пересекаются.

Эндпоинты:
  POST /api/guest/session          → создать/получить session_id
  GET  /api/guest/history          → история гостя (по session_id из cookie)
  POST /api/guest/history          → добавить запись в историю гостя
  DELETE /api/guest/history/{id}   → удалить запись из истории гостя
  POST /api/guest/clear            → очистить всю историю гостя
"""
import logging
import secrets
import time
import threading
from typing import Dict, List, Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/guest", tags=["Guest"])

# ─── In-memory хранилище гостевых сессий ────────────────────────────────────
# { session_id: { "created_at": float, "history": [ {...}, ... ] } }
_sessions: Dict[str, dict] = {}
_lock = threading.Lock()

# Время жизни сессии: 24 часа (сессия живёт даже если вкладка закрыта,
# но очищается при явном logout или истечении TTL)
SESSION_TTL = 24 * 60 * 60
MAX_HISTORY_PER_SESSION = 50
COOKIE_NAME = "aa_guest_sid"


# ─── Утилиты ────────────────────────────────────────────────────────────────

def _cleanup_expired() -> None:
    """Удаляет просроченные сессии. Вызывается при каждом запросе (lazy GC)."""
    now = time.time()
    expired = [sid for sid, s in _sessions.items() if now - s["created_at"] > SESSION_TTL]
    for sid in expired:
        del _sessions[sid]
        logger.debug(f"Гостевая сессия {sid[:8]}... удалена (TTL истёк)")


def _get_or_create_session(sid: Optional[str]) -> str:
    """Возвращает существующий или создаёт новый session_id."""
    with _lock:
        _cleanup_expired()
        if sid and sid in _sessions:
            return sid
        # Создаём новую сессию
        new_sid = secrets.token_urlsafe(32)
        _sessions[new_sid] = {
            "created_at": time.time(),
            "history": [],
        }
        logger.info(f"Новая гостевая сессия: {new_sid[:8]}...")
        return new_sid


def _get_session_history(sid: str) -> List[dict]:
    """Возвращает историю гостя или пустой список."""
    with _lock:
        session = _sessions.get(sid)
        if not session:
            return []
        return list(session["history"])


# ─── Pydantic схемы ─────────────────────────────────────────────────────────

class GuestHistoryEntry(BaseModel):
    tickers:             List[str]
    model:               str
    best_portfolio:      Optional[str]   = None
    sharpe:              Optional[float] = None
    expected_return:     Optional[float] = None
    expected_volatility: Optional[float] = None
    budget:              Optional[float] = None
    result_json:         Optional[dict]  = None


# ─── Эндпоинты ──────────────────────────────────────────────────────────────

@router.post("/session")
async def create_or_get_session(request: Request):
    """
    Создаёт или возобновляет гостевую сессию.
    Возвращает session_id и устанавливает Cookie.
    """
    existing_sid = request.cookies.get(COOKIE_NAME)
    sid = _get_or_create_session(existing_sid)

    response = JSONResponse(content={
        "session_id": sid,
        "is_new": existing_sid != sid,
    })
    # Cookie: не httponly — JS должен читать для идентификации
    # SameSite=lax — защита от CSRF при cross-site навигации
    response.set_cookie(
        key=COOKIE_NAME,
        value=sid,
        max_age=SESSION_TTL,
        httponly=False,
        samesite="lax",
        path="/",
    )
    return response


@router.get("/history")
async def get_guest_history(request: Request):
    """Возвращает историю текущего гостя (по session_id из Cookie)."""
    sid = request.cookies.get(COOKIE_NAME)
    if not sid:
        return JSONResponse(content=[])

    history = _get_session_history(sid)
    return JSONResponse(content=history)


@router.post("/history", status_code=201)
async def add_guest_history(request: Request, entry: GuestHistoryEntry):
    """Добавляет запись в историю гостя."""
    sid = request.cookies.get(COOKIE_NAME)
    if not sid:
        # Автосоздание сессии если нет cookie
        sid = _get_or_create_session(None)

    with _lock:
        session = _sessions.get(sid)
        if not session:
            return JSONResponse(status_code=404, content={"error": "Сессия не найдена"})

        history = session["history"]
        # Ограничиваем размер истории
        if len(history) >= MAX_HISTORY_PER_SESSION:
            history.pop(0)  # удаляем самую старую запись

        record_id = int(time.time() * 1000)  # уникальный id на основе timestamp
        record = {
            "id":                   record_id,
            "tickers":              entry.tickers,
            "model":                entry.model,
            "best_portfolio":       entry.best_portfolio,
            "sharpe":               entry.sharpe,
            "expected_return":      entry.expected_return,
            "expected_volatility":  entry.expected_volatility,
            "budget":               entry.budget,
            "result_json":          entry.result_json,
            "created_at":           time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        history.append(record)

    response = JSONResponse(content={"status": "ok", "id": record_id})
    # Продлеваем cookie
    response.set_cookie(
        key=COOKIE_NAME, value=sid,
        max_age=SESSION_TTL, httponly=False, samesite="lax", path="/",
    )
    return response


@router.delete("/history/{entry_id}", status_code=204)
async def delete_guest_history(entry_id: int, request: Request):
    """Удаляет запись из истории гостя по id."""
    sid = request.cookies.get(COOKIE_NAME)
    if not sid:
        return

    with _lock:
        session = _sessions.get(sid)
        if session:
            session["history"] = [
                h for h in session["history"] if h.get("id") != entry_id
            ]


@router.post("/clear")
async def clear_guest_history(request: Request):
    """Очищает всю историю гостя (при logout или явном запросе)."""
    sid = request.cookies.get(COOKIE_NAME)
    if not sid:
        return {"status": "ok"}

    with _lock:
        if sid in _sessions:
            _sessions[sid]["history"] = []
            logger.info(f"История гостя {sid[:8]}... очищена")

    # Удаляем cookie — сессия завершена
    response = JSONResponse(content={"status": "ok"})
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return response


@router.get("/stats")
async def guest_stats():
    """Статистика активных гостевых сессий (для мониторинга)."""
    with _lock:
        _cleanup_expired()
        return {
            "active_sessions": len(_sessions),
            "total_history_entries": sum(len(s["history"]) for s in _sessions.values()),
        }
