"""
Every order — paper or live — flows through here. This is the ONLY place that
calls the broker's place_order or the paper simulator. It always consults the
RiskManager first and refuses silently-dangerous states (kill switch, daily
loss limit, no credentials for live mode, etc.) rather than trying to be clever.
"""
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger("order_manager")


@dataclass
class Fill:
    order_id: str
    symbol: str
    side: str          # 'B' or 'S'
    qty: int
    price: float
    timestamp: datetime
    mode: str           # 'paper' or 'live'


class PaperBroker:
    """Simulates fills at the quoted price with no real network calls."""

    def place_order(self, symbol: str, qty: int, side: str, price: float, **_) -> Fill:
        fill = Fill(
            order_id=f"PAPER-{uuid.uuid4().hex[:10]}",
            symbol=symbol, side=side, qty=qty, price=price,
            timestamp=datetime.now(), mode="paper",
        )
        logger.info("[PAPER] %s %s x%d @ %.2f (%s)", side, symbol, qty, price, fill.order_id)
        return fill


class OrderManager:
    def __init__(self, risk_manager, live_client=None, trading_mode: str = "paper",
                 confirm_live: bool = False):
        """
        trading_mode: 'paper' or 'live'. If 'live' but confirm_live is False,
        this raises immediately at construction — the app must not silently
        downgrade to paper without telling the user, and must not silently
        allow live without explicit confirmation either.
        """
        self.risk = risk_manager
        self.paper_broker = PaperBroker()
        self.live_client = live_client
        self.trading_mode = trading_mode

        if trading_mode == "live" and not confirm_live:
            raise RuntimeError(
                "Refusing to start in live mode: CONFIRM_LIVE is not set to YES in .env. "
                "Set CONFIRM_LIVE=YES only after you have reviewed paper-trading results."
            )
        if trading_mode == "live" and live_client is None:
            raise RuntimeError("Live mode requested but no broker client was provided.")

        logger.info("OrderManager started in %s mode.", trading_mode.upper())

    def buy(self, symbol: str, price: float, stop_loss_price: float):
        allowed, reason = self.risk.can_open_new_position(symbol)
        if not allowed:
            logger.info("Order blocked for %s: %s", symbol, reason)
            return None

        qty = self.risk.position_size(price, stop_loss_price)
        if qty <= 0:
            logger.info("Order sized to 0 for %s — skipping.", symbol)
            return None

        fill = self._execute(symbol, qty, "B", price)
        if fill:
            self.risk.register_open(symbol, notional_inr=qty * price)
        return fill

    def sell_to_close(self, symbol: str, price: float, entry_price: float, qty: int):
        fill = self._execute(symbol, qty, "S", price)
        if fill:
            pnl = (price - entry_price) * qty
            self.risk.register_close(symbol, realized_pnl_inr=pnl)
        return fill

    def _execute(self, symbol: str, qty: int, side: str, price: float):
        if self.trading_mode == "live":
            try:
                resp = self.live_client.place_order(symbol=symbol, qty=qty, side=side, price=price)
                logger.info("[LIVE] %s %s x%d @ %.2f -> %s", side, symbol, qty, price, resp)
                return Fill(
                    order_id=str(resp.get("norenordno", "unknown")),
                    symbol=symbol, side=side, qty=qty, price=price,
                    timestamp=None, mode="live",
                )
            except Exception:
                logger.exception("Live order failed for %s %s x%d", side, symbol, qty)
                return None
        return self.paper_broker.place_order(symbol=symbol, qty=qty, side=side, price=price)
