"""
Runs continuously during market hours: polls each symbol in the universe,
computes the composite signal on recent bars, and asks the OrderManager to
act. Positions are force-closed at the configured square-off time since this
is intraday-only. Checks the kill switch every loop, not just at startup.
"""
import time
import logging
from datetime import datetime, time as dtime

from src.data.feed import get_historical_bars
from src.strategy.signal_engine import latest_signal
from src.data.universe import get_universe

logger = logging.getLogger("live_engine")


def _parse_hhmm(s: str) -> dtime:
    h, m = map(int, s.split(":"))
    return dtime(h, m)


class LiveEngine:
    def __init__(self, config, order_manager, poll_seconds: int = 60):
        self.cfg = config
        self.order_manager = order_manager
        self.poll_seconds = poll_seconds
        self.universe = get_universe()
        self.weights = config.weights.normalized()
        self.open_entries = {}  # symbol -> entry_price, for stop-loss/square-off bookkeeping

    def _within_market_hours(self) -> bool:
        now = datetime.now().time()
        return _parse_hhmm(self.cfg.market_open) <= now <= _parse_hhmm(self.cfg.market_close)

    def _past_square_off(self) -> bool:
        now = datetime.now().time()
        return now >= _parse_hhmm(self.cfg.square_off_time)

    def _square_off_all(self):
        for symbol, entry_price in list(self.open_entries.items()):
            df = get_historical_bars(symbol, period="5d", interval="15m")
            if df.empty:
                continue
            last_price = float(df["close"].iloc[-1])
            qty = int(self.order_manager.risk.state.open_positions.get(symbol, 0) // entry_price)
            if qty > 0:
                self.order_manager.sell_to_close(symbol, last_price, entry_price, qty)
            self.open_entries.pop(symbol, None)
        logger.info("Square-off complete for all open positions.")

    def run_once(self):
        """One pass over the universe — exposed separately so it's testable
        without an infinite loop."""
        if self.order_manager.risk.kill_switch_active():
            logger.warning("Kill switch present — skipping this cycle.")
            return

        if self._past_square_off():
            self._square_off_all()
            return

        for symbol in self.universe:
            try:
                df = get_historical_bars(symbol, period="5d", interval="15m")
                if df.empty or len(df) < 25:
                    continue
                sig = latest_signal(df, symbol, self.weights)
                last_price = float(df["close"].iloc[-1])

                if sig.action == "BUY" and symbol not in self.open_entries:
                    stop_loss = last_price * 0.99  # simple 1% stop; tune as needed
                    fill = self.order_manager.buy(symbol, last_price, stop_loss)
                    if fill:
                        self.open_entries[symbol] = fill.price

                elif sig.action == "SELL" and symbol in self.open_entries:
                    entry_price = self.open_entries[symbol]
                    qty = int(self.order_manager.risk.state.open_positions.get(symbol, 0) // entry_price)
                    if qty > 0:
                        self.order_manager.sell_to_close(symbol, last_price, entry_price, qty)
                    self.open_entries.pop(symbol, None)

            except Exception:
                logger.exception("Error processing %s", symbol)

    def run_forever(self):
        logger.info("Live engine starting. Mode=%s. Universe size=%d.",
                     self.order_manager.trading_mode, len(self.universe))
        while True:
            if not self._within_market_hours():
                logger.info("Outside market hours (%s - %s). Sleeping.",
                             self.cfg.market_open, self.cfg.market_close)
                time.sleep(self.poll_seconds)
                continue
            self.run_once()
            time.sleep(self.poll_seconds)
