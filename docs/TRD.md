# Technical Requirements Document (TRD)
**Project:** QuantAgent AI — AI-Powered Trading Decision Agent  
**Architecture Style:** Modular Quantitative Backend + Dual UI Clients (React/Vite SPA & Streamlit App)

---

## 1. System Architecture

```text
+-----------------------------------+     +-----------------------------------+
|     React + Tailwind + Recharts   |     |   Streamlit Cloud App (8 Pages)   |
|       frontend/ (Port 5173)       |     |   streamlit_app.py (Port 8501)    |
+-----------------+-----------------+     +-----------------+-----------------+
                  | HTTP /api -> :8000                      | Direct Python Imports
                  v                                         v
+-----------------------------------------------------------------------------+
|                        FastAPI Application (backend/app)                    |
|  Routes: /market, /indicators, /agent/*, /portfolio, /trade, /backtest      |
+---------+--------------------+--------------------+-------------------------+
          |                    |                    |
+---------v--------+  +--------v---------+  +-------v-------------------------+
| Market Data Svc  |  | Random Forest ML |  | AI Trading Agent & Gemini API   |
| yfinance + CSV   |  | scikit-learn     |  | google-genai + Risk Gatekeeper  |
+------------------+  +------------------+  +-------+-------------------------+
                                                    |
                                            +-------v-------------------------+
                                            | SQLite Ledger & Backtester      |
                                            | datasets/paper_trading.db       |
                                            +---------------------------------+
```

---

## 2. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend (SPA)** | React 18, Vite 6, Tailwind CSS 3, Recharts 2, Lucide React | 8-page interactive trading terminal |
| **Frontend (Cloud)** | Streamlit `>=1.50.0`, Plotly `>=5.24.0` | Single-process deployment for `streamlit.app` |
| **Backend API** | Python 3.11+ (verified 3.14), FastAPI, Uvicorn, Pydantic v2 | Typed REST API & OpenAPI docs (`/docs`) |
| **Data & Indicators** | Pandas, NumPy, `yfinance` | OHLCV ingestion, cleaning, 18 causal features |
| **Machine Learning** | Scikit-Learn `RandomForestClassifier`, Joblib | 3-class (`BUY`, `HOLD`, `SELL`) probabilistic model |
| **AI Reasoning** | Google Gemini API (`google-genai`) | Natural-language evidence explanation |
| **Persistence** | SQLite (`sqlite3`) + CSV/JSON caches | Virtual paper portfolio, trades, settings, market cache |
| **Testing** | Pytest, FastAPI `TestClient`, Streamlit `AppTest` | Unit, anti-leakage, API, and UI smoke tests |

---

## 3. Data & Feature Engineering Specification

### 3.1 Market Data Normalization (`backend/app/services/market_data.py`)
- Input symbols sanitized via `^[A-Z0-9\.\-\^=]{1,24}$`.
- MultiIndex `yfinance` columns flattened; timestamps normalized to timezone-naive daily dates, sorted ascending, deduplicated on `date`, and filtered for `close > 0`.
- Live fetches for `1y+` periods persist CSV + metadata JSON snapshots into `backend/datasets/`. If `yfinance` fails, the service falls back strictly to cached Yahoo CSVs and sets `data_source = "cached_yahoo_dataset"`.

### 3.2 Causal Technical Indicators (`backend/app/services/indicators.py`)
All 18 `FEATURE_COLUMNS` at row $t$ are computed strictly from bars $\le t$:
- **Returns & Volatility:** `ret_1d`, `ret_3d`, `ret_5d`, `ret_10d`, `volatility_10d`, `volatility_20d`
- **Moving Average Ratios:** `price_to_sma20`, `price_to_sma50`, `sma20_to_sma50`, `ema12_to_ema26`
- **Momentum & Oscillators:** `rsi_14` (Wilder EWM smoothing $\alpha = 1/14$), `macd_norm` (`macd / close`), `macd_hist_norm` (`macd_hist / close`)
- **Volatility Envelopes & Price Action:** `bb_pct`, `bb_width`, `volume_ratio` (`volume / volume_sma_20`, clipped `[0, 10]`), `intraday_range`, `candle_body`

