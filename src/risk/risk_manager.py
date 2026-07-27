"""
Enforces every trade against capital, per-trade risk, daily loss limit, max
concurrent positions, and a filesystem kill switch. The execution layer MUST
consult this before every order — it is the single safety chokepoint.
"""
import os
import logging
from dataclasses import dataclass, field

logger = logging.getLogger("risk_manager")


@dataclass
class RiskState:
    realized_pnl_inr: float = 0.0
    open_positions: dict = field(default_factory=dict)  # symbol -> qty*entry_price notional

    def total_open_notional(self) -> float:
        return sum(self.open_positions.values())


class RiskManager:
    def __init__(self, risk_config, kill_switch_path: str = "KILL_SWITCH"):
        self.cfg = risk_config
        self.kill_switch_path = kill_switch_path
        self.state = RiskState()

    def kill_switch_active(self) -> bool:
        return os.path.exists(self.kill_switch_path)

    def daily_loss_limit_hit(self) -> bool:
        return self.state.realized_pnl_inr <= -self.cfg.max_daily_loss_inr

    def position_size(self, price: float, stop_loss_price: float) -> int:
        """
        Sizes a position so that if stopped out, the loss equals risk_per_trade_inr.
        Returns 0 (no trade) if the calculation isn't sane (e.g. zero risk distance)
        or would exceed available daily capital.
        """
        if price <= 0 or stop_loss_price <= 0:
            return 0
        risk_per_share = abs(price - stop_loss_price)
        if risk_per_share <= 0:
            return 0

        qty_by_risk = int(self.cfg.risk_per_trade_inr // risk_per_share)
        max_qty_by_capital = int(self.cfg.daily_capital_inr // price)
        qty = max(0, min(qty_by_risk, max_qty_by_capital))
        return qty

    def can_open_new_position(self, symbol: str) -> tuple[bool, str]:
        if self.kill_switch_active():
            return False, f"Kill switch file '{self.kill_switch_path}' present — no new orders."
        if self.daily_loss_limit_hit():
            return False, (
                f"Daily loss limit hit (realized P&L {self.state.realized_pnl_inr:.2f} <= "
                f"-{self.cfg.max_daily_loss_inr:.2f}). No new orders today."
            )
        if symbol in self.state.open_positions:
            return False, f"{symbol} already has an open position."
        if len(self.state.open_positions) >= self.cfg.max_concurrent_positions:
            return False, (
                f"Max concurrent positions ({self.cfg.max_concurrent_positions}) reached."
            )
        return True, "ok"

    def register_open(self, symbol: str, notional_inr: float):
        self.state.open_positions[symbol] = notional_inr

    def register_close(self, symbol: str, realized_pnl_inr: float):
        self.state.open_positions.pop(symbol, None)
        self.state.realized_pnl_inr += realized_pnl_inr
        logger.info(
            "Closed %s, P&L %.2f, cumulative today %.2f (limit -%.2f)",
            symbol, realized_pnl_inr, self.state.realized_pnl_inr, self.cfg.max_daily_loss_inr,
        )
        if self.daily_loss_limit_hit():
            logger.warning("Daily loss limit reached — writing kill switch file.")
            with open(self.kill_switch_path, "w") as f:
                f.write("Auto-triggered: daily loss limit reached.\n")
