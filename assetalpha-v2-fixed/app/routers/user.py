"""
routers/user.py — Данные пользователя. AssetAlpha v2.0

v2.0:
- Расширен POST /api/user/save-all — сохраняет портфель + избранные + параметры
- GET /api/user/load-all — загружает всё при входе
- favorites_json, last_params_json — новые колонки в users
"""
import json
import logging
from typing import List, Optional, Any, Dict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.models import KnowledgeLevel, UserLevelRequest, UserLevelResponse
from app.routers.auth import get_current_level, require_user, _create_token, _get_user
from app.database import get_engine
from sqlalchemy import text

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/user", tags=["User"])

_MESSAGES = {
    KnowledgeLevel.beginner:     "Режим новичка активирован.",
    KnowledgeLevel.professional: "Профессиональный режим активирован.",
}


# ─── Schemas ──────────────────────────────────────────────────────────────────

class PortfolioAssetSave(BaseModel):
    ticker:    str
    quantity:  Optional[float] = None
    minWeight: Optional[float] = None
    maxWeight: Optional[float] = None

class LastParams(BaseModel):
    algorithm:    Optional[str]   = None
    riskFreeRate: Optional[float] = None
    horizon:      Optional[str]   = None
    risk:         Optional[str]   = None

class SaveAllRequest(BaseModel):
    """Единый запрос сохранения всех данных пользователя при выходе."""
    assets:      List[PortfolioAssetSave] = []
    favorites:   List[str]               = []
    last_params: Optional[LastParams]    = None
    saved_at:    Optional[str]           = None

class LoadAllResponse(BaseModel):
    assets:      List[PortfolioAssetSave] = []
    favorites:   List[str]               = []
    last_params: Optional[Dict[str, Any]] = None

# Legacy
class PortfolioSaveRequest(BaseModel):
    assets:   List[PortfolioAssetSave]
    saved_at: Optional[str] = None

class PortfolioLoadResponse(BaseModel):
    assets: List[PortfolioAssetSave]


# ─── Level endpoints ─────────────────────────────────────────────────────────

@router.get("/level", response_model=UserLevelResponse)
async def get_user_level(level: KnowledgeLevel = Depends(get_current_level)):
    return UserLevelResponse(level=level, message=_MESSAGES[level])

@router.post("/level", response_model=UserLevelResponse)
async def set_user_level(
    body: UserLevelRequest,
    username: Optional[str] = Depends(require_user),
):
    engine = get_engine()
    if engine and username:
        try:
            with engine.connect() as conn:
                conn.execute(
                    text("UPDATE public.users SET knowledge_level = :l WHERE username = :u"),
                    {"l": body.level.value, "u": username},
                )
                conn.commit()
        except Exception as exc:
            logger.error(f"set_user_level: {exc}")
    return UserLevelResponse(level=body.level, message=_MESSAGES[body.level])


# ─── Save all on logout ───────────────────────────────────────────────────────

@router.post("/save-all", status_code=200)
async def save_all(
    body: SaveAllRequest,
    username: str = Depends(require_user),
):
    """
    Сохраняет всё при выходе: портфель + избранные тикеры + последние параметры.
    Gracefully handles old DB schema without favorites_json/last_params_json columns.
    """
    engine = get_engine()
    if engine is None:
        raise HTTPException(status_code=503, detail="БД недоступна")

    portfolio_json   = json.dumps([a.model_dump() for a in body.assets], ensure_ascii=False)
    favorites_json   = json.dumps(body.favorites, ensure_ascii=False)
    last_params_json = json.dumps(body.last_params.model_dump() if body.last_params else {}, ensure_ascii=False)

    try:
        with engine.connect() as conn:
            # Пробуем полный UPDATE (с новыми колонками favorites_json, last_params_json)
            try:
                conn.execute(
                    text("""
                        UPDATE public.users
                        SET portfolio_json   = :p,
                            favorites_json   = :f,
                            last_params_json = :lp
                        WHERE username = :u
                    """),
                    {"p": portfolio_json, "f": favorites_json, "lp": last_params_json, "u": username},
                )
                conn.commit()
            except Exception:
                # Откатываем aborted-транзакцию перед fallback
                try:
                    conn.rollback()
                except Exception:
                    pass
                # Fallback: старая схема без favorites/last_params колонок
                conn.execute(
                    text("UPDATE public.users SET portfolio_json = :p WHERE username = :u"),
                    {"p": portfolio_json, "u": username},
                )
                conn.commit()
        logger.info(f"save_all: {username} — {len(body.assets)} активов, {len(body.favorites)} избранных")
        return {"status": "ok", "assets": len(body.assets), "favorites": len(body.favorites)}
    except Exception as exc:
        logger.error(f"save_all: {exc}")
        raise HTTPException(status_code=500, detail="Ошибка сохранения")


# ─── Load all on login ────────────────────────────────────────────────────────

@router.get("/load-all", response_model=LoadAllResponse)
async def load_all(username: str = Depends(require_user)):
    """Загружает все данные пользователя при входе."""
    engine = get_engine()
    if engine is None:
        return LoadAllResponse()
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT portfolio_json, favorites_json, last_params_json FROM public.users WHERE username = :u"),
                {"u": username},
            ).fetchone()

        if not row:
            return LoadAllResponse()

        assets = []
        if row[0]:
            try: assets = [PortfolioAssetSave(**a) for a in json.loads(row[0])]
            except Exception: pass

        favorites = []
        if row[1]:
            try: favorites = json.loads(row[1])
            except Exception: pass

        last_params = None
        if row[2]:
            try: last_params = json.loads(row[2])
            except Exception: pass

        return LoadAllResponse(assets=assets, favorites=favorites, last_params=last_params)
    except Exception as exc:
        logger.error(f"load_all: {exc}")
        return LoadAllResponse()


# ─── Legacy portfolio endpoints (backward compat) ────────────────────────────

@router.post("/portfolio", status_code=200)
async def save_portfolio(body: PortfolioSaveRequest, username: str = Depends(require_user)):
    engine = get_engine()
    if engine is None:
        raise HTTPException(status_code=503, detail="БД недоступна")
    portfolio_json = json.dumps([a.model_dump() for a in body.assets], ensure_ascii=False)
    try:
        with engine.connect() as conn:
            conn.execute(
                text("UPDATE public.users SET portfolio_json = :p WHERE username = :u"),
                {"p": portfolio_json, "u": username},
            )
            conn.commit()
        return {"status": "ok", "saved": len(body.assets)}
    except Exception as exc:
        logger.error(f"save_portfolio: {exc}")
        raise HTTPException(status_code=500, detail="Ошибка сохранения портфеля")

@router.get("/portfolio", response_model=PortfolioLoadResponse)
async def load_portfolio(username: str = Depends(require_user)):
    engine = get_engine()
    if engine is None:
        return PortfolioLoadResponse(assets=[])
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT portfolio_json FROM public.users WHERE username = :u"),
                {"u": username},
            ).fetchone()
        if not row or not row[0]:
            return PortfolioLoadResponse(assets=[])
        return PortfolioLoadResponse(assets=[PortfolioAssetSave(**a) for a in json.loads(row[0])])
    except Exception as exc:
        logger.error(f"load_portfolio: {exc}")
        return PortfolioLoadResponse(assets=[])
