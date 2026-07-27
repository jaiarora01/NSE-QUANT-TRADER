"""
Enhanced backtest engine with filters and minimum holding period.

Improvements over basic backtest_engine.py:
- Volume filter
- Time-of-day filter
- Minimum holding period enforcement
- Better exit logic
"""
import logging
import pandas as pd
from src.strategy.signal_engine import generate_signals
from src.strategy.filters import apply_all_filters, minimum_holding_period_check
from src.risk.cost_model import CostAssumptions, round_trip_cost_pct
from src.data.feed import get_historical_bars

logger = logging.getLogger("backtest_engine_enhanced")


def backtest_symbol_enhanced(symbol: str, weights: dict, period: str = "180d",
                              interval: str = "15m", capital_per_trade: float = 5000.0,
                              cost_assumptions: CostAssumptions = CostAssumptions(),
                              min_hold_bars: int = 4,
                              volume_filter: bool = True,
                              time_filter: bool = True) -> dict:
    """
    Enhanced backtest with filters.

    Args:
        symbol: stock symbol
        weights: indicator weights
        period: historical data period
        interval: bar interval
        capital_per_trade: capital allocated per trade
        cost_assumptions: transaction cost model
        min_hold_bars: minimum bars to hold position
        volume_filter: enable volume filter
        time_filter: enable time-of-day filter

    Returns:
        dict with backtest results including trades list
    """
    df = get_historical_bars(symbol, period=period, interval=interval)
    if df.empty or len(df) < 30:
        return {"symbol": symbol, "trades": 0, "note": "insufficient data"}

    signals = generate_signals(df, symbol, weights)
    cost_pct = round_trip_cost_pct(cost_assumptions) / 100.0

    # Parse interval for min hold calculation
    interval_minutes = 15  # default
    if interval.endswith('m'):
        interval_minutes = int(interval[:-1])
    elif interval.endswith('h'):
        interval_minutes = int(interval[:-1]) * 60

    position = None  # dict: entry_price, qty, entry_time
    trades = []
    filtered_entry_count = 0
    filtered_exit_count = 0

    for ts, row in signals.iterrows():
        action = row["signal_action"]
        price = row["close"]

        if pd.isna(price):
            continue

        # ENTRY LOGIC
        if position is None and action == "BUY":
            # Apply entry filters
            if not apply_all_filters(row, signals, ts, volume_filter, time_filter):
                filtered_entry_count += 1
                continue

            qty = max(1, int(capital_per_trade // price))
            position = {"entry_price": price, "qty": qty, "entry_time": ts}

        # EXIT LOGIC
        elif position is not None and action == "SELL":
            # Check minimum holding period
            if not minimum_holding_period_check(position["entry_time"], ts,
                                                 min_hold_bars, interval_minutes):
                filtered_exit_count += 1
                continue

            # Apply time filter for exits too (don't exit in bad windows)
            if time_filter and not apply_all_filters(row, signals, ts, False, True):
                filtered_exit_count += 1
                continue

            exit_price = price
            gross_pnl = (exit_price - position["entry_price"]) * position["qty"]
            cost = cost_pct * position["entry_price"] * position["qty"]
            net_pnl = gross_pnl - cost

            trades.append({
                "entry_time": position["entry_time"],
                "exit_time": ts,
                "entry_price": position["entry_price"],
                "exit_price": exit_price,
                "qty": position["qty"],
                "gross_pnl": gross_pnl,
                "cost": cost,
                "net_pnl": net_pnl,
                "hold_bars": len(signals.loc[position["entry_time"]:ts]) - 1,
            })
            position = None

    total_net = sum(t["net_pnl"] for t in trades)
    wins = [t for t in trades if t["net_pnl"] > 0]

    return {
        "symbol": symbol,
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 3) if trades else 0.0,
        "total_net_pnl_inr": round(total_net, 2),
        "avg_net_pnl_per_trade_inr": round(total_net / len(trades), 2) if trades else 0.0,
        "filtered_entries": filtered_entry_count,
        "filtered_exits": filtered_exit_count,
        "avg_hold_bars": round(sum(t["hold_bars"] for t in trades) / len(trades), 1) if trades else 0.0,
        "trade_log": trades,
    }


def run_backtest_enhanced(universe: list, weights: dict, period: str = "180d",
                          interval: str = "15m", capital_per_trade: float = 5000.0,
                          min_hold_bars: int = 4,
                          volume_filter: bool = True,
                          time_filter: bool = True) -> pd.DataFrame:
    """
    Run enhanced backtest across entire universe.

    Args:
        universe: list of symbols
        weights: indicator weights
        period: historical data period
        interval: bar interval
        capital_per_trade: capital per trade
        min_hold_bars: minimum holding period
        volume_filter: enable volume filter
        time_filter: enable time-of-day filter

    Returns:
        DataFrame with results
    """
    results = []
    for symbol in universe:
        try:
            r = backtest_symbol_enhanced(
                symbol, weights, period, interval, capital_per_trade,
                min_hold_bars=min_hold_bars,
                volume_filter=volume_filter,
                time_filter=time_filter
            )
            results.append(r)
            logger.info(
                "Backtested %s: %s trades (filtered: %d entries, %d exits), "
                "net P&L %.2f, avg hold %.1f bars",
                symbol, r.get("trades", 0),
                r.get("filtered_entries", 0), r.get("filtered_exits", 0),
                r.get("total_net_pnl_inr", 0.0), r.get("avg_hold_bars", 0.0)
            )
        except Exception:
            logger.exception("Backtest failed for %s", symbol)

    summary_cols = ["symbol", "trades", "win_rate", "total_net_pnl_inr",
                     "avg_net_pnl_per_trade_inr", "filtered_entries",
                     "filtered_exits", "avg_hold_bars"]
    return pd.DataFrame([{k: r.get(k) for k in summary_cols} for r in results])
