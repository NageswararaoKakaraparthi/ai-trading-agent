from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SignalType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OHLCVBar(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class MarketDataResponse(BaseModel):
    symbol: str
    name: str
    currency: str
    exchange: str
    period: str
    interval: str
    data_source: str
    last_updated: str
    latest_price: float
    previous_close: float
    change: float
    change_pct: float
    day_high: float
    day_low: float
    volume: float
    bars: List[OHLCVBar]


class IndicatorPoint(BaseModel):
    date: str
    close: float
    volume: float
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    ema_12: Optional[float] = None
    ema_26: Optional[float] = None
    rsi_14: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_hist: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None
    bb_pct: Optional[float] = None
    volume_sma_20: Optional[float] = None
    volume_ratio: Optional[float] = None


class IndicatorSignalSummary(BaseModel):
    name: str
    value: str
    signal: SignalType
    detail: str


class IndicatorsResponse(BaseModel):
    symbol: str
    latest_date: str
    latest_close: float
    trend_regime: str
    technical_score: float
    technical_bias: SignalType
    signals: List[IndicatorSignalSummary]
    series: List[IndicatorPoint]


class AgentAnalyzeRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    period: str = Field(default="1y")


class AgentDecisionRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    period: str = Field(default="1y")
    execute_paper_trade: bool = Field(default=False)
    quantity: Optional[int] = Field(default=None, ge=1)


class RiskAssessment(BaseModel):
    approved: bool
    risk_level: str
    recommended_quantity: int
    estimated_order_value: float
    stop_loss_price: float
    take_profit_price: float
    risk_reward_ratio: float
    portfolio_exposure_pct: float
    projected_exposure_pct: float
    daily_pnl: float
    daily_loss_limit_hit: bool
    warnings: List[str]
    blocks: List[str]


class MLPredictionSummary(BaseModel):
    predicted_signal: SignalType
    probabilities: Dict[str, float]
    confidence: float
    model_accuracy: Optional[float] = None


class WorkflowStepResult(BaseModel):
    step: int
    name: str
    status: str
    summary: str


class AgentDecisionResponse(BaseModel):
    symbol: str
    timestamp: str
    latest_price: float
    currency: str
    signal: SignalType
    raw_model_signal: SignalType
    confidence: float
    trend_regime: str
    ml_prediction: MLPredictionSummary
    supporting_indicators: List[IndicatorSignalSummary]
    risk_assessment: RiskAssessment
    explanation: str
    reasoning_source: str
    workflow_steps: List[WorkflowStepResult]
    executed_trade: Optional[Dict[str, Any]] = None


class TradeRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    side: OrderSide
    quantity: int = Field(..., ge=1, le=100000)
    order_source: str = Field(default="MANUAL")
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    notes: Optional[str] = None


class TradeRecord(BaseModel):
    id: int
    timestamp: str
    symbol: str
    side: OrderSide
    quantity: int
    price: float
    gross_amount: float
    transaction_cost: float
    net_amount: float
    realized_pnl: Optional[float] = None
    order_source: str
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    notes: Optional[str] = None


class PositionItem(BaseModel):
    symbol: str
    quantity: int
    avg_buy_price: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    allocation_pct: float


class PortfolioResponse(BaseModel):
    virtual_currency: str
    initial_balance: float
    available_cash: float
    holdings_value: float
    total_portfolio_value: float
    total_pnl: float
    total_pnl_pct: float
    realized_pnl: float
    unrealized_pnl: float
    daily_realized_pnl: float
    exposure_pct: float
    active_positions: List[PositionItem]
    recent_trades: List[TradeRecord]


class BacktestRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=24)
    period: str = Field(default="2y")
    initial_capital: float = Field(default=100000.0, gt=0)
    strategy: str = Field(default="ai_hybrid")
    transaction_cost_pct: float = Field(default=0.001, ge=0.0, le=0.05)
    stop_loss_pct: float = Field(default=0.03, ge=0.005, le=0.5)
    take_profit_pct: float = Field(default=0.06, ge=0.005, le=1.0)


class BacktestEquityPoint(BaseModel):
    date: str
    strategy_equity: float
    buy_hold_equity: float
    strategy_return_pct: float
    buy_hold_return_pct: float
    drawdown_pct: float
    signal: Optional[str] = None


class BacktestTradeItem(BaseModel):
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    return_pct: float
    exit_reason: str


class BacktestResponse(BaseModel):
    symbol: str
    period: str
    strategy: str
    initial_capital: float
    final_strategy_equity: float
    final_buy_hold_equity: float
    cumulative_return_pct: float
    buy_hold_return_pct: float
    excess_return_pct: float
    max_drawdown_pct: float
    buy_hold_max_drawdown_pct: float
    win_rate_pct: float
    sharpe_ratio: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    transaction_cost_pct: float
    equity_curve: List[BacktestEquityPoint]
    trades: List[BacktestTradeItem]


class ModelPerformanceResponse(BaseModel):
    model_name: str
    trained_at: str
    symbols_trained: List[str]
    horizon_days: int
    buy_threshold_pct: float
    sell_threshold_pct: float
    train_samples: int
    test_samples: int
    train_date_range: str
    test_date_range: str
    classes: List[str]
    accuracy: float
    precision_macro: float
    recall_macro: float
    f1_macro: float
    precision_weighted: float
    recall_weighted: float
    f1_weighted: float
    per_class_metrics: Dict[str, Dict[str, float]]
    confusion_matrix: List[List[int]]
    feature_importances: List[Dict[str, Any]]


class RiskSettingsUpdate(BaseModel):
    default_stop_loss_pct: float = Field(ge=0.005, le=0.5)
    default_take_profit_pct: float = Field(ge=0.005, le=1.0)
    max_portfolio_exposure_pct: float = Field(ge=0.1, le=1.0)
    max_position_size_pct: float = Field(ge=0.05, le=1.0)
    max_daily_loss_pct: float = Field(ge=0.01, le=0.5)
    transaction_cost_pct: float = Field(ge=0.0, le=0.05)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    timestamp: str
    model_loaded: bool
    gemini_configured: bool
    database_ready: bool
