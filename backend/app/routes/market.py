from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import IndicatorsResponse, MarketDataResponse
from app.services.indicators import (
    compute_technical_indicators,
    format_indicator_series,
    summarize_technical_signals,
)
from app.services.market_data import fetch_market_data, get_watchlist_quotes

router = APIRouter(tags=["Market & Indicators"])


@router.get("/watchlist")
def watchlist_quotes(symbols: Optional[str] = Query(default=None)):
    symbol_list: Optional[List[str]] = None
    if symbols:
        symbol_list = [s.strip() for s in symbols.split(",") if s.strip()]
    return {"quotes": get_watchlist_quotes(symbol_list)}


@router.get("/market/{symbol}", response_model=MarketDataResponse)
def get_market_data(
    symbol: str,
    period: str = Query(default="1y"),
    interval: str = Query(default="1d"),
):
    try:
        data = fetch_market_data(symbol=symbol, period=period, interval=interval)
        payload = {k: v for k, v in data.items() if k != "dataframe"}
        return MarketDataResponse(**payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Market data unavailable: {exc}")


@router.get("/indicators/{symbol}", response_model=IndicatorsResponse)
def get_technical_indicators(
    symbol: str,
    period: str = Query(default="1y"),
    limit: int = Query(default=180, ge=30, le=500),
):
    try:
        data = fetch_market_data(symbol=symbol, period=period, interval="1d")
        ind_df = compute_technical_indicators(data["dataframe"])
        regime, score, bias, signals = summarize_technical_signals(ind_df)
        series = format_indicator_series(ind_df, limit=limit)
        latest = ind_df.iloc[-1]
        return IndicatorsResponse(
            symbol=data["symbol"],
            latest_date=latest["date"].strftime("%Y-%m-%d"),
            latest_close=round(float(latest["close"]), 2),
            trend_regime=regime,
            technical_score=score,
            technical_bias=bias,
            signals=signals,
            series=series,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Indicator calculation failed: {exc}")
