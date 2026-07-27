"""
Test stop-loss implementation on historical data.

Compares strategy performance WITH and WITHOUT stop-loss to measure impact.
"""
import pandas as pd
import logging
from config import CONFIG
from src.data.universe import get_universe
from src.engine.backtest_engine import run_backtest
from src.risk.stop_loss import StopLossManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("test_stop_loss")


def compare_with_without_stop_loss(period: str = "60d", interval: str = "15m"):
    """
    Run backtests with and without stop-loss for comparison.
    """
    weights = CONFIG.weights.normalized()
    universe = get_universe()[:10]  # Test on 10 stocks for speed

    print("\n" + "=" * 80)
    print("STOP-LOSS COMPARISON TEST")
    print("=" * 80)
    print(f"Period: {period} | Interval: {interval} | Universe: {len(universe)} stocks")
    print("=" * 80)

    # Test 1: WITHOUT stop-loss
    print("\n🔴 TEST 1: WITHOUT STOP-LOSS")
    print("-" * 80)

    # Temporarily disable stop-loss
    original_use_stop = CONFIG.risk.use_stop_loss
    CONFIG.risk.use_stop_loss = False
    stop_manager_disabled = StopLossManager(CONFIG.risk)

    results_no_stop = run_backtest(
        universe, weights, period, interval,
        stop_loss_manager=stop_manager_disabled
    )

    total_no_stop = results_no_stop["total_net_pnl_inr"].sum()
    trades_no_stop = results_no_stop["trades"].sum()
    avg_no_stop = total_no_stop / trades_no_stop if trades_no_stop > 0 else 0

    print(f"Total P&L: ₹{total_no_stop:.2f}")
    print(f"Total Trades: {trades_no_stop}")
    print(f"Avg per Trade: ₹{avg_no_stop:.2f}")

    # Test 2: WITH 2% fixed stop-loss
    print("\n🟢 TEST 2: WITH 2% FIXED STOP-LOSS")
    print("-" * 80)

    CONFIG.risk.use_stop_loss = True
    CONFIG.risk.stop_loss_type = "fixed"
    CONFIG.risk.stop_loss_pct = 2.0
    stop_manager_fixed = StopLossManager(CONFIG.risk)

    results_fixed_stop = run_backtest(
        universe, weights, period, interval,
        stop_loss_manager=stop_manager_fixed
    )

    total_fixed = results_fixed_stop["total_net_pnl_inr"].sum()
    trades_fixed = results_fixed_stop["trades"].sum()
    stops_fixed = results_fixed_stop["stops_hit"].sum()
    avg_fixed = total_fixed / trades_fixed if trades_fixed > 0 else 0

    print(f"Total P&L: ₹{total_fixed:.2f}")
    print(f"Total Trades: {trades_fixed}")
    print(f"Stops Hit: {stops_fixed} ({stops_fixed/trades_fixed*100:.1f}%)")
    print(f"Avg per Trade: ₹{avg_fixed:.2f}")

    # Test 3: WITH 2x ATR stop-loss
    print("\n🟡 TEST 3: WITH 2x ATR STOP-LOSS")
    print("-" * 80)

    CONFIG.risk.stop_loss_type = "atr"
    CONFIG.risk.stop_loss_atr_multiplier = 2.0
    stop_manager_atr = StopLossManager(CONFIG.risk)

    results_atr_stop = run_backtest(
        universe, weights, period, interval,
        stop_loss_manager=stop_manager_atr
    )

    total_atr = results_atr_stop["total_net_pnl_inr"].sum()
    trades_atr = results_atr_stop["trades"].sum()
    stops_atr = results_atr_stop["stops_hit"].sum()
    avg_atr = total_atr / trades_atr if trades_atr > 0 else 0

    print(f"Total P&L: ₹{total_atr:.2f}")
    print(f"Total Trades: {trades_atr}")
    print(f"Stops Hit: {stops_atr} ({stops_atr/trades_atr*100:.1f}%)")
    print(f"Avg per Trade: ₹{avg_atr:.2f}")

    # Comparison Summary
    print("\n" + "=" * 80)
    print("COMPARISON SUMMARY")
    print("=" * 80)

    improvement_fixed = ((total_fixed - total_no_stop) / abs(total_no_stop) * 100) if total_no_stop != 0 else 0
    improvement_atr = ((total_atr - total_no_stop) / abs(total_no_stop) * 100) if total_no_stop != 0 else 0

    comparison = pd.DataFrame({
        "Method": ["No Stop-Loss", "2% Fixed Stop", "2x ATR Stop"],
        "Total P&L (₹)": [total_no_stop, total_fixed, total_atr],
        "Trades": [trades_no_stop, trades_fixed, trades_atr],
        "Stops Hit": [0, stops_fixed, stops_atr],
        "Avg per Trade (₹)": [avg_no_stop, avg_fixed, avg_atr],
        "vs No Stop (%)": [0, improvement_fixed, improvement_atr]
    })

    print(comparison.to_string(index=False))

    print("\n" + "=" * 80)
    print("DETAILED RESULTS BY STOCK")
    print("=" * 80)

    # Merge results for side-by-side comparison
    detailed = pd.DataFrame({
        "Symbol": results_no_stop["symbol"],
        "No Stop P&L": results_no_stop["total_net_pnl_inr"],
        "Fixed Stop P&L": results_fixed_stop["total_net_pnl_inr"],
        "ATR Stop P&L": results_atr_stop["total_net_pnl_inr"],
        "Fixed Stops Hit": results_fixed_stop["stops_hit"],
        "ATR Stops Hit": results_atr_stop["stops_hit"]
    })

    print(detailed.to_string(index=False))

    # Save results
    comparison.to_csv("stop_loss_comparison.csv", index=False)
    detailed.to_csv("stop_loss_detailed.csv", index=False)

    print("\n✅ Results saved to:")
    print("   - stop_loss_comparison.csv")
    print("   - stop_loss_detailed.csv")

    # Restore original setting
    CONFIG.risk.use_stop_loss = original_use_stop

    # Recommendation
    print("\n" + "=" * 80)
    print("RECOMMENDATION")
    print("=" * 80)

    if total_fixed > total_no_stop and total_atr > total_no_stop:
        if total_atr > total_fixed:
            print("✅ RECOMMENDED: Use 2x ATR stop-loss")
            print(f"   Improves profit by ₹{total_atr - total_no_stop:.2f} ({improvement_atr:+.1f}%)")
        else:
            print("✅ RECOMMENDED: Use 2% fixed stop-loss")
            print(f"   Improves profit by ₹{total_fixed - total_no_stop:.2f} ({improvement_fixed:+.1f}%)")
    elif total_fixed > total_no_stop:
        print("✅ RECOMMENDED: Use 2% fixed stop-loss")
        print(f"   Improves profit by ₹{total_fixed - total_no_stop:.2f} ({improvement_fixed:+.1f}%)")
    elif total_atr > total_no_stop:
        print("✅ RECOMMENDED: Use 2x ATR stop-loss")
        print(f"   Improves profit by ₹{total_atr - total_no_stop:.2f} ({improvement_atr:+.1f}%)")
    else:
        print("⚠️ WARNING: Stop-loss did not improve results on this sample")
        print("   Try adjusting parameters or testing on larger sample")

    print("=" * 80)


if __name__ == "__main__":
    # Run comparison test
    compare_with_without_stop_loss(period="60d", interval="15m")

    print("\n💡 Next steps:")
    print("   1. Review results above")
    print("   2. If stop-loss improves profit, enable in .env:")
    print("      USE_STOP_LOSS=YES")
    print("      STOP_LOSS_TYPE=atr (or 'fixed')")
    print("      STOP_LOSS_PCT=2.0")
    print("      STOP_LOSS_ATR_MULTIPLIER=2.0")
    print("   3. Run full 30-day backtest to confirm")
    print("   4. Start paper trading with stop-loss enabled")
