# QuantAgent AI — AI-Powered Trading Decision Agent & Paper Trading Terminal

An interactive, full-stack quantitative AI trading decision system and paper-trading simulator designed for academic AI & Machine Learning demonstrations.

> **Disclaimer:** This system operates exclusively on **simulated paper trading** with a virtual balance of ₹1,00,000. It does not connect to any real brokerage, does not execute real-money trades, and never promises or guarantees profits.

---

## 1. System Architecture

```text
+-------------------------------------------------------------------------+
|                       React + Tailwind + Recharts UI                    |
|  Dashboard | Market | AI Agent | Portfolio | Paper Trade | Backtest | ML |
+------------------------------------+------------------------------------+
                                     | REST / JSON (Vite Proxy -> :8000)
+------------------------------------v------------------------------------+
|                            FastAPI Backend                              |
|  Routes: /market, /indicators, /agent/*, /portfolio, /trade, /backtest  |
+--------+---------------------+---------------------+--------------------+
         |                     |                     |
+--------v--------+   +--------v--------+   +--------v--------------------+
| Yahoo Finance   |   | Random Forest   |   | Tool-Based AI Trading Agent |
| Data & Cache    |   | Classifier      |   | 10-Step Workflow + Gemini   |
| (yfinance + CSV)|   | (Scikit-Learn)  |   | Reasoning + Risk Guardrails |
+-----------------+   +-----------------+   +--------+--------------------+
                                                     |
                                            +--------v--------------------+
                                            | SQLite Paper Trading Ledger |
                                            | + Historical Backtester     |
                                            +-----------------------------+
```

### 10-Step AI Agent Workflow
1. **Collect Stock Market Data** — Fetches historical & latest OHLCV bars via `yfinance` (with local Yahoo CSV fallback cache when offline).
2. **Clean & Preprocess Data** — Normalizes columns, validates positive prices, removes missing values, and sorts chronologically.
3. **Calculate Technical Indicators** — Computes SMA(20/50), EMA(12/26), RSI(14), MACD(12,26,9), Bollinger Bands(20,2), and Volume Ratio.
4. **Analyze Market Trends** — Classifies trend regime (Bullish Uptrend, Bearish Downtrend, Consolidation) and aggregates technical signals.
5. **Generate ML Predictions** — Evaluates a leak-free `RandomForestClassifier` trained on scale-invariant technical features to output `BUY`, `HOLD`, and `SELL` probabilities.
6. **Evaluate Risk & Trading Conditions** — Applies deterministic guardrails: stop-loss, take-profit, risk/reward ratio, position sizing, max portfolio exposure, and daily simulated loss circuit breaker.
7. **Produce BUY / SELL / HOLD Signal** — Synthesizes ML probabilities + technical score, strictly respecting risk blocks (Gemini never overrides risk controls).
8. **Explain Decision in Natural Language** — Uses the **Gemini API** (`google-genai`) grounded strictly in computed JSON evidence (with automatic deterministic fallback if `GEMINI_API_KEY` is not set).
9. **Execute Simulated Trade** — Places simulated paper orders into SQLite ledger with realistic transaction fees.
10. **Monitor Portfolio Performance** — Updates holdings, available virtual cash, realized/unrealized PnL, and exposure metrics.

---

## 2. Project Structure

```text
ai-trading-agent/
├── frontend/
│   ├── src/
│   │   ├── components/       # Layout, SignalBadge, StatCard
│   │   ├── pages/            # 8 interactive terminal pages
│   │   └── services/         # FastAPI client
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI entrypoint
│   │   ├── config.py         # Environment & risk defaults
│   │   ├── routes/           # API routers
│   │   ├── agents/           # 10-step AI trading agent + Gemini explainer
│   │   ├── models/           # Pydantic schemas + Random Forest classifier
│   │   ├── services/         # yfinance market feed, indicators, paper ledger
│   │   ├── strategies/       # Leak-free historical backtesting engine
│   │   ├── risk/             # Deterministic risk management engine
│   │   └── utils/            # Logging utilities
│   ├── datasets/             # Cached Yahoo Finance CSVs & SQLite paper DB
│   ├── saved_models/         # Trained Random Forest joblib + metrics JSON
│   ├── tests/                # Pytest suite
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

---

## 3. Installation & Running Locally

### Prerequisites
- Python 3.11+ (tested on Python 3.14)
- Node.js 18+ and npm

### Backend Setup
```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # On Linux/macOS: cp .env.example .env
```
Edit `backend/.env` and optionally set your Gemini API key:
```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```
Start the FastAPI backend:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 4. Machine Learning & Leakage Prevention

- **Features (`t`)**: Strictly causal returns (`1d`, `3d`, `5d`, `10d`), rolling volatility (`10d`, `20d`), price/SMA ratios, EMA spread, Wilder RSI(14), normalized MACD & histogram, Bollinger `%B` and width, volume ratio, intraday range, and candle body.
- **Chronological Split**: For each training stock, the earliest 80% of trading days form the training set and the latest 20% form the test set, separated by a `horizon_days` embargo gap so forward labels never overlap across the train/test boundary.
- **Backtesting**: Signals computed at bar `t` close are executed at bar `t+1` open with configurable transaction costs, stop-loss, and take-profit rules.

---

## 5. Backend API Endpoints

- `GET /health` — Service, model, database, and Gemini status
- `GET /watchlist` — Multi-symbol latest quotes
- `GET /market/{symbol}` — Historical OHLCV data & latest quote
- `GET /indicators/{symbol}` — Technical indicators & signal diagnostics
- `POST /agent/analyze` — Run full 10-step analysis without placing a trade
- `POST /agent/decision` — Run 10-step analysis and optionally execute simulated paper trade
- `GET /portfolio` — Portfolio valuation, cash, holdings, and PnL
- `POST /portfolio/reset` — Reset virtual paper account to ₹1,00,000
- `POST /trade` — Execute manual simulated BUY or SELL order
- `GET /trade/history` — Transaction ledger history
- `POST /backtest` — Run leak-free historical strategy backtest vs Buy & Hold
- `GET /model/performance` — Random Forest accuracy, precision, recall, F1, confusion matrix, feature importances
- `POST /model/train` — Retrain Random Forest model on historical datasets
- `GET /settings` & `PUT /settings` — View and update risk management guardrails

---

## 6. Running Tests

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
