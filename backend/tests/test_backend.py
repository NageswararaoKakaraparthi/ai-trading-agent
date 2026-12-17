import os
import tempfile

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import OrderSide, RiskSettingsUpdate, SignalType
from app.risk.risk_manager import evaluate_trade_risk
from app.services.indicators import FEATURE_COLUMNS, compute_technical_indicators, summarize_technical_signals
from app.services.paper_trading import PaperTradingService


def _make_sample_ohlcv(n: int = 120) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2025-01-01", periods=n, freq="B")
    returns = rng.normal(0.001, 0.015, size=n)
    close = 2500.0 * np.cumprod(1.0 + returns)
    open_ = close * (1.0 + rng.normal(0.0, 0.004, size=n))
    high = np.maximum(open_, close) * (1.0 + np.abs(rng.normal(0.0, 0.008, size=n)))
    low = np.minimum(open_, close) * (1.0 - np.abs(rng.normal(0.0, 0.008, size=n)))
    volume = rng.integers(500_000, 3_000_000, size=n).astype(float)
    return pd.DataFrame(
        {"date": dates, "open": open_, "high": high, "low": low, "close": close, "volume": volume}
    )


def test_technical_indicators_and_no_future_leakage():
    df = _make_sample_ohlcv(120)
    ind_full = compute_technical_indicators(df)
    ind_prefix = compute_technical_indicators(df.iloc[:100].copy())

    # Causal check: row 99 features must be identical whether bars 100..119 exist or not
    for col in FEATURE_COLUMNS:
        v_full = ind_full.iloc[99][col]
        v_pref = ind_prefix.iloc[99][col]
        assert np.isclose(v_full, v_pref, rtol=1e-9, atol=1e-9), f"Leakage detected in {col}"

    regime, score, bias, signals = summarize_technical_signals(ind_full)
    assert isinstance(regime, str)
    assert -1.0 <= score <= 1.0
    assert bias in {SignalType.BUY, SignalType.SELL, SignalType.HOLD}
    assert len(signals) == 6


def test_paper_trading_buy_sell_and_risk_limits():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_paper.db")
        svc = PaperTradingService(db_path=db_path)

        initial = svc.get_portfolio()
        assert initial["available_cash"] == 100000.0
        assert initial["total_portfolio_value"] == 100000.0

        # Execute BUY
        buy_res = svc.execute_trade("TEST.NS", OrderSide.BUY, 10, execution_price=1000.0)
        assert buy_res["trade"]["side"] == "BUY"
        assert buy_res["trade"]["quantity"] == 10
        assert buy_res["portfolio"]["available_cash"] < 90000.0
        assert len(buy_res["portfolio"]["active_positions"]) == 1

        # Execute partial SELL
        sell_res = svc.execute_trade("TEST.NS", OrderSide.SELL, 4, execution_price=1100.0)
        assert sell_res["trade"]["realized_pnl"] > 0
        assert sell_res["portfolio"]["active_positions"][0]["quantity"] == 6

        # Selling more than held must fail
        with pytest.raises(ValueError, match="Insufficient holdings"):
            svc.execute_trade("TEST.NS", OrderSide.SELL, 10, execution_price=1100.0)


def test_risk_manager_blocks_overexposure_and_short_sell():
    portfolio = {
        "total_portfolio_value": 100000.0,
        "available_cash": 10000.0,
        "holdings_value": 90000.0,
        "initial_balance": 100000.0,
        "daily_realized_pnl": 0.0,
        "active_positions": [],
    }
    risk_cfg = {
        "default_stop_loss_pct": 0.03,
        "default_take_profit_pct": 0.06,
        "max_portfolio_exposure_pct": 0.80,
        "max_position_size_pct": 0.25,
        "max_daily_loss_pct": 0.05,
        "transaction_cost_pct": 0.001,
    }
    buy_risk = evaluate_trade_risk("RELIANCE.NS", SignalType.BUY, 2500.0, 0.8, portfolio, risk_cfg)
    assert not buy_risk.approved
    assert len(buy_risk.blocks) > 0

    sell_risk = evaluate_trade_risk("RELIANCE.NS", SignalType.SELL, 2500.0, 0.8, portfolio, risk_cfg)
    assert not sell_risk.approved
    assert "No active holdings" in sell_risk.blocks[0]


def test_api_health_and_settings_endpoints():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"

    s_res = client.get("/settings")
    assert s_res.status_code == 200
    assert "risk_settings" in s_res.json()


def test_full_end_to_end_market_agent_backtest_endpoints():
    client = TestClient(app)

    mkt = client.get("/market/RELIANCE.NS?period=6mo")
    assert mkt.status_code == 200
    mkt_json = mkt.json()
    assert mkt_json["symbol"] == "RELIANCE.NS"
    assert mkt_json["latest_price"] > 0
    assert len(mkt_json["bars"]) > 50

    ind = client.get("/indicators/RELIANCE.NS?period=6mo")
    assert ind.status_code == 200
    assert len(ind.json()["signals"]) == 6

    perf = client.get("/model/performance")
    assert perf.status_code == 200
    assert perf.json()["test_samples"] > 0

    analyze = client.post("/agent/analyze", json={"symbol": "RELIANCE.NS", "period": "1y"})
    assert analyze.status_code == 200
    a_json = analyze.json()
    assert a_json["signal"] in {"BUY", "SELL", "HOLD"}
    assert len(a_json["workflow_steps"]) == 10

    bt = client.post(
        "/backtest",
        json={
            "symbol": "RELIANCE.NS",
            "period": "1y",
            "strategy": "ai_hybrid",
            "initial_capital": 100000.0,
        },
    )
    assert bt.status_code == 200
    bt_json = bt.json()
    assert len(bt_json["equity_curve"]) > 20
    assert "sharpe_ratio" in bt_json
