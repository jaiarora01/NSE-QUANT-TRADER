"""
Test regime-based strategy using ADX for market classification.

Routes signals to appropriate thresholds based on whether market is
trending (lower threshold) or ranging (higher threshold).
"""
import logging
import sys
import pandas as pd
from config import CONFIG
from src.data.universe import get_universe
from src.strategy.signal_engine import generate_signals
from src.strategy.regime import add_regime_to_signals, regime_strategy_router
from src.risk.cost_model import CostAssumptions, round_trip_cost_pct
from src.data.feed import get_historical_bars

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("test_regime")


def backtest_with_regime(symbol: str, weights: dict, period: str = "60d",
                         interval: str = "15m", capital_per_trade: float = 5000.0):
    """Backtest with regime-based routing."""
    df = get_historical_bars(symbol, period=period, interval=interval)
    if df.empty or len(df) < 30:
        return {"symbol": symbol, "trades": 0, "note": "insufficient data"}

    # Generate base signals
    signals = generate_signals(df, symbol, weights)

    # Add regime classification
    signals = add_regime_to_signals(signals)

    # Override signal_action with regime-based routing
    def route_signal(row):
        return regime_strategy_router(
            row["regime"],
            row["signal_score"],
            trend_threshold=0.20,      # lower for trending
            reversion_threshold=0.30   # higher for ranging
        )

    signals["signal_action_regime"] = signals.apply(route_signal, axis=1)

    # Run backtest with regime-based actions
    cost_pct = round_trip_cost_pct(CostAssumptions()) / 100.0
    position = None
    trades = []
    regime_counts = {"trending": 0, "ranging": 0, "transitional": 0, "unknown": 0}

    for ts, row in signals.iterrows():
        action = row["signal_action_regime"]
        price = row["close"]
        regime = row["regime"]

        if pd.isna(price):
            continue

        if position is None and action == "BUY":
            qty = max(1, int(capital_per_trade // price))
            position = {"entry_price": price, "qty": qty, "entry_time": ts, "entry_regime": regime}
            regime_counts[regime] += 1

        elif position is not None and action == "SELL":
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
                "entry_regime": position["entry_regime"],
                "exit_regime": regime,
            })
            position = None

    total_net = sum(t["net_pnl"] for t in trades)
    wins = [t for t in trades if t["net_pnl"] > 0]

    # Analyze by regime
    trending_trades = [t for t in trades if t["entry_regime"] == "trending"]
    ranging_trades = [t for t in trades if t["entry_regime"] == "ranging"]

    return {
        "symbol": symbol,
        "trades": len(trades),
        "win_rate": round(len(wins) / len(trades), 3) if trades else 0.0,
        "total_net_pnl_inr": round(total_net, 2),
        "avg_net_pnl_per_trade_inr": round(total_net / len(trades), 2) if trades else 0.0,
        "trending_trades": len(trending_trades),
        "ranging_trades": len(ranging_trades),
        "trending_pnl": round(sum(t["net_pnl"] for t in trending_trades), 2) if trending_trades else 0.0,
        "ranging_pnl": round(sum(t["net_pnl"] for t in ranging_trades), 2) if ranging_trades else 0.0,
        "trade_log": trades,
    }


if __name__ == "__main__":
    universe = get_universe()
    weights = CONFIG.weights.normalized()

    logger.info("=" * 80)
    logger.info("REGIME-BASED BACKTEST")
    logger.info("=" * 80)
    logger.info("Regime classification: ADX-based")
    logger.info("  - Trending (ADX > 25): threshold ±0.20")
    logger.info("  - Ranging (ADX < 20): threshold ±0.30")
    logger.info("  - Transitional (ADX 20-25): threshold ±0.25")
    logger.info("=" * 80)

    results = []
    for symbol in universe:
        try:
            r = backtest_with_regime(symbol, weights, period="60d", interval="15m")
            results.append(r)
            logger.info(
                "Backtested %s: %s trades, net P&L %.2f (trending: %d/%.2f, ranging: %d/%.2f)",
                symbol, r.get("trades", 0), r.get("total_net_pnl_inr", 0.0),
                r.get("trending_trades", 0), r.get("trending_pnl", 0.0),
                r.get("ranging_trades", 0), r.get("ranging_pnl", 0.0)
            )
        except Exception:
            logger.exception("Backtest failed for %s", symbol)

    summary_cols = ["symbol", "trades", "win_rate", "total_net_pnl_inr",
                     "avg_net_pnl_per_trade_inr", "trending_trades",
                     "ranging_trades", "trending_pnl", "ranging_pnl"]
    df_results = pd.DataFrame([{k: r.get(k) for k in summary_cols} for r in results])

    print("\n" + "=" * 80)
    print("REGIME-BASED BACKTEST SUMMARY")
    print("=" * 80)
    print(df_results.sort_values("total_net_pnl_inr", ascending=False).to_string(index=False))

    print(f"\nAggregate net P&L: {df_results['total_net_pnl_inr'].sum():.2f} INR")
    print(f"Total trades: {df_results['trades'].sum()}")
    print(f"Trending trades: {df_results['trending_trades'].sum()} (P&L: {df_results['trending_pnl'].sum():.2f})")
    print(f"Ranging trades: {df_results['ranging_trades'].sum()} (P&L: {df_results['ranging_pnl'].sum():.2f})")
