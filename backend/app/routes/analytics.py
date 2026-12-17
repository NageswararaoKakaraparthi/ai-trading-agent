from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings
from app.models.ml_model import trading_ml_model
from app.models.schemas import BacktestRequest, BacktestResponse, HealthResponse, ModelPerformanceResponse
from app.services.paper_trading import paper_trading_service
from app.strategies.backtester import run_backtest

router = APIRouter(tags=["Backtesting, ML Model & Health"])


class TrainModelRequest(BaseModel):
    symbols: Optional[List[str]] = None
    period: str = "5y"
    horizon_days: int = 5


@router.post("/backtest", response_model=BacktestResponse)
def execute_backtest(request: BacktestRequest):
    try:
        res = run_backtest(
            symbol=request.symbol,
            period=request.period,
            initial_capital=request.initial_capital,
            strategy=request.strategy,
            transaction_cost_pct=request.transaction_cost_pct,
            stop_loss_pct=request.stop_loss_pct,
            take_profit_pct=request.take_profit_pct,
        )
        return BacktestResponse(**res)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Backtest failed: {exc}")


@router.get("/model/performance", response_model=ModelPerformanceResponse)
def get_model_performance():
    try:
        return ModelPerformanceResponse(**trading_ml_model.get_performance())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve model performance: {exc}")


@router.post("/model/train", response_model=ModelPerformanceResponse)
def retrain_model(request: TrainModelRequest = TrainModelRequest()):
    try:
        metrics = trading_ml_model.train(
            symbols=request.symbols,
            period=request.period,
            horizon_days=request.horizon_days,
        )
        return ModelPerformanceResponse(**metrics)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Model training failed: {exc}")


@router.get("/health", response_model=HealthResponse)
def health_check():
    db_ok = True
    try:
        paper_trading_service.get_risk_settings()
    except Exception:
        db_ok = False

    api_key = (settings.GEMINI_API_KEY or "").strip()
    gemini_ok = bool(api_key and api_key != "your_gemini_api_key_here")
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        timestamp=datetime.now(timezone.utc).isoformat(),
        model_loaded=trading_ml_model.is_loaded(),
        gemini_configured=gemini_ok,
        database_ready=db_ok,
    )
