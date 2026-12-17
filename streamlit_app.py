import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add backend/ to sys.path so we reuse the exact backend modules directly
ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Bridge Streamlit Cloud Secrets into environment before importing settings
try:
    for secret_key in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        if secret_key in st.secrets and not os.environ.get(secret_key):
            os.environ[secret_key] = str(st.secrets[secret_key])
except Exception:
    pass

from app.agents.trading_agent import ai_trading_agent  # noqa: E402
from app.config import settings  # noqa: E402
from app.models.ml_model import trading_ml_model  # noqa: E402
from app.models.schemas import OrderSide, RiskSettingsUpdate  # noqa: E402
from app.services.indicators import (  # noqa: E402
    compute_technical_indicators,
    format_indicator_series,
    summarize_technical_signals,
)
from app.services.market_data import fetch_market_data, get_watchlist_quotes  # noqa: E402
from app.services.paper_trading import paper_trading_service  # noqa: E402
from app.strategies.backtester import run_backtest  # noqa: E402

# Sync runtime settings with any bridged Streamlit secrets
if os.environ.get("GEMINI_API_KEY") and not settings.GEMINI_API_KEY:
    settings.GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
if os.environ.get("GEMINI_MODEL"):
    settings.GEMINI_MODEL = os.environ["GEMINI_MODEL"]

st.set_page_config(
    page_title="QuantAgent AI — Trading Decision Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark Navy Financial Terminal Styling
st.markdown(
    """
    <style>
    .stApp { background-color: #060b16; color: #e2e8f0; }
    section[data-testid="stSidebar"] { background-color: #0a1120; border-right: 1px solid #1e293b; }
    div[data-testid="stMetric"] {
        background-color: #0c1425;
        border: 1px solid #1e293b;
        border-radius: 10px;
        padding: 12px 16px;
    }
    .signal-pill {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 700;
        font-family: monospace;
        font-size: 0.85rem;
    }
    .sig-BUY { background: rgba(16,185,129,0.18); color: #34d399; border: 1px solid rgba(16,185,129,0.45); }
    .sig-SELL { background: rgba(244,63,94,0.18); color: #fb7185; border: 1px solid rgba(244,63,94,0.45); }
    .sig-HOLD { background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.45); }
    </style>
    """,
    unsafe_allow_html=True,
)

PRESET_SYMBOLS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "AAPL",
    "MSFT",
]

PAGES = [
    "Dashboard",
    "Market Analysis",
    "AI Trading Agent",
    "Portfolio Management",
    "Paper Trading",
    "Backtesting",
    "Model Performance",
    "Settings",
]


def fmt_curr(val: float, currency: str = "INR") -> str:
    prefix = "$" if currency == "USD" else "₹"
    return f"{prefix}{val:,.2f}"


def fmt_signed(val: float, currency: str = "INR") -> str:
    sign = "+" if val > 0 else "-" if val < 0 else ""
    return f"{sign}{fmt_curr(abs(val), currency)}"


def signal_badge(sig: str) -> str:
    s = str(sig).upper()
    return f'<span class="signal-pill sig-{s}">{s}</span>'


@st.cache_data(ttl=120, show_spinner=False)
def cached_market_and_indicators(symbol: str, period: str):
    mkt = fetch_market_data(symbol, period=period, interval="1d")
    ind_df = compute_technical_indicators(mkt["dataframe"])
    regime, tech_score, tech_bias, signals = summarize_technical_signals(ind_df)
    series = format_indicator_series(ind_df, limit=180)
    return {
        "market": {k: v for k, v in mkt.items() if k != "dataframe"},
        "regime": regime,
        "technical_score": tech_score,
        "technical_bias": tech_bias.value,
        "signals": [
            {
                "name": s["name"],
                "value": s["value"],
                "signal": s["signal"].value,
                "detail": s["detail"],
            }
            for s in signals
        ],
        "series": series,
    }


@st.cache_data(ttl=180, show_spinner=False)
def cached_watchlist():
    return get_watchlist_quotes(PRESET_SYMBOLS)