---

## 4. Machine Learning Specification (`backend/app/models/ml_model.py`)
- **Algorithm:** `RandomForestClassifier(n_estimators=300, max_depth=6, min_samples_leaf=20, min_samples_split=40, max_features="sqrt", class_weight={"BUY": 1.2, "HOLD": 0.9, "SELL": 1.5}, random_state=42)`
- **Target Labeling:** Forward 5-day return $r_{t \to t+5} = \frac{\text{Close}_{t+5}}{\text{Close}_t} - 1$:
  - $r \ge +1.8\%$ $\rightarrow$ `BUY`
  - $r \le -1.8\%$ $\rightarrow$ `SELL`
  - Otherwise $\rightarrow$ `HOLD`
- **Leakage Prevention:** Per-symbol chronological 80/20 split separated by a 5-bar embargo gap (`split_idx` to `split_idx + horizon_days`) so no training label overlaps test dates.
- **Artifacts:** Persisted to `backend/saved_models/rf_trading_model.joblib` and `backend/saved_models/model_metrics.json`.

---

## 5. Decision Engine & Risk Architecture

### 5.1 Signal Synthesis (`backend/app/agents/trading_agent.py`)
$$\text{composite} = 0.55 \cdot (P_{\text{BUY}} - P_{\text{SELL}}) + 0.45 \cdot \text{technical\_score}$$
- `BUY` if $\text{composite} \ge 0.20$ and $P_{\text{BUY}} \ge 0.34$
- `SELL` if $\text{composite} \le -0.20$ and $P_{\text{SELL}} \ge 0.34$
- Otherwise `HOLD`

### 5.2 Deterministic Risk Gatekeeper (`backend/app/risk/risk_manager.py`)
- Validates daily realized PnL against `-initial_balance * max_daily_loss_pct`.
- Computes position size bounded by `max_position_size_pct * confidence`, `max_portfolio_exposure_pct`, and `available_cash / (1 + transaction_cost_pct)`.
- Sets `stop_loss_price` and `take_profit_price`.
- Any block sets `approved = False` and forces `final_signal = HOLD`.

### 5.3 Gemini API Integration
- Uses `google.genai.Client(api_key=settings.GEMINI_API_KEY)` with ordered model fallback (`settings.GEMINI_MODEL` $\rightarrow$ `gemini-3.5-flash` $\rightarrow$ `gemini-3.8-flash` $\rightarrow$ `gemini-3.1-flash-lite`) and deterministic template fallback if unavailable.

---

## 6. Database Schema (`backend/datasets/paper_trading.db`)
- `account_state` (`id=1`, `virtual_currency`, `initial_balance`, `available_cash`, `realized_pnl`, `updated_at`)
- `positions` (`symbol` PK, `quantity`, `avg_buy_price`, `stop_loss_price`, `take_profit_price`, `updated_at`)
- `trades` (`id` AI PK, `timestamp`, `symbol`, `side`, `quantity`, `price`, `gross_amount`, `transaction_cost`, `net_amount`, `realized_pnl`, `order_source`, `stop_loss_price`, `take_profit_price`, `notes`)
- `risk_settings` (`id=1`, `default_stop_loss_pct`, `default_take_profit_pct`, `max_portfolio_exposure_pct`, `max_position_size_pct`, `max_daily_loss_pct`, `transaction_cost_pct`, `updated_at`)

---

## 7. FastAPI REST Endpoints
- `GET /health`
- `GET /watchlist`
- `GET /market/{symbol}`
- `GET /indicators/{symbol}`
- `POST /agent/analyze`
- `POST /agent/decision`
- `GET /portfolio`, `POST /portfolio/reset`
- `POST /trade`, `GET /trade/history`
- `POST /backtest`
- `GET /model/performance`, `POST /model/train`
- `GET /settings`, `PUT /settings`
