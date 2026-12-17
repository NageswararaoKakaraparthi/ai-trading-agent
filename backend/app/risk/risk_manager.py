from typing import Any, Dict, List, Optional

from app.models.schemas import RiskAssessment, SignalType


def evaluate_trade_risk(
    symbol: str,
    proposed_signal: SignalType,
    latest_price: float,
    confidence: float,
    portfolio: Dict[str, Any],
    risk_settings: Dict[str, Any],
    requested_quantity: Optional[int] = None,
) -> RiskAssessment:
    """
    Deterministic risk management guardrails:
    - Stop-loss & take-profit levels
    - Position sizing based on max_position_size_pct & confidence
    - Maximum portfolio exposure limit
    - Maximum daily simulated loss circuit breaker
    - Risk/reward ratio validation
    """
    stop_loss_pct = float(risk_settings["default_stop_loss_pct"])
    take_profit_pct = float(risk_settings["default_take_profit_pct"])
    max_exposure_pct = float(risk_settings["max_portfolio_exposure_pct"])
    max_pos_pct = float(risk_settings["max_position_size_pct"])
    max_daily_loss_pct = float(risk_settings["max_daily_loss_pct"])
    tx_cost_pct = float(risk_settings["transaction_cost_pct"])

    total_value = float(portfolio["total_portfolio_value"])
    available_cash = float(portfolio["available_cash"])
    holdings_value = float(portfolio["holdings_value"])
    initial_balance = float(portfolio["initial_balance"])
    daily_pnl = float(portfolio["daily_realized_pnl"])

    current_exposure = holdings_value / total_value if total_value > 0 else 0.0
    max_daily_loss_abs = initial_balance * max_daily_loss_pct
    daily_loss_hit = daily_pnl <= -max_daily_loss_abs

    stop_loss_price = round(latest_price * (1.0 - stop_loss_pct), 2)
    take_profit_price = round(latest_price * (1.0 + take_profit_pct), 2)
    risk_reward = round(take_profit_pct / stop_loss_pct, 2) if stop_loss_pct > 0 else 0.0

    warnings: List[str] = []
    blocks: List[str] = []

    if risk_reward < 1.5:
        warnings.append(f"Risk/Reward ratio ({risk_reward:.2f}:1) is below recommended 1.5:1 threshold.")

    if daily_loss_hit:
        blocks.append(
            f"Daily loss circuit breaker triggered (daily realized PnL ₹{daily_pnl:,.2f} <= -₹{max_daily_loss_abs:,.2f})."
        )

    existing_pos = next((p for p in portfolio["active_positions"] if p["symbol"] == symbol), None)
    held_qty = int(existing_pos["quantity"]) if existing_pos else 0

    recommended_qty = 0
    projected_exposure = current_exposure

    if proposed_signal == SignalType.BUY:
        # Confidence-scaled position sizing bounded by max_position_size_pct and remaining exposure room
        scale = max(0.35, min(1.0, confidence))
        max_pos_budget = total_value * max_pos_pct * scale
        remaining_exposure_budget = max(0.0, (total_value * max_exposure_pct) - holdings_value)
        usable_cash = available_cash / (1.0 + tx_cost_pct)

        existing_value = float(existing_pos["market_value"]) if existing_pos else 0.0
        symbol_room = max(0.0, (total_value * max_pos_pct) - existing_value)

        allowed_budget = min(max_pos_budget, remaining_exposure_budget, usable_cash, symbol_room)

        if requested_quantity is not None:
            req_val = requested_quantity * latest_price
            if req_val * (1.0 + tx_cost_pct) > available_cash:
                blocks.append(f"Requested order value ₹{req_val:,.2f} exceeds available cash ₹{available_cash:,.2f}.")
            if (holdings_value + req_val) / total_value > max_exposure_pct + 1e-6:
                blocks.append(
                    f"Order pushes portfolio exposure above max {max_exposure_pct * 100:.0f}% limit."
                )
            if (existing_value + req_val) / total_value > max_pos_pct + 1e-6:
                blocks.append(
                    f"Order pushes {symbol} allocation above max {max_pos_pct * 100:.0f}% single-position limit."
                )
            recommended_qty = requested_quantity
        else:
            recommended_qty = int(allowed_budget // latest_price) if latest_price > 0 else 0

        if recommended_qty <= 0 and not blocks:
            if remaining_exposure_budget < latest_price:
                blocks.append(f"Max portfolio exposure ({max_exposure_pct * 100:.0f}%) reached; cannot open new BUY.")
            elif symbol_room < latest_price:
                blocks.append(f"Max position size ({max_pos_pct * 100:.0f}%) already allocated to {symbol}.")
            elif usable_cash < latest_price:
                blocks.append("Insufficient virtual cash to purchase at least 1 share.")
            else:
                warnings.append("Calculated position size is 0 shares under current risk parameters.")

        order_value = round(recommended_qty * latest_price, 2)
        projected_exposure = (holdings_value + order_value) / total_value if total_value > 0 else current_exposure

    elif proposed_signal == SignalType.SELL:
        if held_qty <= 0:
            blocks.append(f"No active holdings in {symbol} to execute a simulated SELL (short selling disabled).")
            recommended_qty = 0
        else:
            recommended_qty = min(requested_quantity, held_qty) if requested_quantity else held_qty
            if requested_quantity and requested_quantity > held_qty:
                warnings.append(f"Requested sell qty ({requested_quantity}) capped to held qty ({held_qty}).")
        order_value = round(recommended_qty * latest_price, 2)
        projected_exposure = max(0.0, holdings_value - order_value) / total_value if total_value > 0 else 0.0

    else:  # HOLD
        order_value = 0.0
        if current_exposure > max_exposure_pct * 0.9:
            warnings.append("Portfolio exposure is elevated; holding preserves capital buffer.")

    approved = len(blocks) == 0 and (proposed_signal == SignalType.HOLD or recommended_qty > 0)

    if len(blocks) > 0:
        risk_level = "HIGH (BLOCKED)"
    elif len(warnings) > 0 or confidence < 0.55:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW / CONTROLLED"

    return RiskAssessment(
        approved=approved,
        risk_level=risk_level,
        recommended_quantity=recommended_qty,
        estimated_order_value=order_value,
        stop_loss_price=stop_loss_price,
        take_profit_price=take_profit_price,
        risk_reward_ratio=risk_reward,
        portfolio_exposure_pct=round(current_exposure * 100.0, 2),
        projected_exposure_pct=round(projected_exposure * 100.0, 2),
        daily_pnl=round(daily_pnl, 2),
        daily_loss_limit_hit=daily_loss_hit,
        warnings=warnings,
        blocks=blocks,
    )
