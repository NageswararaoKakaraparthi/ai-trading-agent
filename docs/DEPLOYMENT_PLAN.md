# Deployment Plan
**Project:** QuantAgent AI — AI-Powered Trading Decision Agent

---

## 1. Deployment Modes
QuantAgent AI supports two deployment topologies from the same repository:
1. **Streamlit Community Cloud (`share.streamlit.io` / `streamlit.app`)** — Recommended for instant, zero-cost public academic demo hosting.
2. **Local Full-Stack Deployment (FastAPI + React/Vite)** — Recommended for full REST API + React SPA demonstrations.

---

## 2. Option A: Streamlit Community Cloud (`streamlit.app`)

### 2.1 Prerequisites
- GitHub repository containing `main` branch with:
  - `streamlit_app.py` (root entrypoint)
  - `requirements.txt` (root dependencies)
  - `.streamlit/config.toml` (dark theme)
  - `backend/app/`, `backend/datasets/*.csv`, `backend/saved_models/`
- Valid Google Gemini API key (`GEMINI_API_KEY`).

### 2.2 Step-by-Step Deployment
1. **Push Repository to GitHub**
   ```powershell
   cd "c:\Users\DELL\Downloads\ai-trading-agent"
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   git push -u origin main
   ```
2. **Create App on Streamlit Cloud**
   - Sign in to [share.streamlit.io](https://share.streamlit.io).
   - Click **New app**.
   - Set **Repository** = `<your-username>/<your-repo-name>`, **Branch** = `main`, **Main file path** = `streamlit_app.py`.
3. **Configure Secrets**
   - Open **Advanced settings → Secrets** and add:
     ```toml
     GEMINI_API_KEY = "your_actual_gemini_api_key"
     GEMINI_MODEL = "gemini-3.5-flash-lite"
     ```
4. **Deploy & Verify**
   - Click **Deploy** and wait for dependency installation.
   - Verify the sidebar shows `ML Model: RF READY` and `Gemini AI: CONNECTED`.
   - Test **AI Trading Agent** on `RELIANCE.NS`, run a **Backtest**, and place a simulated paper trade.

### 2.3 Cloud Runtime Notes
- **Persistence:** On Streamlit Community Cloud, container filesystems are ephemeral across app sleeps/reboots—the SQLite paper trading ledger (`backend/datasets/paper_trading.db`) resets to ₹1,00,000 when the container rebuilds.
- **Market Data Resilience:** Pre-cached Yahoo Finance CSVs in `backend/datasets/` are committed to the repo so the app still functions cleanly if Yahoo Finance rate-limits cloud IPs.

---

## 3. Option B: Local Full-Stack Deployment (FastAPI + React)

### 3.1 Backend Service (`Port 8000`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Add GEMINI_API_KEY inside backend/.env
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3.2 Frontend Service (`Port 5173`)
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
Access the React terminal at `http://127.0.0.1:5173` and FastAPI Swagger docs at `http://127.0.0.1:8000/docs`.

---

## 4. Post-Deployment Checklist & Rollback
- **Health Check:** Confirm `GET /health` returns `status: "ok"`, `model_loaded: true`, `database_ready: true`.
- **Secret Rotation:** Never store real keys in `.env.example` or committed files; rotate `GEMINI_API_KEY` immediately in Google AI Studio if exposed.
- **Rollback:** On `streamlit.app`, revert the problematic commit on `main` (`git revert <commit>` + `git push`) and trigger **Reboot app** from the Streamlit Cloud menu.
