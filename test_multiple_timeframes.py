"""
Test strategy across multiple timeframes to validate robustness.

Tests:
1. Weekly bars (180 days = ~26 weeks)
2. Monthly bars (180 days = ~6 months)
3. 1-hour bars (60 days)
4. 5-minute bars (30 days)

This validates that the strategy works across different time scales.
"""
import logging
import sys
import pandas as pd
from config import CONFIG
from src.data.universe import get_universe
from src.engine.backtest_engine_enhanced import run_backtest_enhanced
from src.engine.backtest_engine import run_backtest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("timeframe_tests")


def test_timeframe(name: str, interval: str, period: str, enhanced: bool = True):
    """Test strategy on given timeframe."""
    universe = get_universe()
    weights = CONFIG.weights.normalized()

    logger.info("=" * 80)
    logger.info(f"Testing: {name}")
    logger.info(f"Interval: {interval} | Period: {period}")
    logger.info("=" * 80)

    if enhanced:
        results = run_backtest_enhanced(
            universe,
            weights,
            period=period,
            interval=interval,
            capital_per_trade=5000.0,
            min_hold_bars=4,
            volume_filter=True,
            time_filter=True if interval.endswith('m') else False,  # Only for intraday
        )
    else:
        results = run_backtest(
            universe,
            weights,
            period=period,
            interval=interval,
            capital_per_trade=5000.0
        )

    # Calculate summary
    total_pnl = results["total_net_pnl_inr"].sum()
    total_trades = results["trades"].sum()
    avg_pnl = total_pnl / total_trades if total_trades > 0 else 0

    # Calculate win rate
    total_wins = 0
    total_count = 0
    for _, row in results.iterrows():
        if row["trades"] > 0 and not pd.isna(row["win_rate"]):
            total_wins += row["trades"] * row["win_rate"]
            total_count += row["trades"]

    win_rate = total_wins / total_count if total_count > 0 else 0

    print("\n" + "=" * 80)
    print(f"{name.upper()} - SUMMARY")
    print("=" * 80)
    print(f"Total Net P&L:     ₹{total_pnl:.2f}")
    print(f"Total Trades:      {total_trades}")
    print(f"Avg P&L per Trade: ₹{avg_pnl:.2f}")
    print(f"Win Rate:          {win_rate*100:.1f}%")

    if enhanced:
        filtered_entries = results["filtered_entries"].sum()
        filtered_exits = results["filtered_exits"].sum()
        avg_hold = results["avg_hold_bars"].mean()
        print(f"Filtered Entries:  {filtered_entries}")
        print(f"Filtered Exits:    {filtered_exits}")
        print(f"Avg Hold (bars):   {avg_hold:.1f}")

    print("\nTop 5 Winners:")
    top5 = results.nlargest(5, "total_net_pnl_inr")[["symbol", "trades", "win_rate", "total_net_pnl_inr"]]
    print(top5.to_string(index=False))

    print("\nBottom 5 Losers:")
    bottom5 = results.nsmallest(5, "total_net_pnl_inr")[["symbol", "trades", "win_rate", "total_net_pnl_inr"]]
    print(bottom5.to_string(index=False))
    print("=" * 80)

    return {
        "timeframe": name,
        "interval": interval,
        "period": period,
        "total_pnl": total_pnl,
        "total_trades": total_trades,
        "avg_pnl": avg_pnl,
        "win_rate": win_rate,
        "enhanced": enhanced
    }


