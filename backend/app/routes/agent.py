from fastapi import APIRouter, HTTPException

from app.agents.trading_agent import ai_trading_agent
from app.models.schemas import AgentAnalyzeRequest, AgentDecisionRequest, AgentDecisionResponse

router = APIRouter(prefix="/agent", tags=["AI Trading Agent"])


@router.post("/analyze", response_model=AgentDecisionResponse)
def analyze_stock(request: AgentAnalyzeRequest):
    try:
        return ai_trading_agent.run_pipeline(
            symbol=request.symbol,
            period=request.period,
            execute_paper_trade=False,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI agent analysis failed: {exc}")


@router.post("/decision", response_model=AgentDecisionResponse)
def generate_decision(request: AgentDecisionRequest):
    try:
        return ai_trading_agent.run_pipeline(
            symbol=request.symbol,
            period=request.period,
            execute_paper_trade=request.execute_paper_trade,
            requested_quantity=request.quantity,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI agent decision failed: {exc}")
