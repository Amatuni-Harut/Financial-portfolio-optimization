"""
routers/assets.py — Поиск и детали активов.

v1.1: Поиск теперь возвращает и акции, и облигационные ETF.
      Поле asset_type ('stock' | 'bond') добавлено в ответ.
"""
import logging

from fastapi import APIRouter, HTTPException, Query, Header
from typing import Optional

from app.constants import ALL_TICKERS, ASSET_TYPES
from app.services import data_service
from app.routers.markets import _convert_price, _CURRENCY_RATES, _CURRENCY_SYMBOLS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Data"])


@router.get("/stocks/search")
async def search_stocks(query: str = Query(..., min_length=1)):
    """Ищет тикеры (акции + облигационные ETF) по подстроке."""
    try:
        q = query.upper()
        # Ищем по всем тикерам из ALL_TICKERS
        matched = [
            t for t in ALL_TICKERS
            if q in t.upper() or q in ALL_TICKERS[t][0].upper()
        ][:12]

        return [
            {
                "ticker":     t,
                "name":       ALL_TICKERS[t][0],
                "sector":     ALL_TICKERS[t][1],
                "asset_type": ASSET_TYPES.get(t, "stock"),
            }
            for t in matched
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/assets/{ticker}/details")
async def get_asset_details(
    ticker: str,
    x_settings_currency: Optional[str] = Header(default="usd"),
):
    """Возвращает детальные данные актива для модального окна."""
    ticker = ticker.upper()
    try:
        details = data_service.get_asset_details(ticker)

        if "priceRaw" not in details or not details["priceRaw"]:
            try:
                details["priceRaw"] = float(
                    str(details.get("price", "0")).replace("$", "").replace(",", "")
                )
            except Exception:
                details["priceRaw"] = 0.0

        # Добавляем тип актива
        details["asset_type"] = ASSET_TYPES.get(ticker, "stock")

        cur    = (x_settings_currency or "usd").lower()
        rate   = _CURRENCY_RATES.get(cur, 1.0)
        symbol = _CURRENCY_SYMBOLS.get(cur, "$")

        def fmt_money(usd_val):
            v = usd_val * rate
            return f"{symbol}{v:,.0f}" if cur == "rub" else f"{symbol}{v:,.2f}"

        def parse_usd(s):
            try:
                return float(str(s).replace("$", "").replace(",", "").strip())
            except Exception:
                return 0.0

        details["price"] = fmt_money(details["priceRaw"])

        if details.get("max_price"):
            details["max_price"] = fmt_money(parse_usd(details["max_price"]))

        return details
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error(f"Ошибка деталей {ticker}: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/stocks/date-range")
async def get_date_range(tickers: str = Query(..., min_length=1)):
    """
    Возвращает диапазон доступных дат для списка тикеров.
    tickers — через запятую, например: AAPL,MSFT,GOOGL
    Ответ: [{ ticker, first_date, last_date, name }, ...]
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    if not ticker_list:
        raise HTTPException(status_code=422, detail="Список тикеров пуст")

    results = []
    for ticker in ticker_list:
        try:
            details = data_service.get_asset_details(ticker)
            results.append({
                "ticker":     ticker,
                "name":       details.get("name", ticker),
                "first_date": details.get("first_date"),
                "last_date":  details.get("last_date"),
            })
        except ValueError:
            results.append({
                "ticker":     ticker,
                "name":       ticker,
                "first_date": None,
                "last_date":  None,
            })
        except Exception as exc:
            logger.error(f"date-range {ticker}: {exc}")
            results.append({
                "ticker":     ticker,
                "name":       ticker,
                "first_date": None,
                "last_date":  None,
            })
    return results