def plotly_layout(fig, height: int = 340, title: str = ""):
    fig.update_layout(
        title=title,
        height=height,
        template="plotly_dark",
        paper_bgcolor="#0c1425",
        plot_bgcolor="#060b16",
        margin=dict(l=16, r=16, t=38 if title else 16, b=16),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        font=dict(color="#cbd5e1", size=12),
    )
    fig.update_xaxes(gridcolor="#1e293b")
    fig.update_yaxes(gridcolor="#1e293b")
    return fig


# Ensure ML model is loaded/trained once
trading_ml_model.ensure_trained()

# Sidebar Navigation & Global Controls
with st.sidebar:
    st.markdown("### 📈 QuantAgent AI")
    st.caption("AI Trading Decision Terminal · Paper Trading Only")

    page = st.radio("Navigation", PAGES, label_visibility="collapsed")

    st.divider()
    preset = st.selectbox("Select Watchlist Symbol", PRESET_SYMBOLS, index=0)
    custom_sym = st.text_input("Or Enter Custom Ticker", value=preset).strip().upper()
    selected_symbol = custom_sym or preset
    period = st.selectbox("Market Lookback", ["3mo", "6mo", "1y", "2y"], index=2)

    if st.button("🔄 Refresh Market Cache", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    gemini_ok = bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your_gemini_api_key_here")
    st.markdown(
        f"""
        **System Status**
        - ML Model: `{'RF READY' if trading_ml_model.is_loaded() else 'NOT LOADED'}`
        - Gemini AI: `{'CONNECTED' if gemini_ok else 'FALLBACK'}`
        - Mode: `Simulated Paper Trading`
        """
    )
    st.info("Simulated ₹1,00,000 virtual portfolio. Never connects to real brokerages or promises profits.")

# Load active data
portfolio = paper_trading_service.get_portfolio()
risk_settings = paper_trading_service.get_risk_settings()

try:
    bundle = cached_market_and_indicators(selected_symbol, period)
    mkt = bundle["market"]
    series_df = pd.DataFrame(bundle["series"])
except Exception as exc:
    st.error(f"Could not load market data for `{selected_symbol}`: {exc}")
    st.stop()


# ==============================================================================
# PAGE 1: DASHBOARD
# ==============================================================================
if page == "Dashboard":
    st.title("Trading Command Dashboard")
    st.caption(f"{mkt['name']} ({mkt['symbol']}) · Source: `{mkt['data_source']}`")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Portfolio Value",
        fmt_curr(portfolio["total_portfolio_value"]),
        f"{portfolio['total_pnl_pct']:+.2f}%",
    )
    c2.metric(
        "Available Balance",
        fmt_curr(portfolio["available_cash"]),
        f"Exposure {portfolio['exposure_pct']:.1f}%",
    )
    c3.metric(
        "Total Profit / Loss",
        fmt_signed(portfolio["total_pnl"]),
        f"Realized {fmt_signed(portfolio['realized_pnl'])}",
    )
    c4.metric(
        "Active Positions",
        str(len(portfolio["active_positions"])),
        f"Holdings {fmt_curr(portfolio['holdings_value'])}",
    )

    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader(
            f"{mkt['symbol']} — {fmt_curr(mkt['latest_price'], mkt['currency'])} ({mkt['change_pct']:+.2f}%)"
        )
        tail_df = series_df.tail(90)
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=tail_df["date"],
                y=tail_df["close"],
                name="Close",
                mode="lines",
                fill="tozeroy",
                line=dict(color="#3b82f6", width=2),
                fillcolor="rgba(59,130,246,0.18)",
            )
        )
        fig.add_trace(
            go.Scatter(x=tail_df["date"], y=tail_df["sma_20"], name="SMA 20", line=dict(color="#10b981", width=1.5))
        )
        fig.add_trace(
            go.Scatter(x=tail_df["date"], y=tail_df["sma_50"], name="SMA 50", line=dict(color="#f59e0b", width=1.5))
        )
        st.plotly_chart(plotly_layout(fig, height=340), use_container_width=True)

    with col_right:
        st.subheader("AI Agent Quick Signal")
        if st.button(f"🤖 Run AI Agent on {selected_symbol}", type="primary", use_container_width=True):
            with st.spinner("Running 10-step AI trading pipeline..."):
                st.session_state["last_agent_decision"] = ai_trading_agent.run_pipeline(
                    symbol=selected_symbol, period=period, execute_paper_trade=False
                )

        dec = st.session_state.get("last_agent_decision")
        if dec and dec.symbol == selected_symbol:
            st.markdown(signal_badge(dec.signal.value), unsafe_allow_html=True)
            st.markdown(
                f"**Confidence:** `{dec.confidence * 100:.1f}%` · **Regime:** `{dec.trend_regime}`\n\n"
                f"**Stop-Loss:** {fmt_curr(dec.risk_assessment.stop_loss_price, dec.currency)} · "
                f"**Take-Profit:** {fmt_curr(dec.risk_assessment.take_profit_price, dec.currency)}"
            )
            st.caption(f"Reasoning via `{dec.reasoning_source}`")
            st.write(dec.explanation[:450] + ("..." if len(dec.explanation) > 450 else ""))
        else:
            st.info(f"Click **Run AI Agent on {selected_symbol}** to generate ML + Gemini decision.")

    st.subheader("Technical Indicator Snapshot & Watchlist")
    w_left, w_right = st.columns(2)
    with w_left:
        st.dataframe(pd.DataFrame(bundle["signals"])[["name", "value", "signal"]], use_container_width=True, hide_index=True)
    with w_right:
        wl = cached_watchlist()
        if wl:
            wl_df = pd.DataFrame(wl)[["symbol", "latest_price", "change_pct", "currency"]]
            st.dataframe(wl_df, use_container_width=True, hide_index=True)

    st.subheader("Recent Trading Activity")
    if portfolio["recent_trades"]:
        st.dataframe(pd.DataFrame(portfolio["recent_trades"]), use_container_width=True, hide_index=True)
    else:
        st.caption("No simulated trades yet. Use AI Trading Agent or Paper Trading to place virtual orders.")


