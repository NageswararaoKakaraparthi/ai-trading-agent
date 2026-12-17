from typing import Any, Dict, List

import numpy as np
import pandas as pd

from app.models.ml_model import trading_ml_model
from app.models.schemas import SignalType
from app.services.indicators import compute_technical_indicators
from app.services.market_data import fetch_market_data


def _compute_row_technical_score(row: pd.Series) -> float:
    close = float(row["close"])
    sma20 = row.get("sma_20")
    sma50 = row.get("sma_50")
    ema12 = row.get("ema_12")
    ema26 = row.get("ema_26")
    rsi = row.get("rsi_14")
    macd = row.get("macd")
    macd_sig = row.get("macd_signal")

    parts: List[float] = []
    if pd.notna(sma20) and pd.notna(sma50):
        if close > sma20 > sma50:
            parts.append(1.0)
        elif close < sma20 < sma50:
            parts.append(-1.0)
        else:
            parts.append(0.2 if close > sma20 else -0.2)
    if pd.notna(ema12) and pd.notna(ema26):
        parts.append(0.7 if ema12 > ema26 else -0.7)
    if pd.notna(rsi):
        if rsi < 35:
            parts.append(0.9)
        elif rsi > 70:
            parts.append(-0.9)
        elif 50 <= rsi <= 65:
            parts.append(0.4)
        else:
            parts.append(0.0)
    if pd.notna(macd) and pd.notna(macd_sig):
        parts.append(0.8 if macd > macd_sig else -0.8)

    return float(np.mean(parts)) if parts else 0.0


