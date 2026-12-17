import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from google import genai

from app.config import settings
from app.models.ml_model import trading_ml_model
from app.models.schemas import (
    AgentDecisionResponse,
    IndicatorSignalSummary,
    MLPredictionSummary,
    OrderSide,
    SignalType,
    WorkflowStepResult,
)
from app.risk.risk_manager import evaluate_trade_risk
from app.services.indicators import compute_technical_indicators, summarize_technical_signals
from app.services.market_data import fetch_market_data
from app.services.paper_trading import paper_trading_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AITradingAgent:
    """
    Tool-orchestrated AI Trading Decision Agent executing the 10-step pipeline:
    1. Collect market data
    2. Clean & preprocess data
    3. Calculate technical indicators
    4. Analyze market trends
    5. Generate ML predictions
    6. Evaluate risk & trading conditions
    7. Produce BUY, SELL, or HOLD signal
    8. Explain decision in natural language (Gemini API + deterministic fallback)
    9. Execute simulated paper trade (when requested & risk-approved)
    10. Monitor portfolio performance
    """

    def _combine_signals(
        self,
        ml_pred: Dict[str, Any],
        technical_score: float,
        technical_bias: SignalType,
    ) -> tuple[SignalType, float]:
        probs = ml_pred["probabilities"]
        p_buy = float(probs.get("BUY", 0.0))
        p_sell = float(probs.get("SELL", 0.0))
        p_hold = float(probs.get("HOLD", 0.0))

        ml_edge = p_buy - p_sell  # in [-1, 1]
        # Weighted ensemble: 55% Random Forest probability edge + 45% Technical score
        composite = 0.55 * ml_edge + 0.45 * technical_score

        if composite >= 0.20 and p_buy >= 0.34:
            signal = SignalType.BUY
            confidence = min(0.95, max(0.50, 0.50 + composite * 0.55 + (p_buy - 0.33) * 0.35))
        elif composite <= -0.20 and p_sell >= 0.34:
            signal = SignalType.SELL
            confidence = min(0.95, max(0.50, 0.50 + abs(composite) * 0.55 + (p_sell - 0.33) * 0.35))
        else:
            signal = SignalType.HOLD
            confidence = min(0.92, max(0.45, 0.50 + p_hold * 0.30 - abs(composite) * 0.2))

        # Slight boost when ML and technicals explicitly agree
        if signal == ml_pred["predicted_signal"] == technical_bias and signal != SignalType.HOLD:
            confidence = min(0.96, confidence + 0.06)

        return signal, round(float(confidence), 3)

    def _build_deterministic_explanation(
        self,
        symbol: str,
        latest_price: float,
        currency: str,
        final_signal: SignalType,
        raw_signal: SignalType,
        confidence: float,
        trend_regime: str,
        ml_pred: Dict[str, Any],
        indicators: List[Dict[str, Any]],
        risk_dict: Dict[str, Any],
    ) -> str:
        probs = ml_pred["probabilities"]
        top_inds = "; ".join(f"{item['name']} ({item['signal'].value}: {item['value']})" for item in indicators[:4])
        lines = [
            f"Decision Summary for {symbol} at {currency} {latest_price:,.2f}: {final_signal.value} "
            f"(Confidence: {confidence * 100:.1f}%, Regime: {trend_regime}).",
            f"Machine Learning Model (Random Forest): Predicted {ml_pred['predicted_signal'].value} with probabilities "
            f"BUY={probs.get('BUY', 0)*100:.1f}%, HOLD={probs.get('HOLD', 0)*100:.1f}%, SELL={probs.get('SELL', 0)*100:.1f}%.",
            f"Technical Evidence: {top_inds}.",
        ]
        if final_signal != raw_signal and risk_dict.get("blocks"):
            lines.append(
                f"Risk Override Applied: Raw signal {raw_signal.value} was downgraded to HOLD because "
                + "; ".join(risk_dict["blocks"])
            )
        else:
            lines.append(
                f"Risk Management: Status {risk_dict['risk_level']}, Stop-Loss {currency} {risk_dict['stop_loss_price']:,.2f}, "
                f"Take-Profit {currency} {risk_dict['take_profit_price']:,.2f}, Risk/Reward {risk_dict['risk_reward_ratio']}:1."
            )
        if risk_dict.get("warnings"):
            lines.append("Risk Warnings: " + "; ".join(risk_dict["warnings"]))
        lines.append("Disclaimer: Simulated paper-trading analysis only; no guaranteed profits.")
        return "\n".join(lines)

    def _explain_with_gemini(
        self,
        evidence: Dict[str, Any],
        fallback_text: str,
    ) -> tuple[str, str]:
        api_key = (settings.GEMINI_API_KEY or "").strip()
        if not api_key or api_key == "your_gemini_api_key_here":
            return fallback_text, "deterministic_rule_explainer (GEMINI_API_KEY not configured)"

        prompt = (
            "You are a quantitative trading analyst explaining an automated trading decision for an academic demonstration.\n"
            "STRICT RULES:\n"
            "1. Use ONLY the exact numbers, prices, indicators, probabilities, and risk metrics in the JSON evidence below.\n"
            "2. NEVER invent prices, news, or metrics not present in the evidence.\n"
            "3. NEVER override or contradict the risk assessment or final signal.\n"
            "4. Never promise or imply guaranteed profits.\n"
            "5. Write a clear, concise 3-paragraph explanation covering: (a) Signal & Market Trend, "
            "(b) ML & Technical Indicator Evidence, and (c) Risk Controls & Position Guidance.\n\n"
            f"EVIDENCE JSON:\n{json.dumps(evidence, indent=2)}"
        )

        candidate_models = []
        for m in [settings.GEMINI_MODEL, "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite"]:
            if m and m not in candidate_models:
                candidate_models.append(m)

        client = genai.Client(api_key=api_key)
        for model_name in candidate_models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                text = (getattr(response, "text", None) or "").strip()
                if text:
                    return text, f"gemini_api ({model_name})"
            except Exception as exc:
                logger.warning(f"Gemini API call with {model_name} failed: {exc}")

        return fallback_text, "deterministic_rule_explainer (Gemini fallback)"

    def run_pipeline(
        self,
        symbol: str,
        period: str = "1y",
        execute_paper_trade: bool = False,
        requested_quantity: Optional[int] = None,
    ) -> AgentDecisionResponse:
        steps: List[WorkflowStepResult] = []

        # Step 1 & 2: Collect & Preprocess Market Data
        mkt = fetch_market_data(symbol, period=period, interval="1d")
        sym = mkt["symbol"]
        raw_df = mkt["dataframe"]
        steps.append(
            WorkflowStepResult(
                step=1,
                name="Collect Stock Market Data",
                status="completed",
                summary=f"Retrieved {len(raw_df)} OHLCV bars for {sym} from {mkt['data_source']}.",
            )
        )
        steps.append(
            WorkflowStepResult(
                step=2,
                name="Clean & Preprocess Data",
                status="completed",
                summary=f"Validated OHLCV schema, sorted chronologically through {mkt['bars'][-1]['date']}.",
            )
        )

        # Step 3: Technical Indicators
        ind_df = compute_technical_indicators(raw_df)
        steps.append(
            WorkflowStepResult(
                step=3,
                name="Calculate Technical Indicators",
                status="completed",
                summary="Computed SMA(20/50), EMA(12/26), RSI(14), MACD(12,26,9), Bollinger Bands, and Volume Ratio.",
            )
        )

        # Step 4: Analyze Market Trends
        trend_regime, technical_score, technical_bias, indicator_summaries = summarize_technical_signals(ind_df)
        steps.append(
            WorkflowStepResult(
                step=4,
                name="Analyze Market Trends",
                status="completed",
                summary=f"Regime: {trend_regime} | Technical Bias: {technical_bias.value} (score {technical_score:+.2f}).",
            )
        )

        # Step 5: Generate ML Predictions
        ml_pred = trading_ml_model.predict_latest(ind_df)
        steps.append(
            WorkflowStepResult(
                step=5,
                name="Generate ML Predictions",
                status="completed",
                summary=(
                    f"Random Forest predicted {ml_pred['predicted_signal'].value} "
                    f"(BUY={ml_pred['probabilities']['BUY']*100:.1f}%, "
                    f"HOLD={ml_pred['probabilities']['HOLD']*100:.1f}%, "
                    f"SELL={ml_pred['probabilities']['SELL']*100:.1f}%)."
                ),
            )
        )

        # Step 6 & 7: Signal Synthesis & Risk Evaluation
        raw_signal, confidence = self._combine_signals(ml_pred, technical_score, technical_bias)
        portfolio = paper_trading_service.get_portfolio(price_overrides={sym: mkt["latest_price"]})
        risk_settings = paper_trading_service.get_risk_settings()

        risk_assessment = evaluate_trade_risk(
            symbol=sym,
            proposed_signal=raw_signal,
            latest_price=mkt["latest_price"],
            confidence=confidence,
            portfolio=portfolio,
            risk_settings=risk_settings,
            requested_quantity=requested_quantity,
        )

        # Risk guardrails strictly cannot be overridden
        final_signal = raw_signal if risk_assessment.approved else SignalType.HOLD

        steps.append(
            WorkflowStepResult(
                step=6,
                name="Evaluate Risk & Trading Conditions",
                status="completed" if risk_assessment.approved else "guarded",
                summary=(
                    f"Risk: {risk_assessment.risk_level} | Recommended Qty: {risk_assessment.recommended_quantity} | "
                    f"SL: {mkt['currency']} {risk_assessment.stop_loss_price:,.2f} | "
                    f"TP: {mkt['currency']} {risk_assessment.take_profit_price:,.2f}."
                ),
            )
        )
        steps.append(
            WorkflowStepResult(
                step=7,
                name="Produce Trading Signal",
                status="completed",
                summary=f"Final Signal: {final_signal.value} (Raw={raw_signal.value}, Confidence={confidence*100:.1f}%).",
            )
        )

        # Step 8: Natural Language Explanation (Gemini)
        evidence_payload = {
            "symbol": sym,
            "latest_price": mkt["latest_price"],
            "currency": mkt["currency"],
            "change_pct": mkt["change_pct"],
            "trend_regime": trend_regime,
            "technical_score": technical_score,
            "ml_prediction": {
                "predicted_signal": ml_pred["predicted_signal"].value,
                "probabilities": ml_pred["probabilities"],
                "model_accuracy": ml_pred["model_accuracy"],
            },
            "raw_signal": raw_signal.value,
            "final_signal": final_signal.value,
            "confidence": confidence,
            "indicators": [
                {"name": s["name"], "value": s["value"], "signal": s["signal"].value, "detail": s["detail"]}
                for s in indicator_summaries
            ],
            "risk_assessment": risk_assessment.model_dump(),
        }

        fallback_explanation = self._build_deterministic_explanation(
            symbol=sym,
            latest_price=mkt["latest_price"],
            currency=mkt["currency"],
            final_signal=final_signal,
            raw_signal=raw_signal,
            confidence=confidence,
            trend_regime=trend_regime,
            ml_pred=ml_pred,
            indicators=indicator_summaries,
            risk_dict=risk_assessment.model_dump(),
        )
        explanation, reasoning_source = self._explain_with_gemini(evidence_payload, fallback_explanation)
        steps.append(
            WorkflowStepResult(
                step=8,
                name="Explain Decision in Natural Language",
                status="completed",
                summary=f"Generated decision rationale via {reasoning_source}.",
            )
        )

        # Step 9: Execute Simulated Paper Trade (if requested & approved & actionable)
        executed_trade = None
        if execute_paper_trade:
            if final_signal in {SignalType.BUY, SignalType.SELL} and risk_assessment.approved and risk_assessment.recommended_quantity > 0:
                trade_res = paper_trading_service.execute_trade(
                    symbol=sym,
                    side=OrderSide(final_signal.value),
                    quantity=risk_assessment.recommended_quantity,
                    execution_price=mkt["latest_price"],
                    order_source="AI_AGENT",
                    stop_loss_price=risk_assessment.stop_loss_price,
                    take_profit_price=risk_assessment.take_profit_price,
                    notes=f"AI Agent {final_signal.value} (Conf {confidence*100:.1f}%)",
                )
                executed_trade = trade_res["trade"]
                portfolio = trade_res["portfolio"]
                steps.append(
                    WorkflowStepResult(
                        step=9,
                        name="Execute Simulated Trade",
                        status="completed",
                        summary=(
                            f"Paper-traded {executed_trade['side']} {executed_trade['quantity']} {sym} "
                            f"@ {mkt['currency']} {executed_trade['price']:,.2f}."
                        ),
                    )
                )
            else:
                steps.append(
                    WorkflowStepResult(
                        step=9,
                        name="Execute Simulated Trade",
                        status="skipped",
                        summary=f"No order executed (Final Signal={final_signal.value}, Approved={risk_assessment.approved}).",
                    )
                )
        else:
            steps.append(
                WorkflowStepResult(
                    step=9,
                    name="Execute Simulated Trade",
                    status="standby",
                    summary="Analysis-only mode; click Execute AI Trade to place simulated paper order.",
                )
            )

        # Step 10: Monitor Portfolio Performance
        steps.append(
            WorkflowStepResult(
                step=10,
                name="Monitor Portfolio Performance",
                status="completed",
                summary=(
                    f"Portfolio Value: ₹{portfolio['total_portfolio_value']:,.2f} | "
                    f"Total PnL: ₹{portfolio['total_pnl']:+,.2f} ({portfolio['total_pnl_pct']:+.2f}%)."
                ),
            )
        )

        return AgentDecisionResponse(
            symbol=sym,
            timestamp=datetime.now(timezone.utc).isoformat(),
            latest_price=mkt["latest_price"],
            currency=mkt["currency"],
            signal=final_signal,
            raw_model_signal=raw_signal,
            confidence=confidence,
            trend_regime=trend_regime,
            ml_prediction=MLPredictionSummary(**ml_pred),
            supporting_indicators=[IndicatorSignalSummary(**s) for s in indicator_summaries],
            risk_assessment=risk_assessment,
            explanation=explanation,
            reasoning_source=reasoning_source,
            workflow_steps=steps,
            executed_trade=executed_trade,
        )


ai_trading_agent = AITradingAgent()