# ==============================================================================
# PAGE 2: MARKET ANALYSIS
# ==============================================================================
elif page == "Market Analysis":
    st.title(f"Market & Technical Analysis — {selected_symbol}")
    st.markdown(
        f"**Trend Regime:** `{bundle['regime']}` · **Technical Score:** `{bundle['technical_score']:+.3f}` · "
        f"Overall Bias: {signal_badge(bundle['technical_bias'])}",
        unsafe_allow_html=True,
    )

    fig_price = go.Figure()
    fig_price.add_trace(go.Scatter(x=series_df["date"], y=series_df["close"], name="Close", line=dict(color="#3b82f6", width=2)))
    fig_price.add_trace(go.Scatter(x=series_df["date"], y=series_df["sma_20"], name="SMA 20", line=dict(color="#10b981")))
    fig_price.add_trace(go.Scatter(x=series_df["date"], y=series_df["sma_50"], name="SMA 50", line=dict(color="#f59e0b")))
    fig_price.add_trace(go.Scatter(x=series_df["date"], y=series_df["bb_upper"], name="BB Upper", line=dict(color="#64748b", dash="dot")))
    fig_price.add_trace(go.Scatter(x=series_df["date"], y=series_df["bb_lower"], name="BB Lower", line=dict(color="#64748b", dash="dot")))
    st.plotly_chart(plotly_layout(fig_price, height=360, title="Price, SMAs & Bollinger Bands (20,2)"), use_container_width=True)

    r_col, m_col = st.columns(2)
    with r_col:
        fig_rsi = go.Figure()
        fig_rsi.add_trace(go.Scatter(x=series_df["date"], y=series_df["rsi_14"], name="RSI (14)", line=dict(color="#a855f7", width=2)))
        fig_rsi.add_hline(y=70, line_dash="dash", line_color="#ef4444")
        fig_rsi.add_hline(y=30, line_dash="dash", line_color="#10b981")
        fig_rsi.update_yaxes(range=[0, 100])
        st.plotly_chart(plotly_layout(fig_rsi, height=280, title="RSI (14)"), use_container_width=True)

    with m_col:
        fig_macd = go.Figure()
        fig_macd.add_trace(go.Bar(x=series_df["date"], y=series_df["macd_hist"], name="Histogram", marker_color="#3b82f6", opacity=0.55))
        fig_macd.add_trace(go.Scatter(x=series_df["date"], y=series_df["macd"], name="MACD", line=dict(color="#10b981")))
        fig_macd.add_trace(go.Scatter(x=series_df["date"], y=series_df["macd_signal"], name="Signal", line=dict(color="#f59e0b")))
        st.plotly_chart(plotly_layout(fig_macd, height=280, title="MACD (12, 26, 9)"), use_container_width=True)

    v_col, d_col = st.columns(2)
    with v_col:
        fig_vol = go.Figure()
        fig_vol.add_trace(go.Bar(x=series_df["date"].tail(60), y=series_df["volume"].tail(60), name="Volume", marker_color="#0ea5e9"))
        st.plotly_chart(plotly_layout(fig_vol, height=260, title="Volume (Last 60 Bars)"), use_container_width=True)
    with d_col:
        st.subheader("Indicator Diagnostics")
        st.dataframe(pd.DataFrame(bundle["signals"]), use_container_width=True, hide_index=True)


