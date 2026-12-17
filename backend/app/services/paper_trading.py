import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import settings
from app.models.schemas import OrderSide, RiskSettingsUpdate
from app.services.market_data import get_latest_quote, sanitize_symbol
from app.utils.logger import get_logger

logger = get_logger(__name__)


class PaperTradingService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path or settings.DATABASE_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS account_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    virtual_currency TEXT NOT NULL,
                    initial_balance REAL NOT NULL,
                    available_cash REAL NOT NULL,
                    realized_pnl REAL NOT NULL DEFAULT 0.0,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS positions (
                    symbol TEXT PRIMARY KEY,
                    quantity INTEGER NOT NULL,
                    avg_buy_price REAL NOT NULL,
                    stop_loss_price REAL,
                    take_profit_price REAL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    gross_amount REAL NOT NULL,
                    transaction_cost REAL NOT NULL,
                    net_amount REAL NOT NULL,
                    realized_pnl REAL,
                    order_source TEXT NOT NULL,
                    stop_loss_price REAL,
                    take_profit_price REAL,
                    notes TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS risk_settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    default_stop_loss_pct REAL NOT NULL,
                    default_take_profit_pct REAL NOT NULL,
                    max_portfolio_exposure_pct REAL NOT NULL,
                    max_position_size_pct REAL NOT NULL,
                    max_daily_loss_pct REAL NOT NULL,
                    transaction_cost_pct REAL NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

            now = datetime.now(timezone.utc).isoformat()
            row = conn.execute("SELECT id FROM account_state WHERE id = 1").fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO account_state (id, virtual_currency, initial_balance, available_cash, realized_pnl, updated_at)
                    VALUES (1, 'INR', ?, ?, 0.0, ?)
                    """,
                    (settings.INITIAL_VIRTUAL_BALANCE, settings.INITIAL_VIRTUAL_BALANCE, now),
                )

            r_row = conn.execute("SELECT id FROM risk_settings WHERE id = 1").fetchone()
            if not r_row:
                conn.execute(
                    """
                    INSERT INTO risk_settings (
                        id, default_stop_loss_pct, default_take_profit_pct,
                        max_portfolio_exposure_pct, max_position_size_pct,
                        max_daily_loss_pct, transaction_cost_pct, updated_at
                    )
                    VALUES (1, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        settings.DEFAULT_STOP_LOSS_PCT,
                        settings.DEFAULT_TAKE_PROFIT_PCT,
                        settings.MAX_PORTFOLIO_EXPOSURE_PCT,
                        settings.MAX_POSITION_SIZE_PCT,
                        settings.MAX_DAILY_LOSS_PCT,
                        settings.TRANSACTION_COST_PCT,
                        now,
                    ),
                )

    def get_risk_settings(self) -> Dict[str, Any]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM risk_settings WHERE id = 1").fetchone()
            return dict(row)

    def update_risk_settings(self, payload: RiskSettingsUpdate) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE risk_settings
                SET default_stop_loss_pct = ?,
                    default_take_profit_pct = ?,
                    max_portfolio_exposure_pct = ?,
                    max_position_size_pct = ?,
                    max_daily_loss_pct = ?,
                    transaction_cost_pct = ?,
                    updated_at = ?
                WHERE id = 1
                """,
                (
                    payload.default_stop_loss_pct,
                    payload.default_take_profit_pct,
                    payload.max_portfolio_exposure_pct,
                    payload.max_position_size_pct,
                    payload.max_daily_loss_pct,
                    payload.transaction_cost_pct,
                    now,
                ),
            )
        return self.get_risk_settings()

    def reset_account(self) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self._conn() as conn:
            conn.execute("DELETE FROM positions")
            conn.execute("DELETE FROM trades")
            conn.execute(
                """
                UPDATE account_state
                SET initial_balance = ?, available_cash = ?, realized_pnl = 0.0, updated_at = ?
                WHERE id = 1
                """,
                (settings.INITIAL_VIRTUAL_BALANCE, settings.INITIAL_VIRTUAL_BALANCE, now),
            )
        return self.get_portfolio()

    def _get_daily_realized_pnl(self, conn: sqlite3.Connection) -> float:
        today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        row = conn.execute(
            """
            SELECT COALESCE(SUM(realized_pnl), 0.0) AS daily_pnl
            FROM trades
            WHERE timestamp LIKE ? AND realized_pnl IS NOT NULL
            """,
            (f"{today_prefix}%",),
        ).fetchone()
        return float(row["daily_pnl"]) if row else 0.0

    def get_trade_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM trades ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_portfolio(self, price_overrides: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        overrides = price_overrides or {}
        with self._conn() as conn:
            acct = dict(conn.execute("SELECT * FROM account_state WHERE id = 1").fetchone())
            pos_rows = [dict(r) for r in conn.execute("SELECT * FROM positions ORDER BY symbol ASC").fetchall()]
            daily_realized_pnl = self._get_daily_realized_pnl(conn)
            recent_trades = [dict(r) for r in conn.execute("SELECT * FROM trades ORDER BY id DESC LIMIT 15").fetchall()]

        active_positions: List[Dict[str, Any]] = []
        holdings_value = 0.0
        unrealized_pnl_total = 0.0

        enriched_raw = []
        for pos in pos_rows:
            sym = pos["symbol"]
            current_price = overrides.get(sym)
            if current_price is None:
                try:
                    current_price = get_latest_quote(sym)["latest_price"]
                except Exception:
                    current_price = pos["avg_buy_price"]
            market_value = float(pos["quantity"]) * float(current_price)
            cost_basis = float(pos["quantity"]) * float(pos["avg_buy_price"])
            unrealized = market_value - cost_basis
            unrealized_pct = ((unrealized / cost_basis) * 100.0) if cost_basis > 0 else 0.0
            holdings_value += market_value
            unrealized_pnl_total += unrealized
            enriched_raw.append(
                {
                    **pos,
                    "current_price": round(float(current_price), 2),
                    "market_value": round(market_value, 2),
                    "unrealized_pnl": round(unrealized, 2),
                    "unrealized_pnl_pct": round(unrealized_pct, 2),
                }
            )

        available_cash = float(acct["available_cash"])
        total_value = available_cash + holdings_value
        initial_balance = float(acct["initial_balance"])
        total_pnl = total_value - initial_balance
        total_pnl_pct = (total_pnl / initial_balance) * 100.0 if initial_balance > 0 else 0.0
        exposure_pct = (holdings_value / total_value) * 100.0 if total_value > 0 else 0.0

        for p in enriched_raw:
            p["allocation_pct"] = round((p["market_value"] / total_value) * 100.0, 2) if total_value > 0 else 0.0
            active_positions.append(p)

        return {
            "virtual_currency": acct["virtual_currency"],
            "initial_balance": round(initial_balance, 2),
            "available_cash": round(available_cash, 2),
            "holdings_value": round(holdings_value, 2),
            "total_portfolio_value": round(total_value, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl_pct, 2),
            "realized_pnl": round(float(acct["realized_pnl"]), 2),
            "unrealized_pnl": round(unrealized_pnl_total, 2),
            "daily_realized_pnl": round(daily_realized_pnl, 2),
            "exposure_pct": round(exposure_pct, 2),
            "active_positions": active_positions,
            "recent_trades": recent_trades,
        }

    def execute_trade(
        self,
        symbol: str,
        side: OrderSide,
        quantity: int,
        execution_price: Optional[float] = None,
        order_source: str = "MANUAL",
        stop_loss_price: Optional[float] = None,
        take_profit_price: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        sym = sanitize_symbol(symbol)
        if quantity <= 0:
            raise ValueError("Order quantity must be positive.")

        if execution_price is None:
            quote = get_latest_quote(sym)
            price = float(quote["latest_price"])
        else:
            price = float(execution_price)

        if price <= 0:
            raise ValueError("Execution price must be positive.")

        risk_cfg = self.get_risk_settings()
        tx_cost_pct = float(risk_cfg["transaction_cost_pct"])
        gross = round(price * quantity, 2)
        tx_cost = round(gross * tx_cost_pct, 2)
        now = datetime.now(timezone.utc).isoformat()

        with self._conn() as conn:
            acct = dict(conn.execute("SELECT * FROM account_state WHERE id = 1").fetchone())
            available_cash = float(acct["available_cash"])
            realized_total = float(acct["realized_pnl"])
            daily_pnl = self._get_daily_realized_pnl(conn)
            max_daily_loss = float(acct["initial_balance"]) * float(risk_cfg["max_daily_loss_pct"])

            pos_row = conn.execute("SELECT * FROM positions WHERE symbol = ?", (sym,)).fetchone()
            existing_pos = dict(pos_row) if pos_row else None

            if side == OrderSide.BUY:
                if daily_pnl <= -max_daily_loss:
                    raise ValueError(
                        f"Risk block: Max daily simulated loss limit (-₹{max_daily_loss:.2f}) reached."
                    )

                net_cost = round(gross + tx_cost, 2)
                if net_cost > available_cash:
                    raise ValueError(
                        f"Insufficient virtual cash: need ₹{net_cost:,.2f}, available ₹{available_cash:,.2f}."
                    )

                sl = stop_loss_price if stop_loss_price is not None else round(
                    price * (1.0 - float(risk_cfg["default_stop_loss_pct"])), 2
                )
                tp = take_profit_price if take_profit_price is not None else round(
                    price * (1.0 + float(risk_cfg["default_take_profit_pct"])), 2
                )

                new_cash = round(available_cash - net_cost, 2)
                if existing_pos:
                    old_qty = int(existing_pos["quantity"])
                    old_avg = float(existing_pos["avg_buy_price"])
                    new_qty = old_qty + quantity
                    new_avg = round(((old_qty * old_avg) + (quantity * price)) / new_qty, 2)
                    conn.execute(
                        """
                        UPDATE positions
                        SET quantity = ?, avg_buy_price = ?, stop_loss_price = ?, take_profit_price = ?, updated_at = ?
                        WHERE symbol = ?
                        """,
                        (new_qty, new_avg, sl, tp, now, sym),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO positions (symbol, quantity, avg_buy_price, stop_loss_price, take_profit_price, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (sym, quantity, round(price, 2), sl, tp, now),
                    )

                conn.execute(
                    "UPDATE account_state SET available_cash = ?, updated_at = ? WHERE id = 1",
                    (new_cash, now),
                )
                cur = conn.execute(
                    """
                    INSERT INTO trades (
                        timestamp, symbol, side, quantity, price, gross_amount, transaction_cost,
                        net_amount, realized_pnl, order_source, stop_loss_price, take_profit_price, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)
                    """,
                    (now, sym, side.value, quantity, round(price, 2), gross, tx_cost, net_cost, order_source, sl, tp, notes),
                )
                trade_id = cur.lastrowid

            else:  # SELL
                if not existing_pos or int(existing_pos["quantity"]) < quantity:
                    held = int(existing_pos["quantity"]) if existing_pos else 0
                    raise ValueError(f"Insufficient holdings for {sym}: held {held}, tried to sell {quantity}.")

                old_qty = int(existing_pos["quantity"])
                avg_buy = float(existing_pos["avg_buy_price"])
                net_proceeds = round(gross - tx_cost, 2)
                trade_realized_pnl = round((price - avg_buy) * quantity - tx_cost, 2)
                new_cash = round(available_cash + net_proceeds, 2)
                new_realized_total = round(realized_total + trade_realized_pnl, 2)

                remaining = old_qty - quantity
                if remaining == 0:
                    conn.execute("DELETE FROM positions WHERE symbol = ?", (sym,))
                else:
                    conn.execute(
                        "UPDATE positions SET quantity = ?, updated_at = ? WHERE symbol = ?",
                        (remaining, now, sym),
                    )

                conn.execute(
                    "UPDATE account_state SET available_cash = ?, realized_pnl = ?, updated_at = ? WHERE id = 1",
                    (new_cash, new_realized_total, now),
                )
                cur = conn.execute(
                    """
                    INSERT INTO trades (
                        timestamp, symbol, side, quantity, price, gross_amount, transaction_cost,
                        net_amount, realized_pnl, order_source, stop_loss_price, take_profit_price, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?)
                    """,
                    (
                        now,
                        sym,
                        side.value,
                        quantity,
                        round(price, 2),
                        gross,
                        tx_cost,
                        net_proceeds,
                        trade_realized_pnl,
                        order_source,
                        notes,
                    ),
                )
                trade_id = cur.lastrowid

            trade_row = dict(conn.execute("SELECT * FROM trades WHERE id = ?", (trade_id,)).fetchone())

        portfolio = self.get_portfolio(price_overrides={sym: price})
        return {"trade": trade_row, "portfolio": portfolio}


paper_trading_service = PaperTradingService()
