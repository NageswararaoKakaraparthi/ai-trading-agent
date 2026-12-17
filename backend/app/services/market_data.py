import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pandas as pd
import yfinance as yf

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

VALID_PERIODS = {"1mo", "3mo", "6mo", "1y", "2y", "5y", "max"}
VALID_INTERVALS = {"1d", "1wk"}

PERIOD_DAYS_MAP = {
    "1mo": 35,
    "3mo": 95,
    "6mo": 185,
    "1y": 370,
    "2y": 740,
    "5y": 1850,
    "max": 36500,
}


def sanitize_symbol(symbol: str) -> str:
    cleaned = symbol.strip().upper()
    if not re.match(r"^[A-Z0-9\.\-\^=]{1,24}$", cleaned):
        raise ValueError(f"Invalid ticker symbol format: {symbol}")
    return cleaned


def _safe_filename(symbol: str) -> str:
    return re.sub(r"[^A-Za-z0-9\.\-_]", "_", symbol.upper())


def _normalize_yf_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()

    frame = df.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = [col[0] for col in frame.columns]

    frame = frame.reset_index()
    rename_map = {}
    for col in frame.columns:
        lower = str(col).strip().lower()
        if lower in {"date", "datetime", "index"}:
            rename_map[col] = "date"
        elif lower == "open":
            rename_map[col] = "open"
        elif lower == "high":
            rename_map[col] = "high"
        elif lower == "low":
            rename_map[col] = "low"
        elif lower == "close":
            rename_map[col] = "close"
        elif lower == "volume":
            rename_map[col] = "volume"

    frame = frame.rename(columns=rename_map)
    required = ["date", "open", "high", "low", "close", "volume"]
    missing = [c for c in required if c not in frame.columns]
    if missing:
        raise ValueError(f"Missing OHLCV columns from market data: {missing}")

    frame = frame[required].copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.tz_localize(None)
    for col in ["open", "high", "low", "close"]:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame["volume"] = pd.to_numeric(frame["volume"], errors="coerce").fillna(0.0)

    frame = frame.dropna(subset=["date", "open", "high", "low", "close"])
    frame = frame[frame["close"] > 0]
    frame = frame.sort_values("date").drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
    return frame


def _infer_currency_and_exchange(symbol: str, info: Dict[str, Any]) -> Tuple[str, str, str]:
    name = str(info.get("shortName") or info.get("longName") or symbol)
    currency = info.get("currency")
    exchange = info.get("exchange") or info.get("fullExchangeName")
    if not currency:
        if symbol.endswith(".NS") or symbol.endswith(".BO") or symbol == "^NSEI":
            currency = "INR"
        else:
            currency = "USD"
    if not exchange:
        if symbol.endswith(".NS"):
            exchange = "NSE"
        elif symbol.endswith(".BO"):
            exchange = "BSE"
        else:
            exchange = "Yahoo Finance"
    return name, str(currency), str(exchange)