def run_backtest(
    symbol: str,
    period: str = "2y",
    initial_capital: float = 100000.0,
    strategy: str = "ai_hybrid",
    transaction_cost_pct: float = 0.001,
    stop_loss_pct: float = 0.03,
    take_profit_pct: float = 0.06,
) -> Dict[str, Any]:
    """
    Leak-free historical backtester:
    - Technical indicators and ML predictions on bar t use ONLY data <= t.
    - Signals generated at close of bar t are executed at open of bar t+1.
    - Stop-loss and take-profit checks evaluate intraday low/high on bar t+1 onward.
    """
    mkt = fetch_market_data(symbol, period=period, interval="1d")
    raw_df = mkt["dataframe"]
    if len(raw_df) < 70:
        raise ValueError(f"Need at least 70 trading days to run a valid backtest for {symbol}.")

    ind_df = compute_technical_indicators(raw_df)
    ml_preds = trading_ml_model.predict_series(ind_df)
    df = pd.concat([ind_df, ml_preds], axis=1).reset_index(drop=True)

    # Start after warmup (50 bars for SMA50) so all indicators and buy-and-hold align cleanly
    start_idx = 50
    sim_df = df.iloc[start_idx:].reset_index(drop=True)
    if len(sim_df) < 15:
        raise ValueError("Insufficient post-warmup trading days for backtesting.")

    cash = float(initial_capital)
    shares = 0
    entry_price = 0.0
    entry_date = ""
    stop_price = 0.0
    target_price = 0.0

    bh_entry_price = float(sim_df.iloc[0]["open"])
    bh_shares = initial_capital / (bh_entry_price * (1.0 + transaction_cost_pct))

    equity_curve: List[Dict[str, Any]] = []
    trades: List[Dict[str, Any]] = []
    pending_signal = SignalType.HOLD.value

    for i, row in sim_df.iterrows():
        date_str = row["date"].strftime("%Y-%m-%d")
        bar_open = float(row["open"])
        bar_high = float(row["high"])
        bar_low = float(row["low"])
        bar_close = float(row["close"])
        executed_today_signal = None

        # 1. Execute signal generated from previous bar's close at today's open (no look-ahead!)
        if pending_signal == SignalType.BUY.value and shares == 0:
            max_shares = int(cash // (bar_open * (1.0 + transaction_cost_pct)))
            if max_shares > 0:
                gross = max_shares * bar_open
                cost = gross * transaction_cost_pct
                cash -= gross + cost
                shares = max_shares
                entry_price = bar_open
                entry_date = date_str
                stop_price = round(entry_price * (1.0 - stop_loss_pct), 2)
                target_price = round(entry_price * (1.0 + take_profit_pct), 2)
                executed_today_signal = "BUY"

        elif pending_signal == SignalType.SELL.value and shares > 0:
            gross = shares * bar_open
            cost = gross * transaction_cost_pct
            proceeds = gross - cost
            pnl = proceeds - (shares * entry_price)
            ret_pct = ((bar_open - entry_price) / entry_price) * 100.0
            trades.append(
                {
                    "entry_date": entry_date,
                    "exit_date": date_str,
                    "entry_price": round(entry_price, 2),
                    "exit_price": round(bar_open, 2),
                    "quantity": shares,
                    "pnl": round(pnl, 2),
                    "return_pct": round(ret_pct, 2),
                    "exit_reason": "SIGNAL_SELL",
                }
            )
            cash += proceeds
            shares = 0
            executed_today_signal = "SELL"

        # 2. Check stop-loss / take-profit intraday if holding a position
        if shares > 0:
            exit_px = None
            reason = None
            if bar_low <= stop_price:
                exit_px = min(bar_open, stop_price) if bar_open <= stop_price else stop_price
                reason = "STOP_LOSS"
            elif bar_high >= target_price:
                exit_px = max(bar_open, target_price) if bar_open >= target_price else target_price
                reason = "TAKE_PROFIT"

            if exit_px is not None and reason is not None:
                gross = shares * exit_px
                cost = gross * transaction_cost_pct
                proceeds = gross - cost
                pnl = proceeds - (shares * entry_price)
                ret_pct = ((exit_px - entry_price) / entry_price) * 100.0
                trades.append(
                    {
                        "entry_date": entry_date,
                        "exit_date": date_str,
                        "entry_price": round(entry_price, 2),
                        "exit_price": round(exit_px, 2),
                        "quantity": shares,
                        "pnl": round(pnl, 2),
                        "return_pct": round(ret_pct, 2),
                        "exit_reason": reason,
                    }
                )
                cash += proceeds
                shares = 0
                executed_today_signal = f"SELL ({reason})"

        # 3. Mark to market at close of day
        strat_eq = cash + shares * bar_close
        bh_eq = bh_shares * bar_close

        equity_curve.append(
            {
                "date": date_str,
                "strategy_equity": round(strat_eq, 2),
                "buy_hold_equity": round(bh_eq, 2),
                "strategy_return_pct": round(((strat_eq - initial_capital) / initial_capital) * 100.0, 2),
                "buy_hold_return_pct": round(((bh_eq - initial_capital) / initial_capital) * 100.0, 2),
                "drawdown_pct": 0.0,
                "signal": executed_today_signal,
            }
        )

        # 4. Generate signal at close of bar i for execution at bar i+1 open
        tech_score = _compute_row_technical_score(row)
        ml_sig = row["ml_signal"]
        prob_buy = float(row["prob_BUY"])
        prob_sell = float(row["prob_SELL"])

        if strategy == "ml_only":
            if prob_buy >= 0.42 and ml_sig == SignalType.BUY.value:
                pending_signal = SignalType.BUY.value
            elif prob_sell >= 0.42 and ml_sig == SignalType.SELL.value:
                pending_signal = SignalType.SELL.value
            else:
                pending_signal = SignalType.HOLD.value
        elif strategy == "technical_momentum":
            if tech_score >= 0.35:
                pending_signal = SignalType.BUY.value
            elif tech_score <= -0.35:
                pending_signal = SignalType.SELL.value
            else:
                pending_signal = SignalType.HOLD.value
        else:  # ai_hybrid
            ml_edge = prob_buy - prob_sell
            combined = 0.55 * ml_edge + 0.45 * tech_score
            if combined >= 0.22 and prob_buy >= 0.34:
                pending_signal = SignalType.BUY.value
            elif combined <= -0.22 and prob_sell >= 0.34:
                pending_signal = SignalType.SELL.value
            else:
                pending_signal = SignalType.HOLD.value

    # Close any open position at final close for complete trade accounting
    if shares > 0:
        last = sim_df.iloc[-1]
        last_close = float(last["close"])
        last_date = last["date"].strftime("%Y-%m-%d")
        gross = shares * last_close
        cost = gross * transaction_cost_pct
        proceeds = gross - cost
        pnl = proceeds - (shares * entry_price)
        ret_pct = ((last_close - entry_price) / entry_price) * 100.0
        trades.append(
            {
                "entry_date": entry_date,
                "exit_date": last_date,
                "entry_price": round(entry_price, 2),
                "exit_price": round(last_close, 2),
                "quantity": shares,
                "pnl": round(pnl, 2),
                "return_pct": round(ret_pct, 2),
                "exit_reason": "END_OF_PERIOD",
            }
        )
        cash += proceeds
        shares = 0

    strat_series = pd.Series([p["strategy_equity"] for p in equity_curve], dtype=float)
    bh_series = pd.Series([p["buy_hold_equity"] for p in equity_curve], dtype=float)

    strat_peak = strat_series.cummax()
    strat_dd = ((strat_series - strat_peak) / strat_peak) * 100.0
    bh_peak = bh_series.cummax()
    bh_dd = ((bh_series - bh_peak) / bh_peak) * 100.0

    for idx, dd_val in enumerate(strat_dd):
        equity_curve[idx]["drawdown_pct"] = round(float(dd_val), 2)

    daily_returns = strat_series.pct_change().dropna()
    sharpe = 0.0
    if not daily_returns.empty and daily_returns.std() > 0:
        sharpe = float((daily_returns.mean() / daily_returns.std()) * np.sqrt(252))

    winning = sum(1 for t in trades if t["pnl"] > 0)
    losing = sum(1 for t in trades if t["pnl"] <= 0)
    win_rate = (winning / len(trades)) * 100.0 if trades else 0.0

    final_strat = float(strat_series.iloc[-1])
    final_bh = float(bh_series.iloc[-1])
    cum_ret = ((final_strat - initial_capital) / initial_capital) * 100.0
    bh_ret = ((final_bh - initial_capital) / initial_capital) * 100.0

    return {
        "symbol": mkt["symbol"],
        "period": period,
        "strategy": strategy,
        "initial_capital": round(initial_capital, 2),
        "final_strategy_equity": round(final_strat, 2),
        "final_buy_hold_equity": round(final_bh, 2),
        "cumulative_return_pct": round(cum_ret, 2),
        "buy_hold_return_pct": round(bh_ret, 2),
        "excess_return_pct": round(cum_ret - bh_ret, 2),
        "max_drawdown_pct": round(float(abs(strat_dd.min())), 2),
        "buy_hold_max_drawdown_pct": round(float(abs(bh_dd.min())), 2),
        "win_rate_pct": round(win_rate, 2),
        "sharpe_ratio": round(sharpe, 2),
        "total_trades": len(trades),
        "winning_trades": winning,
        "losing_trades": losing,
        "transaction_cost_pct": transaction_cost_pct,
        "equity_curve": equity_curve,
        "trades": trades,
    }
