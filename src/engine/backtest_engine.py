"""
Runs the composite strategy over historical bars for each symbol in the
universe, simulates trades with the cost model applied, and reports metrics.
This shares signal_engine.py with the live engine — the only difference is
the data source and the fact that fills are simulated against already-known
historical prices.
"""
import logging
import pandas as pd
from src.strategy.signal_engine import generate_signals
from src.risk.cost_model import CostAssumptions, round_trip_cost_pct
from src.risk.stop_loss import StopLossManager, calculate_atr
from src.data.feed import get_historical_bars

logger = logging.getLogger("backtest_engine")


def backtest_symbol(symbol: str, weights: dict, period: str = "180d",
                     interval: str = "15m", capital_per_trade: float = 5000.0,
                     cost_assumptions: CostAssumptions = CostAssumptions(),
                     stop_loss_manager: StopLossManager = None) -> dict:
    df = get_historical_bars(symbol, period=period, interval=interval)
    if df.empty or len(df) < 30:
        return {"symbol": symbol, "trades": 0, "note": "insufficient data"}

    # Calculate ATR if needed for stop-loss
    if stop_loss_manager and stop_loss_manager.stop_type == "atr":
        df["atr"] = calculate_atr(df)

    signals = generate_signals(df, symbol, weights)
    cost_pct = round_trip_cost_pct(cost_assumptions) / 100.0

    position = None  # dict: entry_price, qty, stop_loss, entry_time
    trades = []
    stops_hit = 0

    for ts, row in signals.iterrows():
        action = row["signal_action"]
        price = row["close"]
        if pd.isna(price):
            continue

        if position is None and action == "BUY":
            qty = max(1, int(capital_per_trade // price))

            # Calculate initial stop-loss
            stop_price = 0.0
            if stop_loss_manager:
                atr_val = row.get("atr", None)
                stop_price = stop_loss_manager.calculate_initial_stop(price, atr_val)

            position = {
                "entry_price": price,
                "qty": qty,
                "entry_time": ts,
                "stop_loss": stop_price,
                "highest_price": price  # For trailing stops
            }

        elif position is not None:
            exit_price = None
            exit_reason = None

            # Check stop-loss FIRST
            if stop_loss_manager and stop_loss_manager.is_stop_hit(price, position["stop_loss"]):
                exit_price = position["stop_loss"]
                exit_reason = "stop_loss"
                stops_hit += 1
                logger.debug(
                    "%s stop-loss hit at %.2f (entry: %.2f, loss: %.1f%%)",
                    symbol, exit_price, position["entry_price"],
                    ((exit_price - position["entry_price"]) / position["entry_price"]) * 100
                )

            # Update trailing stop if enabled
            elif stop_loss_manager and stop_loss_manager.use_trailing:
                if price > position["highest_price"]:
                    position["highest_price"] = price
                    old_stop = position["stop_loss"]
                    position["stop_loss"] = stop_loss_manager.update_stop(old_stop, price)

            # Check signal-based exit
            if exit_price is None and action == "SELL":
                exit_price = price
                exit_reason = "signal"

            # Execute exit if triggered
            if exit_price is not None:
                gross_pnl = (exit_price - position["entry_price"]) * position["qty"]
                cost = cost_pct * position["entry_price"] * position["qty"]
                net_pnl = gross_pnl - cost
                trades.append({
                    "entry_time": position["entry_time"], "exit_time": ts,
                    "entry_price": position["entry_price"], "exit_price": exit_price,
                    "qty": position["qty"], "gross_pnl": gross_pnl, "cost": cost,
                    "net_pnl": net_pnl, "exit_reason": exit_reason
                })
                position = None

    total_net = sum(t["net_pnl"] for t in trades)
    wins = [t for t in trades if t["net_pnl"] > 0]
    signal_exits = len([t for t in trades if t.get("exit_reason") == "signal"])

    return {
        "symbol": symbol,
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 3) if trades else 0.0,
        "total_net_pnl_inr": round(total_net, 2),
        "avg_net_pnl_per_trade_inr": round(total_net / len(trades), 2) if trades else 0.0,
        "stops_hit": stops_hit,
        "signal_exits": signal_exits,
        "trade_log": trades,
    }


def run_backtest(universe: list, weights: dict, period: str = "180d",
                  interval: str = "15m", capital_per_trade: float = 5000.0,
                  stop_loss_manager: StopLossManager = None) -> pd.DataFrame:
    results = []
    for symbol in universe:
        try:
            r = backtest_symbol(symbol, weights, period, interval, capital_per_trade,
                              stop_loss_manager=stop_loss_manager)
            results.append(r)
            logger.info("Backtested %s: %s trades, net P&L %.2f, stops hit: %s",
                         symbol, r.get("trades", 0), r.get("total_net_pnl_inr", 0.0),
                         r.get("stops_hit", 0))
        except Exception:
            logger.exception("Backtest failed for %s", symbol)
    summary_cols = ["symbol", "trades", "win_rate", "total_net_pnl_inr",
                    "avg_net_pnl_per_trade_inr", "stops_hit", "signal_exits"]
    return pd.DataFrame([{k: r.get(k) for k in summary_cols} for r in results])