if __name__ == "__main__":
    logger.info("\n" + "=" * 80)
    logger.info("MULTI-TIMEFRAME BACKTESTING")
    logger.info("=" * 80)
    logger.info("Testing enhanced strategy across 6 different timeframes")
    logger.info("This validates strategy robustness across time scales")
    logger.info("=" * 80 + "\n")

    results_summary = []

    # Test 1: 5-minute bars (30 days) - Very short-term
    try:
        logger.info("\n[1/6] Testing 5-minute bars...")
        result = test_timeframe(
            name="5-Minute Bars (30 days)",
            interval="5m",
            period="30d",
            enhanced=True
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"5-minute test failed: {e}")

    # Test 2: 15-minute bars (60 days) - Our standard
    try:
        logger.info("\n[2/6] Testing 15-minute bars...")
        result = test_timeframe(
            name="15-Minute Bars (60 days)",
            interval="15m",
            period="60d",
            enhanced=True
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"15-minute test failed: {e}")

    # Test 3: 1-hour bars (60 days) - Medium-term intraday
    try:
        logger.info("\n[3/6] Testing 1-hour bars...")
        result = test_timeframe(
            name="1-Hour Bars (60 days)",
            interval="1h",
            period="60d",
            enhanced=True
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"1-hour test failed: {e}")

    # Test 4: Daily bars (180 days) - Swing trading
    try:
        logger.info("\n[4/6] Testing daily bars...")
        result = test_timeframe(
            name="Daily Bars (180 days)",
            interval="1d",
            period="180d",
            enhanced=False  # Use basic backtest for daily
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"Daily test failed: {e}")

    # Test 5: Weekly bars (180 days = ~26 weeks)
    try:
        logger.info("\n[5/6] Testing weekly bars...")
        result = test_timeframe(
            name="Weekly Bars (180 days)",
            interval="1wk",
            period="180d",
            enhanced=False
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"Weekly test failed: {e}")

    # Test 6: Monthly bars (365 days = 12 months)
    try:
        logger.info("\n[6/6] Testing monthly bars...")
        result = test_timeframe(
            name="Monthly Bars (365 days)",
            interval="1mo",
            period="365d",
            enhanced=False
        )
        results_summary.append(result)
    except Exception as e:
        logger.error(f"Monthly test failed: {e}")

    # Print comprehensive summary
    print("\n\n" + "=" * 100)
    print(" " * 35 + "MULTI-TIMEFRAME SUMMARY")
    print("=" * 100)

    summary_df = pd.DataFrame(results_summary)
    if len(summary_df) > 0:
        print("\n" + summary_df.to_string(index=False))

        print("\n" + "=" * 100)
        print("KEY INSIGHTS")
        print("=" * 100)

        # Best timeframe
        best_tf = summary_df.loc[summary_df["total_pnl"].idxmax()]
        print(f"\n✅ BEST TIMEFRAME: {best_tf['timeframe']}")
        print(f"   P&L: ₹{best_tf['total_pnl']:.2f} | Trades: {best_tf['total_trades']} | "
              f"Win Rate: {best_tf['win_rate']*100:.1f}%")

        # Worst timeframe
        worst_tf = summary_df.loc[summary_df["total_pnl"].idxmin()]
        print(f"\n❌ WORST TIMEFRAME: {worst_tf['timeframe']}")
        print(f"   P&L: ₹{worst_tf['total_pnl']:.2f} | Trades: {worst_tf['total_trades']} | "
              f"Win Rate: {worst_tf['win_rate']*100:.1f}%")

        # Most consistent (highest win rate)
        best_wr = summary_df.loc[summary_df["win_rate"].idxmax()]
        print(f"\n🎯 MOST CONSISTENT: {best_wr['timeframe']}")
        print(f"   Win Rate: {best_wr['win_rate']*100:.1f}% | P&L: ₹{best_wr['total_pnl']:.2f}")

        # Overall statistics
        total_profit = summary_df["total_pnl"].sum()
        profitable_tfs = (summary_df["total_pnl"] > 0).sum()
        avg_win_rate = summary_df["win_rate"].mean()

        print(f"\n📊 OVERALL STATISTICS")
        print(f"   Profitable Timeframes: {profitable_tfs}/{len(summary_df)}")
        print(f"   Total P&L (all timeframes): ₹{total_profit:.2f}")
        print(f"   Average Win Rate: {avg_win_rate*100:.1f}%")

        print("\n" + "=" * 100)
        print("CONCLUSION")
        print("=" * 100)

        if profitable_tfs >= len(summary_df) * 0.67:
            print("✅ Strategy is ROBUST across timeframes (profitable in >67% of tests)")
        elif profitable_tfs >= len(summary_df) * 0.5:
            print("⚠️  Strategy is MODERATELY ROBUST (profitable in >50% of tests)")
        else:
            print("❌ Strategy is NOT ROBUST (profitable in <50% of tests)")
            print("   → Needs optimization for different timeframes")

        print("=" * 100)

    # Save results
    if len(results_summary) > 0:
        summary_df.to_csv("multi_timeframe_results.csv", index=False)
        logger.info("\nResults saved to: multi_timeframe_results.csv")
