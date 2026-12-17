from typing import List

from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import PortfolioResponse, RiskSettingsUpdate, TradeRecord, TradeRequest
from app.services.paper_trading import paper_trading_service

router = APIRouter(tags=["Paper Trading & Portfolio"])


@router.get("/portfolio", response_model=PortfolioResponse)
def get_portfolio():
    try:
        return PortfolioResponse(**paper_trading_service.get_portfolio())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load portfolio: {exc}")


@router.post("/portfolio/reset", response_model=PortfolioResponse)
def reset_portfolio():
    try:
        return PortfolioResponse(**paper_trading_service.reset_account())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to reset portfolio: {exc}")


@router.post("/trade")
def place_paper_trade(request: TradeRequest):
    try:
        result = paper_trading_service.execute_trade(
            symbol=request.symbol,
            side=request.side,
            quantity=request.quantity,
            order_source=request.order_source,
            stop_loss_price=request.stop_loss_price,
            take_profit_price=request.take_profit_price,
            notes=request.notes,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Trade execution failed: {exc}")


@router.get("/trade/history", response_model=List[TradeRecord])
def get_trade_history(limit: int = Query(default=100, ge=1, le=500)):
    try:
        rows = paper_trading_service.get_trade_history(limit=limit)
        return [TradeRecord(**r) for r in rows]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load trade history: {exc}")


@router.get("/settings")
def get_settings():
    return {
        "risk_settings": paper_trading_service.get_risk_settings(),
    }


@router.put("/settings")
def update_settings(payload: RiskSettingsUpdate):
    try:
        updated = paper_trading_service.update_risk_settings(payload)
        return {"risk_settings": updated}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