def _save_dataset_cache(symbol: str, df: pd.DataFrame, meta: Dict[str, Any]) -> None:
    datasets_dir = Path(settings.DATASETS_DIR)
    datasets_dir.mkdir(parents=True, exist_ok=True)
    safe = _safe_filename(symbol)
    csv_path = datasets_dir / f"{safe}.csv"
    meta_path = datasets_dir / f"{safe}_meta.json"

    out = df.copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out.to_csv(csv_path, index=False)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def _load_dataset_cache(symbol: str, period: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    datasets_dir = Path(settings.DATASETS_DIR)
    safe = _safe_filename(symbol)
    csv_path = datasets_dir / f"{safe}.csv"
    meta_path = datasets_dir / f"{safe}_meta.json"
    if not csv_path.exists():
        raise FileNotFoundError(f"No cached dataset found for {symbol}")

    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    days = PERIOD_DAYS_MAP.get(period, 370)
    if days < 30000 and not df.empty:
        cutoff = df["date"].max() - pd.Timedelta(days=days)
        sliced = df[df["date"] >= cutoff].reset_index(drop=True)
        if len(sliced) >= 20:
            df = sliced

    meta = {}
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return df, meta


def fetch_market_data(
    symbol: str,
    period: str = "1y",
    interval: str = "1d",
    prefer_live: bool = True,
) -> Dict[str, Any]:
    sym = sanitize_symbol(symbol)
    if period not in VALID_PERIODS:
        period = "1y"
    if interval not in VALID_INTERVALS:
        interval = "1d"

    df = pd.DataFrame()
    meta: Dict[str, Any] = {}
    data_source = "yahoo_finance_live"

    if prefer_live:
        try:
            ticker = yf.Ticker(sym)
            raw_hist = ticker.history(period=period, interval=interval, auto_adjust=True)
            df = _normalize_yf_dataframe(raw_hist)
            if not df.empty:
                info: Dict[str, Any] = {}
                try:
                    fast = getattr(ticker, "fast_info", None)
                    if fast is not None:
                        info["currency"] = getattr(fast, "currency", None)
                        info["exchange"] = getattr(fast, "exchange", None)
                except Exception:
                    pass
                name, currency, exchange = _infer_currency_and_exchange(sym, info)
                last_updated = datetime.now(timezone.utc).isoformat()
                meta = {
                    "symbol": sym,
                    "name": name,
                    "currency": currency,
                    "exchange": exchange,
                    "last_updated": last_updated,
                }
                # Cache full 2y/5y dataset when possible or at least current fetch if >= 1y
                if period in {"1y", "2y", "5y", "max"}:
                    _save_dataset_cache(sym, df, meta)
        except Exception as exc:
            logger.warning(f"Yahoo Finance fetch failed for {sym}: {exc}")
            df = pd.DataFrame()

    if df.empty:
        try:
            df, cached_meta = _load_dataset_cache(sym, period)
            if not df.empty:
                data_source = "cached_yahoo_dataset"
                name, currency, exchange = _infer_currency_and_exchange(sym, cached_meta)
                meta = {
                    "symbol": sym,
                    "name": cached_meta.get("name", name),
                    "currency": cached_meta.get("currency", currency),
                    "exchange": cached_meta.get("exchange", exchange),
                    "last_updated": cached_meta.get("last_updated", datetime.now(timezone.utc).isoformat()),
                }
        except FileNotFoundError:
            pass

    if df.empty:
        raise ValueError(
            f"Unable to retrieve market data for '{sym}' from Yahoo Finance and no local cached dataset exists."
        )

    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else latest
    latest_price = round(float(latest["close"]), 2)
    previous_close = round(float(prev["close"]), 2)
    change = round(latest_price - previous_close, 2)
    change_pct = round((change / previous_close) * 100.0, 2) if previous_close else 0.0

    bars = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "open": round(float(row["open"]), 2),
            "high": round(float(row["high"]), 2),
            "low": round(float(row["low"]), 2),
            "close": round(float(row["close"]), 2),
            "volume": float(row["volume"]),
        }
        for _, row in df.iterrows()
    ]

    return {
        "symbol": sym,
        "name": meta.get("name", sym),
        "currency": meta.get("currency", "INR" if sym.endswith(".NS") else "USD"),
        "exchange": meta.get("exchange", "NSE" if sym.endswith(".NS") else "Yahoo Finance"),
        "period": period,
        "interval": interval,
        "data_source": data_source,
        "last_updated": meta.get("last_updated", datetime.now(timezone.utc).isoformat()),
        "latest_price": latest_price,
        "previous_close": previous_close,
        "change": change,
        "change_pct": change_pct,
        "day_high": round(float(latest["high"]), 2),
        "day_low": round(float(latest["low"]), 2),
        "volume": float(latest["volume"]),
        "dataframe": df,
        "bars": bars,
    }


def get_latest_quote(symbol: str) -> Dict[str, Any]:
    data = fetch_market_data(symbol, period="1mo", interval="1d")
    return {
        "symbol": data["symbol"],
        "name": data["name"],
        "currency": data["currency"],
        "latest_price": data["latest_price"],
        "previous_close": data["previous_close"],
        "change": data["change"],
        "change_pct": data["change_pct"],
        "volume": data["volume"],
        "data_source": data["data_source"],
    }


def get_watchlist_quotes(symbols: List[str] | None = None) -> List[Dict[str, Any]]:
    targets = symbols or settings.DEFAULT_SYMBOLS
    quotes = []
    for sym in targets:
        try:
            quotes.append(get_latest_quote(sym))
        except Exception as exc:
            logger.warning(f"Skipping watchlist symbol {sym}: {exc}")
    return quotes
