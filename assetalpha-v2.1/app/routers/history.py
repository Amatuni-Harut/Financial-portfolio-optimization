"""
routers/history.py — История оптимизаций. AssetAlpha v1.4

GET  /api/history        — список запусков текущего пользователя (макс. 50)
GET  /api/history/{id}   — полный результат одного запуска
DELETE /api/history/{id} — удалить запись
POST /api/history/_save  — внутренний эндпоинт, вызывается из optimize.py
"""
import json
import logging
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.database import get_engine
from app.routers.auth import get_current_user, require_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/history", tags=["History"])


# ─── Pydantic schemas ────────────────────────────────────────────

class HistoryRow(BaseModel):
    id:                   int
    tickers:              List[str]
    model:                str
    best_portfolio:       Optional[str]
    sharpe:               Optional[float]
    expected_return:      Optional[float]
    expected_volatility:  Optional[float]
    budget:               Optional[float]
    created_at:           str

class HistoryDetail(HistoryRow):
    result_json: Optional[dict]

class SaveHistoryRequest(BaseModel):
    tickers:             List[str]
    model:               str
    best_portfolio:      Optional[str]   = None
    sharpe:              Optional[float] = None
    expected_return:     Optional[float] = None
    expected_volatility: Optional[float] = None
    budget:              Optional[float] = None
    result_json:         Optional[dict]  = None


# ─── Helpers ────────────────────────────────────────────────────

def _row_to_dict(row) -> dict:
    d = dict(row._mapping)
    # parse tickers json
    try:
        d["tickers"] = json.loads(d["tickers"])
    except Exception:
        d["tickers"] = []
    d["created_at"] = str(d.get("created_at", ""))
    return d


# ─── Endpoints ──────────────────────────────────────────────────

@router.get("", response_model=List[HistoryRow])
async def get_history(current_user: Optional[str] = Depends(get_current_user)):
    """Список последних 50 оптимизаций пользователя."""
    engine = get_engine()
    if engine is None:
        return []
    try:
        with engine.connect() as conn:
            if current_user:
                rows = conn.execute(
                    text(
                        "SELECT id, username, tickers, model, best_portfolio, sharpe, "
                        "expected_return, expected_volatility, budget, created_at "
                        "FROM public.optimization_history "
                        "WHERE username = :u ORDER BY created_at DESC LIMIT 50"
                    ),
                    {"u": current_user},
                ).fetchall()
            else:
                return []   # анонимам — пустая история
        return [_row_to_dict(r) for r in rows]
    except Exception as exc:
        logger.error(f"get_history: {exc}")
        return []


@router.get("/{entry_id}", response_model=HistoryDetail)
async def get_history_detail(
    entry_id: int,
    current_user: Optional[str] = Depends(get_current_user),
):
    """Полный результат одной оптимизации."""
    engine = get_engine()
    if engine is None:
        raise HTTPException(status_code=503, detail="БД недоступна")
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT id, username, tickers, model, best_portfolio, sharpe, "
                    "expected_return, expected_volatility, budget, result_json, created_at "
                    "FROM public.optimization_history WHERE id = :id"
                ),
                {"id": entry_id},
            ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Запись не найдена")
        # Проверка владельца
        d = dict(row._mapping)
        if d.get("username") and current_user != d["username"]:
            raise HTTPException(status_code=403, detail="Нет доступа")
        d["tickers"] = json.loads(d.get("tickers") or "[]")
        d["created_at"] = str(d.get("created_at", ""))
        try:
            d["result_json"] = json.loads(d["result_json"]) if d.get("result_json") else None
        except Exception:
            d["result_json"] = None
        return d
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"get_history_detail: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.delete("/{entry_id}", status_code=204)
async def delete_history(
    entry_id: int,
    current_user: str = Depends(require_user),
):
    """Удалить запись из истории."""
    engine = get_engine()
    if engine is None:
        raise HTTPException(status_code=503, detail="БД недоступна")
    try:
        with engine.connect() as conn:
            conn.execute(
                text(
                    "DELETE FROM public.optimization_history "
                    "WHERE id = :id AND username = :u"
                ),
                {"id": entry_id, "u": current_user},
            )
            conn.commit()
    except Exception as exc:
        logger.error(f"delete_history: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/_save", status_code=201)
async def save_history(
    body: SaveHistoryRequest,
    current_user: Optional[str] = Depends(get_current_user),
):
    """
    Сохраняет результат оптимизации в историю.
    Вызывается из optimize.py после успешного расчёта.
    Анонимам — тоже сохраняем (username = NULL).
    """
    engine = get_engine()
    if engine is None:
        return {"status": "skipped"}
    try:
        result_str = json.dumps(body.result_json, ensure_ascii=False) if body.result_json else None
        # Обрезаем до 200кб чтобы не засорять БД
        if result_str and len(result_str) > 200_000:
            result_str = None
        with engine.connect() as conn:
            conn.execute(
                text(
                    "INSERT INTO public.optimization_history "
                    "(username, tickers, model, best_portfolio, sharpe, "
                    "expected_return, expected_volatility, budget, result_json) "
                    "VALUES (:u, :t, :m, :bp, :sh, :er, :ev, :b, :rj)"
                ),
                {
                    "u":  current_user,
                    "t":  json.dumps(body.tickers),
                    "m":  body.model,
                    "bp": body.best_portfolio,
                    "sh": body.sharpe,
                    "er": body.expected_return,
                    "ev": body.expected_volatility,
                    "b":  body.budget,
                    "rj": result_str,
                },
            )
            conn.commit()
        return {"status": "ok"}
    except Exception as exc:
        logger.error(f"save_history: {exc}")
        return {"status": "error", "detail": str(exc)}
