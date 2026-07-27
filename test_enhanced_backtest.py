"""
Test enhanced backtest with filters on 15-minute bars.
"""
import logging
import sys
from config import CONFIG
from src.data.universe import get_universe
from src.engine.backtest_engine_enhanced import run_backtest_enhanced

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("test_enhanced")

if __name__ == "__main__":
    universe = get_universe()
    weights = CONFIG.weights.normalized()

    logger.info("=" * 80)
    logger.info("ENHANCED BACKTEST WITH FILTERS")
    logger.info("=" * 80)
    logger.info("Filters enabled:")
    logger.info("  - Volume filter: YES (above-average volume only)")
    logger.info("  - Time-of-day filter: YES (avoid first/last 30 mins)")
    logger.info("  - Minimum hold: 4 bars (1 hour)")
    logger.info("=" * 80)

    results = run_backtest_enhanced(
        universe,
        weights,
        period="60d",
        interval="15m",
        capital_per_trade=5000.0,
        min_hold_bars=4,
        volume_filter=True,
        time_filter=True,
    )

    print("\n" + "=" * 80)
    print("ENHANCED BACKTEST SUMMARY (with filters)")
    print("=" * 80)
    print(results.sort_values("total_net_pnl_inr", ascending=False).to_string(index=False))

    print(f"\nAggregate net P&L: {results['total_net_pnl_inr'].sum():.2f} INR")
    print(f"Total trades: {results['trades'].sum()}")
    print(f"Total filtered entries: {results['filtered_entries'].sum()}")
    print(f"Total filtered exits: {results['filtered_exits'].sum()}")
    print(f"Average holding period: {results['avg_hold_bars'].mean():.1f} bars")
