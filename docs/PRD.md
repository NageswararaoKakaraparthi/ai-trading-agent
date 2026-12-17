# Product Requirements Document (PRD)
**Project:** QuantAgent AI — AI-Powered Trading Decision Agent & Paper Trading Terminal  
**Version:** 1.0  
**Target Use Case:** Academic AI & Machine Learning Project Demonstration (Simulated Paper Trading Only)

---

## 1. Executive Summary
QuantAgent AI is an interactive, explainable AI trading decision and simulation platform. It combines real historical and latest market data (`yfinance`), quantitative technical indicators, a leak-free `RandomForestClassifier`, deterministic risk management guardrails, Gemini API natural-language reasoning, a ₹1,00,000 paper trading simulator, and a historical backtesting engine.

> **Core Safety & Compliance Principle:** All trades are 100% simulated paper trades starting with ₹1,00,000 virtual capital. The platform never connects to a real brokerage, never executes real-money orders, and never promises or guarantees profits.

---

## 2. Problem Statement
Retail learners and academic AI/ML demonstrations often struggle with:
1. Black-box trading models that emit signals without explaining *why*.
2. ML pipelines that suffer from look-ahead bias / data leakage, producing inflated metrics.
3. Missing risk controls (position sizing, stop-loss, exposure caps, daily loss limits).
4. Lack of an end-to-end interactive environment connecting market data, ML inference, LLM explanations, paper trading, and historical backtesting.

---

## 3. Target Personas
- **AI / ML Student & Presenter:** Demonstrates feature engineering, chronological train/test validation, confusion matrices, and tool-orchestrated LLM explanations.
- **Academic Evaluator / Reviewer:** Inspects anti-leakage guarantees, risk guardrails, realistic transaction costs, and strategy vs. Buy & Hold comparisons.
- **Simulated Paper Trader:** Explores market charts, runs the AI agent on NSE/NASDAQ stocks, places virtual trades, and tracks portfolio PnL.

---

## 4. Product Scope & Functional Requirements

### 4.1 Market Data & Technical Analysis
- Retrieve historical & latest OHLCV data via Yahoo Finance (`yfinance`), with local cached CSV fallback (`backend/datasets/`) when offline—never fabricating prices.
- Support NSE presets (`RELIANCE.NS`, `TCS.NS`, `INFY.NS`, `HDFCBANK.NS`, `ICICIBANK.NS`, `SBIN.NS`), US presets (`AAPL`, `MSFT`), and custom tickers.
- Compute and visualize:
  - Simple Moving Averages (`SMA 20`, `SMA 50`)
  - Exponential Moving Averages (`EMA 12`, `EMA 26`)
  - Wilder Relative Strength Index (`RSI 14`)
  - MACD (`12, 26, 9` line, signal, histogram)
  - Bollinger Bands (`20, 2` upper, middle, lower, `%B`)
  - Volume analysis (`volume_sma_20`, `volume_ratio`)

### 4.2 Machine Learning Prediction Engine
- Train a 3-class `RandomForestClassifier` predicting `BUY`, `HOLD`, or `SELL` over a 5-trading-day horizon (`±1.8%` threshold).
- Enforce strict chronological 80/20 splitting with an embargo gap equal to the prediction horizon.
- Expose class probabilities, accuracy, macro/weighted precision, recall, F1-score, confusion matrix, and Gini feature importances.

### 4.3 AI Trading Agent (10-Step Workflow)
1. Collect stock market data.
2. Clean and preprocess OHLCV bars.
3. Calculate technical indicators.
4. Analyze market trend regime (`Bullish Uptrend`, `Bearish Downtrend`, `Sideways / Consolidation`, etc.).
5. Generate Random Forest prediction probabilities.
6. Evaluate deterministic risk controls.
7. Produce final `BUY`, `SELL`, or `HOLD` signal (risk blocks downgrade actionable signals to `HOLD`).
8. Generate natural-language explanation via Gemini API (`google-genai`) grounded strictly in computed JSON evidence, with deterministic fallback.
9. Execute simulated paper trade (when requested and risk-approved).
10. Update and monitor portfolio performance.

### 4.4 Risk Management Guardrails
- Default Stop-Loss (`3%`) and Take-Profit (`6%`) with Risk/Reward ratio checks (`>= 1.5:1` recommended).
- Confidence-scaled position sizing bounded by `max_position_size_pct` (`25%`) and `max_portfolio_exposure_pct` (`80%`).
- Max daily simulated loss circuit breaker (`5%` of initial ₹1,00,000 balance).
- Short-selling disabled (cannot `SELL` unheld shares).
- Gemini LLM **cannot** invent market data or override deterministic risk blocks.

### 4.5 Paper Trading Simulator & Portfolio Management
- Starting virtual balance: **₹1,00,000.00**.
- Persistent SQLite ledger tracking cash, active holdings, average buy price, unrealized PnL, realized PnL, transaction costs (`0.1%`), and full trade history.
- Ability to close positions and reset the virtual account back to ₹1,00,000.

### 4.6 Historical Backtesting Engine
- Strategies: `ai_hybrid` (ML + Technical), `ml_only` (Random Forest), `technical_momentum` (SMA/EMA/RSI/MACD).
- Leak-free simulation: signals from bar $t$ close execute at bar $t+1$ open; intraday high/low checks stop-loss and take-profit.
- Metrics: Cumulative Return %, Buy & Hold Return %, Excess Return %, Max Drawdown %, Win Rate %, Annualized Sharpe Ratio, and trade-by-trade log.

### 4.7 Required Application Pages (8 Pages)
1. **Dashboard** — Portfolio KPIs, price/SMA chart, AI quick signal, technical snapshot, watchlist, recent trades.
2. **Market Analysis** — Interactive price + Bollinger Bands, RSI(14), MACD, Volume, and indicator diagnostics.
3. **AI Trading Agent** — 10-step workflow trace, ML probabilities, Risk Gatekeeper, Gemini reasoning, and trade execution.
4. **Portfolio Management** — Capital allocation chart, active holdings, unrealized/realized PnL, close/reset actions.
5. **Paper Trading** — Simulated BUY/SELL order ticket with fee preview and transaction history ledger.
6. **Backtesting** — Strategy configuration, equity curve vs. Buy & Hold, drawdown chart, and executed trades.
7. **Model Performance** — Accuracy, Precision, Recall, F1, Confusion Matrix, Feature Importances, and Retrain button.
8. **Settings** — Configurable risk guardrails and Gemini / safety status.

---

## 5. Non-Functional Requirements
- **Accuracy & Honesty:** Zero fabricated prices or performance metrics; explicit `data_source` and `reasoning_source` attribution.
- **Usability:** Dark-navy quantitative terminal UI (`#060b16` background, blue/emerald/rose accents), responsive layout.
- **Dual Deployment Support:** Full React + FastAPI stack for local full-stack runs, plus a unified 8-page Streamlit entrypoint (`streamlit_app.py`) for Streamlit Community Cloud (`streamlit.app`).