# ==============================================================================
# PAGE 3: AI TRADING AGENT
# ==============================================================================
elif page == "AI Trading Agent":
    st.title("AI Trading Agent Decision Engine")
    st.caption("10-step pipeline: Data -> Indicators -> Trend -> Random Forest -> Risk Gatekeeper -> Gemini Reasoning -> Paper Trade")

    act1, act2, act3 = st.columns([1, 1, 1])
    with act1:
        custom_qty = st.number_input("Optional Order Quantity (0 = Auto Risk Size)", min_value=0, max_value=10000, value=0)
    with act2:
        st.write("")
        run_only = st.button(f"✨ Analyze {selected_symbol}", type="primary", use_container_width=True)
    with act3:
        st.write("")
        run_and_trade = st.button("⚡ Analyze & Execute Paper Trade", use_container_width=True)

    if run_only or run_and_trade:
        with st.spinner("Executing 10-step AI trading agent workflow..."):
            try:
                dec = ai_trading_agent.run_pipeline(
                    symbol=selected_symbol,
                    period=period,
                    execute_paper_trade=run_and_trade,
                    requested_quantity=int(custom_qty) if custom_qty > 0 else None,
                )
                st.session_state["last_agent_decision"] = dec
                if dec.executed_trade:
                    st.success(
                        f"Executed simulated {dec.executed_trade['side']} {dec.executed_trade['quantity']} "
                        f"{dec.executed_trade['symbol']} @ {fmt_curr(dec.executed_trade['price'], dec.currency)}"
                    )
                elif run_and_trade:
                    st.warning(f"No order placed (Final Signal: {dec.signal.value}, Risk Approved: {dec.risk_assessment.approved}).")
            except Exception as exc:
                st.error(f"Agent error: {exc}")

    dec = st.session_state.get("last_agent_decision")
    if dec:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Final Signal", dec.signal.value, f"Raw: {dec.raw_model_signal.value}")
        m2.metric("Confidence", f"{dec.confidence * 100:.1f}%", dec.trend_regime)
        m3.metric("Stop-Loss", fmt_curr(dec.risk_assessment.stop_loss_price, dec.currency), f"R:R {dec.risk_assessment.risk_reward_ratio}:1")
        m4.metric("Take-Profit", fmt_curr(dec.risk_assessment.take_profit_price, dec.currency), f"Rec Qty: {dec.risk_assessment.recommended_quantity}")

        p_col, r_col, e_col = st.columns([1, 1, 1.4])
        with p_col:
            st.subheader("ML Class Probabilities")
            prob_df = pd.DataFrame(
                [{"Class": k, "Probability": v * 100.0} for k, v in dec.ml_prediction.probabilities.items()]
            )
            fig_p = px.bar(prob_df, x="Class", y="Probability", color="Class", color_discrete_map={"BUY": "#10b981", "HOLD": "#f59e0b", "SELL": "#ef4444"})
            st.plotly_chart(plotly_layout(fig_p, height=260), use_container_width=True)

        with r_col:
            st.subheader("Risk Gatekeeper")
            ra = dec.risk_assessment
            st.write(f"- **Risk Level:** `{ra.risk_level}`")
            st.write(f"- **Approved:** `{ra.approved}`")
            st.write(f"- **Est. Order Value:** {fmt_curr(ra.estimated_order_value, dec.currency)}")
            st.write(f"- **Exposure (Curr → Proj):** `{ra.portfolio_exposure_pct}% → {ra.projected_exposure_pct}%`")
            for b in ra.blocks:
                st.error(f"BLOCK: {b}")
            for w in ra.warnings:
                st.warning(f"WARN: {w}")

        with e_col:
            st.subheader("Natural Language Explanation")
            st.caption(f"Source: `{dec.reasoning_source}`")
            st.markdown(dec.explanation)

        st.subheader("10-Step Workflow Trace")
        st.dataframe(
            pd.DataFrame([s.model_dump() for s in dec.workflow_steps]),
            use_container_width=True,
            hide_index=True,
        )


