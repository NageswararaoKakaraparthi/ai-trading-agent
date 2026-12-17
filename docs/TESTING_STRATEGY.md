# Testing Strategy
**Project:** QuantAgent AI — AI-Powered Trading Decision Agent

---

## 1. Testing Objectives
1. Guarantee **zero look-ahead bias / data leakage** in indicator feature engineering, ML training splits, and historical backtesting.
2. Validate **deterministic risk management** (exposure limits, insufficient cash, daily loss limits, short-sell blocks).
3. Verify **paper trading accounting** accuracy (cash debits/credits, transaction costs, weighted average cost basis, realized/unrealized PnL).
4. Ensure **API contract integrity** across all FastAPI routes and **UI stability** across both React and Streamlit frontends.
5. Guard against accidental **secret leakage** (`.env` / `GEMINI_API_KEY`) prior to Git commits.

---

## 2. Test Layers & Suites

### 2.1 Unit & Anti-Leakage Tests (`backend/tests/test_backend.py`)
| Test Case | Scope | Verification Criteria |
| :--- | :--- | :--- |
| `test_technical_indicators_and_no_future_leakage` | `indicators.py` | Feature values at row `99` on full 120-bar frame match row `99` on truncated 100-bar frame within `1e-9` tolerance; 6 indicator summaries returned; score in `[-1, 1]`. |
| `test_paper_trading_buy_sell_and_risk_limits` | `paper_trading.py` | Initial ₹1,00,000 balance, BUY debit + transaction fee, partial SELL positive realized PnL, and `ValueError` raised when selling more shares than held. |
| `test_risk_manager_blocks_overexposure_and_short_sell` | `risk_manager.py` | Blocks BUY when portfolio exposure exceeds `max_portfolio_exposure_pct` (90% > 80%) and blocks SELL when holding 0 shares. |

### 2.2 FastAPI Integration Tests (`backend/tests/test_backend.py`)
| Test Case | Endpoints Covered | Verification Criteria |
| :--- | :--- | :--- |
| `test_api_health_and_settings_endpoints` | `GET /health`, `GET /settings` | HTTP `200`, `status == "ok"`, `risk_settings` object present. |
| `test_full_end_to_end_market_agent_backtest_endpoints` | `GET /market/{symbol}`, `GET /indicators/{symbol}`, `GET /model/performance`, `POST /agent/analyze`, `POST /backtest` | Valid OHLCV bars (`>50`), 6 indicator signals, non-zero ML test sample metrics, 10-step agent workflow (`BUY`/`SELL`/`HOLD`), and non-empty backtest equity curve + Sharpe ratio. |

### 2.3 Live Full-Stack Smoke Test (FastAPI + Vite Proxy)
- Verify Vite `/api` proxy routes cleanly to Uvicorn `:8000` for `/api/health`, `/api/market/RELIANCE.NS`, `/api/indicators/RELIANCE.NS`, `/api/agent/analyze`, `/api/trade`, `/api/portfolio`, `/api/trade/history`, `/api/backtest`, `/api/model/performance`, and `/api/portfolio/reset`.
- Confirm Gemini reasoning returns `gemini_configured: true` and `reasoning_source` reports `gemini_api (...)` (with automatic fallback verified on simulated `404`/`503` errors).

### 2.4 Frontend Build & Streamlit UI Verification
- **React Production Build:** Run `npm run build` in `frontend/` and assert exit code `0` with bundled `dist/` assets.
- **Streamlit Headless `AppTest`:** Execute `AppTest.from_file('streamlit_app.py')` and navigate across all 8 pages (`Dashboard`, `Market Analysis`, `AI Trading Agent`, `Portfolio Management`, `Paper Trading`, `Backtesting`, `Model Performance`, `Settings`), asserting zero unhandled exceptions (`not at.exception`).

### 2.5 Security & Secret Hygiene Check
- Before pushing to GitHub, run `git status` and `git grep` to confirm `backend/.env`, `.streamlit/secrets.toml`, `.venv/`, `node_modules/`, and `paper_trading.db` are excluded from version control.

---

## 3. Execution Commands

```powershell
# 1. Backend unit + API integration tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# 2. Frontend production build check
cd ..\frontend
npm run build

# 3. Streamlit 8-page headless verification
cd ..
.\backend\.venv\Scripts\python.exe -c "from streamlit.testing.v1 import AppTest; at = AppTest.from_file('streamlit_app.py', default_timeout=30).run(); assert not at.exception"
```
