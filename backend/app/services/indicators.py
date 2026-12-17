from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from app.models.schemas import SignalType


FEATURE_COLUMNS: List[str] = [
    "ret_1d",
    "ret_3d",
    "ret_5d",
    "ret_10d",
    "volatility_10d",
    "volatility_20d",
    "price_to_sma20",
    "price_to_sma50",
    "sma20_to_sma50",
    "ema12_to_ema26",
    "rsi_14",
    "macd_norm",
    "macd_hist_norm",
    "bb_pct",
    "bb_width",
    "volume_ratio",
    "intraday_range",
    "candle_body",
]


def compute_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute causal technical indicators and ML features using only data <= t."""
    if df.empty:
        raise ValueError("Cannot compute indicators on empty dataframe.")

    out = df.copy().sort_values("date").reset_index(drop=True)
    close = out["close"].astype(float)
    high = out["high"].astype(float)
    low = out["low"].astype(float)
    open_ = out["open"].astype(float)
    volume = out["volume"].astype(float)

    # Moving Averages
    out["sma_20"] = close.rolling(window=20, min_periods=20).mean()
    out["sma_50"] = close.rolling(window=50, min_periods=50).mean()
    out["ema_12"] = close.ewm(span=12, adjust=False).mean()
    out["ema_26"] = close.ewm(span=26, adjust=False).mean()

    # RSI (14) with Wilder smoothing
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / 14.0, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi = rsi.where(avg_loss > 0, 100.0)
    rsi = rsi.where((avg_gain > 0) | (avg_loss > 0), 50.0)
    out["rsi_14"] = rsi

    # MACD (12, 26, 9)
    out["macd"] = out["ema_12"] - out["ema_26"]
    out["macd_signal"] = out["macd"].ewm(span=9, adjust=False).mean()
    out["macd_hist"] = out["macd"] - out["macd_signal"]

    # Bollinger Bands (20, 2)
    out["bb_middle"] = out["sma_20"]
    bb_std = close.rolling(window=20, min_periods=20).std(ddof=0)
    out["bb_upper"] = out["bb_middle"] + 2.0 * bb_std
    out["bb_lower"] = out["bb_middle"] - 2.0 * bb_std
    bb_span = (out["bb_upper"] - out["bb_lower"]).replace(0.0, np.nan)
    out["bb_pct"] = (close - out["bb_lower"]) / bb_span
    out["bb_width"] = bb_span / out["bb_middle"].replace(0.0, np.nan)

    # Volume Analysis
    out["volume_sma_20"] = volume.rolling(window=20, min_periods=10).mean()
    out["volume_ratio"] = volume / out["volume_sma_20"].replace(0.0, np.nan)
    out["volume_ratio"] = out["volume_ratio"].fillna(1.0).clip(0.0, 10.0)

    # Scale-invariant ML features (strictly causal)
    out["ret_1d"] = close.pct_change(1)
    out["ret_3d"] = close.pct_change(3)
    out["ret_5d"] = close.pct_change(5)
    out["ret_10d"] = close.pct_change(10)
    out["volatility_10d"] = out["ret_1d"].rolling(window=10, min_periods=10).std()
    out["volatility_20d"] = out["ret_1d"].rolling(window=20, min_periods=20).std()
    out["price_to_sma20"] = (close / out["sma_20"]) - 1.0
    out["price_to_sma50"] = (close / out["sma_50"]) - 1.0
    out["sma20_to_sma50"] = (out["sma_20"] / out["sma_50"]) - 1.0
    out["ema12_to_ema26"] = (out["ema_12"] / out["ema_26"]) - 1.0
    out["macd_norm"] = out["macd"] / close
    out["macd_hist_norm"] = out["macd_hist"] / close
    out["intraday_range"] = (high - low) / close
    out["candle_body"] = (close - open_) / close

    return out


def summarize_technical_signals(ind_df: pd.DataFrame) -> Tuple[str, float, SignalType, List[Dict[str, Any]]]:
    """Analyze the latest indicator row to derive trend regime, technical score, and per-indicator signals."""
    if ind_df.empty:
        raise ValueError("Indicator dataframe is empty.")

    row = ind_df.iloc[-1]
    prev = ind_df.iloc[-2] if len(ind_df) >= 2 else row
    close = float(row["close"])

    signals: List[Dict[str, Any]] = []
    score_parts: List[float] = []

    # 1. SMA Trend (20 vs 50 and Price vs SMA 20)
    sma20 = row.get("sma_20")
    sma50 = row.get("sma_50")
    if pd.notna(sma20) and pd.notna(sma50):
        if close > sma20 and sma20 > sma50:
            sma_sig = SignalType.BUY
            score_parts.append(1.0)
            sma_detail = f"Price ({close:.2f}) > SMA20 ({sma20:.2f}) > SMA50 ({sma50:.2f}): bullish alignment."
        elif close < sma20 and sma20 < sma50:
            sma_sig = SignalType.SELL
            score_parts.append(-1.0)
            sma_detail = f"Price ({close:.2f}) < SMA20 ({sma20:.2f}) < SMA50 ({sma50:.2f}): bearish alignment."
        else:
            sma_sig = SignalType.HOLD
            score_parts.append(0.2 if close > sma20 else -0.2)
            sma_detail = f"Mixed SMA structure (SMA20={sma20:.2f}, SMA50={sma50:.2f})."
        sma_val = f"SMA20 {sma20:.2f} / SMA50 {sma50:.2f}"
    elif pd.notna(sma20):
        sma_sig = SignalType.BUY if close > sma20 else SignalType.SELL
        score_parts.append(0.5 if close > sma20 else -0.5)
        sma_val = f"SMA20 {sma20:.2f}"
        sma_detail = f"Price is {'above' if close > sma20 else 'below'} 20-day SMA."
    else:
        sma_sig = SignalType.HOLD
        score_parts.append(0.0)
        sma_val = "Insufficient history"
        sma_detail = "Need at least 20 bars for SMA."
    signals.append({"name": "SMA Trend (20/50)", "value": sma_val, "signal": sma_sig, "detail": sma_detail})

    # 2. EMA Crossover (12/26)
    ema12 = float(row["ema_12"])
    ema26 = float(row["ema_26"])
    ema_spread_pct = ((ema12 - ema26) / ema26) * 100.0 if ema26 else 0.0
    if ema_spread_pct > 0.3:
        ema_sig = SignalType.BUY
        score_parts.append(0.8)
        ema_detail = f"EMA12 leads EMA26 by +{ema_spread_pct:.2f}% (bullish momentum)."
    elif ema_spread_pct < -0.3:
        ema_sig = SignalType.SELL
        score_parts.append(-0.8)
        ema_detail = f"EMA12 trails EMA26 by {ema_spread_pct:.2f}% (bearish momentum)."
    else:
        ema_sig = SignalType.HOLD
        score_parts.append(0.0)
        ema_detail = f"EMA12 and EMA26 are tightly converged ({ema_spread_pct:+.2f}%)."
    signals.append(
        {"name": "EMA Momentum (12/26)", "value": f"{ema12:.2f} / {ema26:.2f}", "signal": ema_sig, "detail": ema_detail}
    )

    # 3. RSI (14)
    rsi = row.get("rsi_14")
    if pd.notna(rsi):
        rsi_f = float(rsi)
        if rsi_f < 35:
            rsi_sig = SignalType.BUY
            score_parts.append(1.0)
            rsi_detail = f"RSI at {rsi_f:.1f} indicates oversold/rebound zone."
        elif rsi_f > 70:
            rsi_sig = SignalType.SELL
            score_parts.append(-1.0)
            rsi_detail = f"RSI at {rsi_f:.1f} indicates overbought exhaustion risk."
        elif 50 <= rsi_f <= 65:
            rsi_sig = SignalType.BUY
            score_parts.append(0.4)
            rsi_detail = f"RSI at {rsi_f:.1f} shows healthy bullish momentum without overheating."
        else:
            rsi_sig = SignalType.HOLD
            score_parts.append(0.0 if rsi_f >= 45 else -0.3)
            rsi_detail = f"RSI at {rsi_f:.1f} sits in neutral territory."
        rsi_val = f"{rsi_f:.2f}"
    else:
        rsi_sig = SignalType.HOLD
        score_parts.append(0.0)
        rsi_val = "N/A"
        rsi_detail = "Need 14 bars for RSI."
    signals.append({"name": "RSI (14)", "value": rsi_val, "signal": rsi_sig, "detail": rsi_detail})

    # 4. MACD (12, 26, 9)
    macd = float(row["macd"])
    macd_sig_line = float(row["macd_signal"])
    macd_hist = float(row["macd_hist"])
    prev_hist = float(prev["macd_hist"]) if pd.notna(prev.get("macd_hist")) else macd_hist
    if macd > macd_sig_line and macd_hist >= prev_hist:
        macd_sig = SignalType.BUY
        score_parts.append(0.9)
        macd_detail = f"MACD ({macd:.2f}) above signal ({macd_sig_line:.2f}) with rising histogram."
    elif macd < macd_sig_line and macd_hist <= prev_hist:
        macd_sig = SignalType.SELL
        score_parts.append(-0.9)
        macd_detail = f"MACD ({macd:.2f}) below signal ({macd_sig_line:.2f}) with weakening histogram."
    else:
        macd_sig = SignalType.HOLD
        score_parts.append(0.2 if macd > macd_sig_line else -0.2)
        macd_detail = f"MACD histogram ({macd_hist:+.2f}) shows mixed crossover momentum."
    signals.append(
        {"name": "MACD (12,26,9)", "value": f"{macd:.2f} (Hist {macd_hist:+.2f})", "signal": macd_sig, "detail": macd_detail}
    )

    # 5. Bollinger Bands (20, 2)
    bb_pct = row.get("bb_pct")
    if pd.notna(bb_pct):
        bb_f = float(bb_pct)
        if bb_f <= 0.15:
            bb_sig = SignalType.BUY
            score_parts.append(0.7)
            bb_detail = f"Price near lower Bollinger Band (%B={bb_f:.2f}), potential mean reversion."
        elif bb_f >= 0.90:
            bb_sig = SignalType.SELL
            score_parts.append(-0.7)
            bb_detail = f"Price extended near upper Bollinger Band (%B={bb_f:.2f})."
        else:
            bb_sig = SignalType.HOLD
            score_parts.append(0.1 if bb_f > 0.5 else -0.1)
            bb_detail = f"Price inside Bollinger envelope (%B={bb_f:.2f})."
        bb_val = f"%B {bb_f:.2f}"
    else:
        bb_sig = SignalType.HOLD
        score_parts.append(0.0)
        bb_val = "N/A"
        bb_detail = "Need 20 bars for Bollinger Bands."
    signals.append({"name": "Bollinger Bands", "value": bb_val, "signal": bb_sig, "detail": bb_detail})

    # 6. Volume Analysis
    vol_ratio = float(row.get("volume_ratio", 1.0))
    ret_1d = float(row.get("ret_1d", 0.0)) if pd.notna(row.get("ret_1d")) else 0.0
    if vol_ratio >= 1.25 and ret_1d > 0:
        vol_sig = SignalType.BUY
        score_parts.append(0.6)
        vol_detail = f"Volume at {vol_ratio:.2f}x 20-day average confirms upward price move."
    elif vol_ratio >= 1.25 and ret_1d < 0:
        vol_sig = SignalType.SELL
        score_parts.append(-0.6)
        vol_detail = f"Elevated volume ({vol_ratio:.2f}x avg) accompanies downward move."
    else:
        vol_sig = SignalType.HOLD
        score_parts.append(0.0)
        vol_detail = f"Normal volume participation ({vol_ratio:.2f}x 20-day average)."
    signals.append({"name": "Volume Flow", "value": f"{vol_ratio:.2f}x avg", "signal": vol_sig, "detail": vol_detail})

    technical_score = round(float(np.mean(score_parts)), 3)
    if technical_score >= 0.30:
        bias = SignalType.BUY
        regime = "Bullish Uptrend" if technical_score >= 0.55 else "Mildly Bullish"
    elif technical_score <= -0.30:
        bias = SignalType.SELL
        regime = "Bearish Downtrend" if technical_score <= -0.55 else "Mildly Bearish"
    else:
        bias = SignalType.HOLD
        regime = "Sideways / Consolidation"

    return regime, technical_score, bias, signals


def format_indicator_series(ind_df: pd.DataFrame, limit: int = 180) -> List[Dict[str, Any]]:
    sliced = ind_df.tail(limit).copy()
    fields = [
        "close",
        "volume",
        "sma_20",
        "sma_50",
        "ema_12",
        "ema_26",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_hist",
        "bb_upper",
        "bb_middle",
        "bb_lower",
        "bb_pct",
        "volume_sma_20",
        "volume_ratio",
    ]
    records: List[Dict[str, Any]] = []
    for _, row in sliced.iterrows():
        item: Dict[str, Any] = {"date": row["date"].strftime("%Y-%m-%d")}
        for f in fields:
            val = row.get(f)
            if pd.isna(val):
                item[f] = None
            else:
                item[f] = round(float(val), 4) if f in {"bb_pct", "volume_ratio"} else round(float(val), 2)
        records.append(item)
    return records
