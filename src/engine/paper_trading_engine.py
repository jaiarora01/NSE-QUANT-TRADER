"""
Automated paper trading engine with real-time signal generation and order tracking.

This runs continuously during market hours, generates signals, applies filters,
and simulates order execution. All trades are logged to CSV for analysis.
"""
import logging
import time
import pandas as pd
from datetime import datetime, time as dtime
from pathlib import Path
from typing import Optional

from src.data.universe import get_universe
from src.data.feed import get_historical_bars
from src.strategy.signal_engine import latest_signal
from src.strategy.filters import apply_all_filters, minimum_holding_period_check
from src.risk.risk_manager import RiskManager
from src.risk.stop_loss import StopLossManager, calculate_atr
from src.execution.order_manager import PaperBroker

logger = logging.getLogger("paper_trading_engine")


class PaperTradingEngine:
    """
    Real-time paper trading engine with filters and position tracking.

    Runs continuously during market hours, polling symbols at specified interval.
    """

    def __init__(self, config, weights: dict,
                 poll_seconds: int = 60,
                 min_hold_bars: int = 4,
                 volume_filter: bool = True,
                 time_filter: bool = True,
                 log_dir: str = "paper_trading_logs"):
        """
        Initialize paper trading engine.

        Args:
            config: AppConfig object
            weights: indicator weights dict
            poll_seconds: seconds between polls
            min_hold_bars: minimum holding period in bars
            volume_filter: enable volume filter
            time_filter: enable time-of-day filter
            log_dir: directory for trade logs
        """
        self.config = config
        self.weights = weights
        self.poll_seconds = poll_seconds
        self.min_hold_bars = min_hold_bars
        self.volume_filter_enabled = volume_filter
        self.time_filter_enabled = time_filter

        # Initialize components
        self.risk_manager = RiskManager(config.risk, kill_switch_path=config.kill_switch_path)
        self.stop_loss_manager = StopLossManager(config.risk)
        self.paper_broker = PaperBroker()
        self.universe = get_universe()

        # Position tracking
        self.open_positions = {}  # symbol -> {entry_price, qty, entry_time, fill, stop_loss, highest_price}

        # Logging
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.setup_logging()

    def setup_logging(self):
        """Setup CSV logging for trades and signals."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Trade log
        self.trade_log_path = self.log_dir / f"trades_{timestamp}.csv"
        trade_cols = ["timestamp", "symbol", "side", "entry_price", "exit_price",
                      "qty", "entry_time", "exit_time", "hold_bars", "gross_pnl",
                      "net_pnl", "entry_signal_score", "exit_signal_score", "exit_reason"]
        pd.DataFrame(columns=trade_cols).to_csv(self.trade_log_path, index=False)

        # Signal log
        self.signal_log_path = self.log_dir / f"signals_{timestamp}.csv"
        signal_cols = ["timestamp", "symbol", "signal_score", "signal_action",
                       "filtered", "filter_reason", "position_status"]
        pd.DataFrame(columns=signal_cols).to_csv(self.signal_log_path, index=False)

        # Daily summary log
        self.summary_log_path = self.log_dir / f"daily_summary_{timestamp}.csv"
        summary_cols = ["date", "total_trades", "open_positions", "realized_pnl",
                        "unrealized_pnl", "total_pnl", "win_rate", "signals_generated", "signals_filtered"]
        pd.DataFrame(columns=summary_cols).to_csv(self.summary_log_path, index=False)

        logger.info("Logging initialized:")
        logger.info(f"  Trades: {self.trade_log_path}")
        logger.info(f"  Signals: {self.signal_log_path}")
        logger.info(f"  Summary: {self.summary_log_path}")

    def _within_market_hours(self) -> bool:
        """Check if current time is within market hours."""
        now = datetime.now().time()
        open_h, open_m = map(int, self.config.market_open.split(":"))
        close_h, close_m = map(int, self.config.market_close.split(":"))
        return dtime(open_h, open_m) <= now <= dtime(close_h, close_m)

    def _past_square_off(self) -> bool:
        """Check if past square-off time."""
        now = datetime.now().time()
        sqoff_h, sqoff_m = map(int, self.config.square_off_time.split(":"))
        return now >= dtime(sqoff_h, sqoff_m)

    def _get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for symbol (last close from historical data)."""
        try:
            df = get_historical_bars(symbol, period="2d", interval="15m")
            if df.empty:
                return None
            return float(df["close"].iloc[-1])
        except Exception as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None

    def _log_signal(self, symbol: str, signal, filtered: bool, filter_reason: str, position_status: str):
        """Log signal to CSV."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "signal_score": signal.score,
            "signal_action": signal.action,
            "filtered": filtered,
            "filter_reason": filter_reason,
            "position_status": position_status
        }
        pd.DataFrame([log_entry]).to_csv(self.signal_log_path, mode='a', header=False, index=False)

    def _log_trade(self, symbol: str, position: dict, exit_price: float, exit_signal, exit_reason: str = "signal"):
        """Log completed trade to CSV."""
        hold_bars = int((datetime.now() - position["entry_time"]).total_seconds() / (15 * 60))
        gross_pnl = (exit_price - position["entry_price"]) * position["qty"]
        # Simplified cost model: 0.13% round-trip
        cost = 0.0013 * position["entry_price"] * position["qty"]
        net_pnl = gross_pnl - cost

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "side": "LONG",
            "entry_price": position["entry_price"],
            "exit_price": exit_price,
            "qty": position["qty"],
            "entry_time": position["entry_time"].isoformat(),
            "exit_time": datetime.now().isoformat(),
            "hold_bars": hold_bars,
            "gross_pnl": round(gross_pnl, 2),
            "net_pnl": round(net_pnl, 2),
            "entry_signal_score": position.get("entry_signal_score", 0),
            "exit_signal_score": exit_signal.score,
            "exit_reason": exit_reason
        }
        pd.DataFrame([log_entry]).to_csv(self.trade_log_path, mode='a', header=False, index=False)

        # Update risk manager
        self.risk_manager.register_close(symbol, net_pnl)

        logger.info(f"Trade closed: {symbol} | Entry: ₹{position['entry_price']:.2f} | "
                    f"Exit: ₹{exit_price:.2f} | P&L: ₹{net_pnl:.2f} | Hold: {hold_bars} bars")

    def process_symbol(self, symbol: str):
        """Process one symbol: generate signal, apply filters, execute if needed."""
        try:
            # Get recent data
            df = get_historical_bars(symbol, period="5d", interval="15m")
            if df.empty or len(df) < 30:
                return

            # Generate signal
            signal = latest_signal(df, symbol, self.weights)
            current_price = float(df["close"].iloc[-1])
            current_time = df.index[-1] if isinstance(df.index[-1], pd.Timestamp) else pd.Timestamp.now()

            # Check if we have an open position
            has_position = symbol in self.open_positions

            # ENTRY LOGIC
            if not has_position and signal.action == "BUY":
                # Check risk manager
                can_open, reason = self.risk_manager.can_open_new_position(symbol)
                if not can_open:
                    self._log_signal(symbol, signal, True, f"Risk: {reason}", "no_position")
                    return

                # Apply filters
                last_row = df.iloc[-1]
                if not apply_all_filters(last_row, df, current_time,
                                          self.volume_filter_enabled, self.time_filter_enabled):
                    self._log_signal(symbol, signal, True, "Filters failed", "no_position")
                    return

                # Calculate stop-loss
                atr_val = None
                if self.stop_loss_manager.stop_type == "atr" and len(df) > 14:
                    df["atr"] = calculate_atr(df)
                    atr_val = df["atr"].iloc[-1]

                # Execute entry
                stop_price = current_price * 0.99  # Fallback 1% stop
                if self.stop_loss_manager.use_stop_loss:
                    stop_price = self.stop_loss_manager.calculate_initial_stop(current_price, atr_val)

                qty = self.risk_manager.position_size(current_price, stop_price)
                if qty <= 0:
                    self._log_signal(symbol, signal, True, "Position size = 0", "no_position")
                    return

                fill = self.paper_broker.place_order(symbol, qty, "B", current_price)

                self.open_positions[symbol] = {
                    "entry_price": fill.price,
                    "qty": fill.qty,
                    "entry_time": datetime.now(),
                    "entry_signal_score": signal.score,
                    "fill": fill,
                    "stop_loss": stop_price,
                    "highest_price": fill.price
                }

                self.risk_manager.register_open(symbol, fill.qty * fill.price)
                self._log_signal(symbol, signal, False, "Executed entry", "opened")

                logger.info(f"Entry: {symbol} | Price: ₹{fill.price:.2f} | Qty: {fill.qty} | "
                            f"Score: {signal.score:.3f} | Stop: ₹{stop_price:.2f}")

            # EXIT LOGIC (check stop-loss first, then signal)
            elif has_position:
                position = self.open_positions[symbol]
                exit_triggered = False
                exit_reason = None

                # 1. Check stop-loss FIRST
                if self.stop_loss_manager.is_stop_hit(current_price, position["stop_loss"]):
                    exit_triggered = True
                    exit_reason = "stop_loss"
                    logger.info(f"Stop-loss hit: {symbol} | Entry: ₹{position['entry_price']:.2f} | "
                               f"Stop: ₹{position['stop_loss']:.2f} | Current: ₹{current_price:.2f}")

                # 2. Update trailing stop if enabled
                elif self.stop_loss_manager.use_trailing and current_price > position["highest_price"]:
                    position["highest_price"] = current_price
                    old_stop = position["stop_loss"]
                    position["stop_loss"] = self.stop_loss_manager.update_stop(old_stop, current_price)
                    if position["stop_loss"] > old_stop:
                        logger.info(f"Trailing stop raised: {symbol} | ₹{old_stop:.2f} → ₹{position['stop_loss']:.2f}")

                # 3. Check signal-based exit
                if not exit_triggered and signal.action == "SELL":
                    # Check minimum hold period
                    if not minimum_holding_period_check(position["entry_time"],
                                                          pd.Timestamp.now(), self.min_hold_bars):
                        self._log_signal(symbol, signal, True, "Min hold not met", "holding")
                        return

                    # Check time filter for exits
                    if self.time_filter_enabled:
                        last_row = df.iloc[-1]
                        if not apply_all_filters(last_row, df, current_time, False, True):
                            self._log_signal(symbol, signal, True, "Time filter failed", "holding")
                            return

                    exit_triggered = True
                    exit_reason = "signal"

                # Execute exit if triggered
                if exit_triggered:
                    fill = self.paper_broker.place_order(symbol, position["qty"], "S", current_price)
                    self._log_trade(symbol, position, fill.price, signal, exit_reason)
                    self._log_signal(symbol, signal, False, f"Executed exit ({exit_reason})", "closed")

                    logger.info(f"Exit: {symbol} | Price: ₹{fill.price:.2f} | Reason: {exit_reason}")
                    del self.open_positions[symbol]
                else:
                    # Still holding
                    self._log_signal(symbol, signal, False, "Holding position", "holding")

            else:
                # No action taken
                status = "holding" if has_position else "no_position"
                self._log_signal(symbol, signal, False, "No action", status)

        except Exception:
            logger.exception(f"Error processing {symbol}")

    def square_off_all(self):
        """Force close all open positions at end of day."""
        logger.info(f"Square-off time reached. Closing {len(self.open_positions)} positions.")

        for symbol in list(self.open_positions.keys()):
            try:
                current_price = self._get_current_price(symbol)
                if current_price is None:
                    logger.warning(f"Could not get price for {symbol} during square-off")
                    continue

                position = self.open_positions[symbol]
                fill = self.paper_broker.place_order(symbol, position["qty"], "S", current_price)

                # Create dummy signal for logging
                from src.strategy.signal_engine import Signal
                dummy_signal = Signal(
                    timestamp=pd.Timestamp.now(),
                    symbol=symbol,
                    score=0.0,
                    action="SELL",
                    components={}
                )

                self._log_trade(symbol, position, fill.price, dummy_signal)
                del self.open_positions[symbol]

                logger.info(f"Square-off: {symbol} at ₹{fill.price:.2f}")

            except Exception:
                logger.exception(f"Error during square-off for {symbol}")

    def log_daily_summary(self):
        """Log daily summary statistics."""
        try:
            # Load trade log
            if self.trade_log_path.exists():
                trades_df = pd.read_csv(self.trade_log_path)

                if len(trades_df) > 0:
                    total_trades = len(trades_df)
                    realized_pnl = trades_df["net_pnl"].sum()
                    wins = (trades_df["net_pnl"] > 0).sum()
                    win_rate = wins / total_trades if total_trades > 0 else 0
                else:
                    total_trades = 0
                    realized_pnl = 0
                    win_rate = 0
            else:
                total_trades = 0
                realized_pnl = 0
                win_rate = 0

            # Load signal log
            if self.signal_log_path.exists():
                signals_df = pd.read_csv(self.signal_log_path)
                signals_generated = len(signals_df)
                signals_filtered = (signals_df["filtered"] == True).sum()
            else:
                signals_generated = 0
                signals_filtered = 0

            # Calculate unrealized P&L
            unrealized_pnl = 0
            for symbol, position in self.open_positions.items():
                current_price = self._get_current_price(symbol)
                if current_price:
                    unrealized_pnl += (current_price - position["entry_price"]) * position["qty"]

            summary = {
                "date": datetime.now().date().isoformat(),
                "total_trades": total_trades,
                "open_positions": len(self.open_positions),
                "realized_pnl": round(realized_pnl, 2),
                "unrealized_pnl": round(unrealized_pnl, 2),
                "total_pnl": round(realized_pnl + unrealized_pnl, 2),
                "win_rate": round(win_rate, 3),
                "signals_generated": signals_generated,
                "signals_filtered": signals_filtered
            }

            pd.DataFrame([summary]).to_csv(self.summary_log_path, mode='a', header=False, index=False)

            logger.info("=" * 80)
            logger.info("DAILY SUMMARY")
            logger.info("=" * 80)
            logger.info(f"Total trades: {total_trades}")
            logger.info(f"Open positions: {len(self.open_positions)}")
            logger.info(f"Realized P&L: ₹{realized_pnl:.2f}")
            logger.info(f"Unrealized P&L: ₹{unrealized_pnl:.2f}")
            logger.info(f"Total P&L: ₹{realized_pnl + unrealized_pnl:.2f}")
            logger.info(f"Win rate: {win_rate*100:.1f}%")
            logger.info(f"Signals generated: {signals_generated}")
            logger.info(f"Signals filtered: {signals_filtered} ({signals_filtered/signals_generated*100:.1f}%)")
            logger.info("=" * 80)

        except Exception:
            logger.exception("Error logging daily summary")

    def run_once(self):
        """One iteration: process all symbols."""
        if self.risk_manager.kill_switch_active():
            logger.warning("Kill switch active - skipping cycle")
            return

        if self._past_square_off():
            self.square_off_all()
            return

        logger.info(f"Processing {len(self.universe)} symbols...")
        for symbol in self.universe:
            self.process_symbol(symbol)

        logger.info(f"Cycle complete. Open positions: {len(self.open_positions)}")

    def run_forever(self):
        """Main loop: run continuously during market hours."""
        logger.info("=" * 80)
        logger.info("PAPER TRADING ENGINE STARTED")
        logger.info("=" * 80)
        logger.info(f"Universe: {len(self.universe)} symbols")
        logger.info(f"Poll interval: {self.poll_seconds}s")
        logger.info(f"Filters: Volume={self.volume_filter_enabled}, Time={self.time_filter_enabled}")
        logger.info(f"Min hold: {self.min_hold_bars} bars")
        logger.info("=" * 80)

        last_summary_date = None

        try:
            while True:
                current_date = datetime.now().date()

                # Log daily summary at end of day
                if last_summary_date != current_date and last_summary_date is not None:
                    self.log_daily_summary()
                last_summary_date = current_date

                if not self._within_market_hours():
                    logger.info(f"Outside market hours ({self.config.market_open}-{self.config.market_close}). "
                                f"Sleeping for {self.poll_seconds}s...")
                    time.sleep(self.poll_seconds)
                    continue

                self.run_once()
                time.sleep(self.poll_seconds)

        except KeyboardInterrupt:
            logger.info("\nShutdown requested. Closing open positions...")
            self.square_off_all()
            self.log_daily_summary()
            logger.info("Paper trading engine stopped.")

        except Exception:
            logger.exception("Fatal error in paper trading engine")
            self.square_off_all()
            raise