# ==============================================================================
# PAGE 4: PORTFOLIO MANAGEMENT
# ==============================================================================
elif page == "Portfolio Management":
    st.title("Portfolio Management")
    col_h1, col_h2 = st.columns([3, 1])
    with col_h1:
        st.caption("Track virtual cash, equity exposure, unrealized/realized PnL, and active positions")
    with col_h2:
        if st.button("🔄 Reset Virtual Account (₹1,00,000)", use_container_width=True):
            paper_trading_service.reset_account()
            st.success("Virtual account reset to ₹1,00,000.00.")
            st.rerun()

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Total Value", fmt_curr(portfolio["total_portfolio_value"]))
    p2.metric("Available Cash", fmt_curr(portfolio["available_cash"]))
    p3.metric("Unrealized PnL", fmt_signed(portfolio["unrealized_pnl"]))
    p4.metric("Realized PnL", fmt_signed(portfolio["realized_pnl"]))

    alloc_col, pos_col = st.columns([1, 2])
    with alloc_col:
        alloc_rows = [{"Asset": "Available Cash", "Value": max(0.0, portfolio["available_cash"])}] + [
            {"Asset": p["symbol"], "Value": max(0.0, p["market_value"])} for p in portfolio["active_positions"]
        ]
        fig_alloc = px.pie(pd.DataFrame(alloc_rows), names="Asset", values="Value", hole=0.5)
        st.plotly_chart(plotly_layout(fig_alloc, height=320, title="Capital Allocation"), use_container_width=True)

    with pos_col:
        st.subheader(f"Active Holdings ({len(portfolio['active_positions'])})")
        if not portfolio["active_positions"]:
            st.info("No active holdings yet.")
        else:
            st.dataframe(pd.DataFrame(portfolio["active_positions"]), use_container_width=True, hide_index=True)
            close_sym = st.selectbox("Quick Close Position", [p["symbol"] for p in portfolio["active_positions"]])
            if st.button(f"Close Full Position in {close_sym}", type="secondary"):
                pos = next(p for p in portfolio["active_positions"] if p["symbol"] == close_sym)
                paper_trading_service.execute_trade(
                    symbol=close_sym, side=OrderSide.SELL, quantity=int(pos["quantity"]), order_source="PORTFOLIO_CLOSE"
                )
                st.success(f"Closed {pos['quantity']} shares of {close_sym}.")
                st.rerun()


# ==============================================================================
# PAGE 5: PAPER TRADING
# ==============================================================================
elif page == "Paper Trading":
    st.title("Paper Trading Simulator")
    left, right = st.columns([1, 2])

    with left:
        st.subheader("Simulated Order Ticket")
        with st.form("paper_order_form"):
            o_symbol = st.selectbox("Symbol", sorted(set(PRESET_SYMBOLS + [selected_symbol])), index=0)
            o_side = st.radio("Side", ["BUY", "SELL"], horizontal=True)
            o_qty = st.number_input("Quantity", min_value=1, max_value=100000, value=5)
            o_notes = st.text_input("Notes", value="")
            submitted = st.form_submit_button("Submit Simulated Order", type="primary", use_container_width=True)

            if submitted:
                try:
                    res = paper_trading_service.execute_trade(
                        symbol=o_symbol,
                        side=OrderSide(o_side),
                        quantity=int(o_qty),
                        order_source="MANUAL_STREAMLIT",
                        notes=o_notes or f"Manual {o_side} order",
                    )
                    t = res["trade"]
                    st.success(f"Filled {t['side']} {t['quantity']} {t['symbol']} @ {fmt_curr(t['price'])}")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    with right:
        st.subheader("Transaction History Ledger")
        history = paper_trading_service.get_trade_history(limit=100)
        if history:
            st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
        else:
            st.info("No paper trades recorded yet.")


# ==============================================================================
# PAGE 6: BACKTESTING
# ==============================================================================
elif page == "Backtesting":
    st.title("Historical Strategy Backtesting")
    st.caption("Leak-free execution: bar t close signal executed at bar t+1 open with transaction costs, SL, and TP")

    with st.form("backtest_form"):
        b1, b2, b3, b4, b5, b6 = st.columns(6)
        bt_sym = b1.selectbox("Symbol", PRESET_SYMBOLS, index=0)
        bt_period = b2.selectbox("Period", ["6mo", "1y", "2y", "5y"], index=2)
        bt_strat = b3.selectbox("Strategy", ["ai_hybrid", "ml_only", "technical_momentum"], index=0)
        bt_cap = b4.number_input("Initial Capital (₹)", min_value=10000, value=100000, step=10000)
        bt_sl = b5.number_input("Stop-Loss %", min_value=0.5, max_value=50.0, value=3.0, step=0.5)
        bt_tp = b6.number_input("Take-Profit %", min_value=0.5, max_value=100.0, value=6.0, step=0.5)
        run_bt = st.form_submit_button("▶ Run Backtest", type="primary")

    if run_bt:
        with st.spinner("Running leak-free historical backtest..."):
            st.session_state["last_backtest"] = run_backtest(
                symbol=bt_sym,
                period=bt_period,
                initial_capital=float(bt_cap),
                strategy=bt_strat,
                stop_loss_pct=float(bt_sl) / 100.0,
                take_profit_pct=float(bt_tp) / 100.0,
            )

    bt = st.session_state.get("last_backtest")
    if bt:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Strategy Return", f"{bt['cumulative_return_pct']:+.2f}%", fmt_curr(bt["final_strategy_equity"]))
        k2.metric("Buy & Hold Return", f"{bt['buy_hold_return_pct']:+.2f}%", f"Excess {bt['excess_return_pct']:+.2f}%")
        k3.metric("Max Drawdown", f"-{bt['max_drawdown_pct']:.2f}%", f"B&H -{bt['buy_hold_max_drawdown_pct']:.2f}%")
        k4.metric("Sharpe & Win Rate", f"{bt['sharpe_ratio']:.2f} SR", f"Win {bt['win_rate_pct']:.1f}% ({bt['total_trades']} trades)")

        eq_df = pd.DataFrame(bt["equity_curve"])
        c_eq, c_dd = st.columns([2, 1])
        with c_eq:
            fig_eq = go.Figure()
            fig_eq.add_trace(go.Scatter(x=eq_df["date"], y=eq_df["strategy_equity"], name="AI Strategy", line=dict(color="#10b981", width=2)))
            fig_eq.add_trace(go.Scatter(x=eq_df["date"], y=eq_df["buy_hold_equity"], name="Buy & Hold", line=dict(color="#3b82f6", dash="dash")))
            st.plotly_chart(plotly_layout(fig_eq, height=340, title=f"Equity Curve ({bt['symbol']})"), use_container_width=True)
        with c_dd:
            fig_dd = go.Figure()
            fig_dd.add_trace(go.Scatter(x=eq_df["date"], y=eq_df["drawdown_pct"], name="Drawdown %", fill="tozeroy", line=dict(color="#ef4444")))
            st.plotly_chart(plotly_layout(fig_dd, height=340, title="Drawdown (%)"), use_container_width=True)

        if bt["trades"]:
            st.subheader(f"Executed Backtest Trades ({len(bt['trades'])})")
            st.dataframe(pd.DataFrame(bt["trades"]), use_container_width=True, hide_index=True)


# ==============================================================================
# PAGE 7: MODEL PERFORMANCE
# ==============================================================================
elif page == "Model Performance":
    st.title("Random Forest ML Model Performance")
    if st.button("🔄 Retrain Random Forest on 5y Historical Data"):
        with st.spinner("Training Random Forest Classifier with chronological split..."):
            trading_ml_model.train()
        st.success("Model retrained and saved.")

    metrics = trading_ml_model.get_performance()
    st.caption(
        f"Train: {metrics['train_date_range']} ({metrics['train_samples']} rows) · "
        f"Test: {metrics['test_date_range']} ({metrics['test_samples']} rows)"
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Test Accuracy", f"{metrics['accuracy'] * 100:.2f}%")
    m2.metric("Macro Precision", f"{metrics['precision_macro'] * 100:.2f}%")
    m3.metric("Macro Recall", f"{metrics['recall_macro'] * 100:.2f}%")
    m4.metric("Macro F1-Score", f"{metrics['f1_macro'] * 100:.2f}%")

    cm_col, fi_col = st.columns(2)
    with cm_col:
        classes = metrics["classes"]
        fig_cm = px.imshow(
            metrics["confusion_matrix"],
            x=classes,
            y=classes,
            text_auto=True,
            color_continuous_scale="Blues",
            labels=dict(x="Predicted", y="Actual", color="Count"),
        )
        st.plotly_chart(plotly_layout(fig_cm, height=340, title="Confusion Matrix (Test Split)"), use_container_width=True)

        pc_df = pd.DataFrame(metrics["per_class_metrics"]).T.reset_index().rename(columns={"index": "Class"})
        st.dataframe(pc_df, use_container_width=True, hide_index=True)

    with fi_col:
        fi_df = pd.DataFrame(metrics["feature_importances"][:12]).sort_values("importance", ascending=True)
        fig_fi = px.bar(fi_df, x="importance", y="feature", orientation="h", color_discrete_sequence=["#3b82f6"])
        st.plotly_chart(plotly_layout(fig_fi, height=440, title="Top Feature Importances"), use_container_width=True)


# ==============================================================================
# PAGE 8: SETTINGS
# ==============================================================================
elif page == "Settings":
    st.title("Risk Controls & Application Settings")
    with st.form("risk_settings_form"):
        s1, s2 = st.columns(2)
        sl_pct = s1.number_input("Default Stop-Loss (%)", min_value=0.5, max_value=50.0, value=float(risk_settings["default_stop_loss_pct"] * 100), step=0.1)
        tp_pct = s2.number_input("Default Take-Profit (%)", min_value=0.5, max_value=100.0, value=float(risk_settings["default_take_profit_pct"] * 100), step=0.1)
        exp_pct = s1.number_input("Max Portfolio Exposure (%)", min_value=10.0, max_value=100.0, value=float(risk_settings["max_portfolio_exposure_pct"] * 100), step=1.0)
        pos_pct = s2.number_input("Max Single Position Size (%)", min_value=5.0, max_value=100.0, value=float(risk_settings["max_position_size_pct"] * 100), step=1.0)
        loss_pct = s1.number_input("Max Daily Simulated Loss (%)", min_value=1.0, max_value=50.0, value=float(risk_settings["max_daily_loss_pct"] * 100), step=0.5)
        tx_pct = s2.number_input("Simulated Transaction Cost (%)", min_value=0.0, max_value=5.0, value=float(risk_settings["transaction_cost_pct"] * 100), step=0.01)

        if st.form_submit_button("💾 Save Risk Settings", type="primary"):
            paper_trading_service.update_risk_settings(
                RiskSettingsUpdate(
                    default_stop_loss_pct=sl_pct / 100.0,
                    default_take_profit_pct=tp_pct / 100.0,
                    max_portfolio_exposure_pct=exp_pct / 100.0,
                    max_position_size_pct=pos_pct / 100.0,
                    max_daily_loss_pct=loss_pct / 100.0,
                    transaction_cost_pct=tx_pct / 100.0,
                )
            )
            st.success("Risk settings updated.")
            st.rerun()

    st.divider()
    st.subheader("Streamlit Cloud & Gemini Configuration")
    st.write(
        f"Gemini API Status: **{'Configured' if gemini_ok else 'Not configured (using deterministic fallback)'}**"
    )
    st.info(
        "On **share.streamlit.io**, add `GEMINI_API_KEY = \"your_key\"` and `GEMINI_MODEL = \"gemini-3.5-flash-lite\"` "
        "under **App Settings → Secrets**. All trades are simulated paper trades starting at ₹1,00,000."
    )
