"""
Test on 180 days of DAILY bars with original conservative parameters.

This tests whether the original strategy parameters (designed for daily charts)
work better on daily interval vs 15-minute intraday bars.
"""
import logging
import sys
from config import CONFIG
from src.data.universe import get_universe
from src.engine.backtest_engine import run_backtest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("test_daily")

if __name__ == "__main__":
    # Temporarily override indicator periods to original (daily-chart parameters)
    import src.strategy.indicators as ind_module

    # Store current values
    current_compute_all = ind_module.compute_all

    # Create wrapped version with original parameters
    def compute_all_original(df, **kwargs):
        return current_compute_all(
            df,
            ma_fast=9,      # original
            ma_slow=21,     # original
            rsi_period=14,  # original
            macd_fast=12,   # original
            macd_slow=26,   # original
            macd_signal=9,  # original
            bb_window=20,   # original
            bb_std=2.0
        )

    # Monkey patch
    ind_module.compute_all = compute_all_original

    try:
        universe = get_universe()
        weights = {
            "ma_crossover": 0.25,
            "rsi": 0.25,
            "macd": 0.25,
            "bollinger": 0.25,
        }

        logger.info("=" * 80)
        logger.info("DAILY BARS BACKTEST (180 days)")
        logger.info("=" * 80)
        logger.info("Parameters:")
        logger.info("  - Interval: 1d (daily)")
        logger.info("  - Period: 180 days")
        logger.info("  - Threshold: ±0.35 (original conservative)")
        logger.info("  - Indicator periods: 9/21 MA, 14 RSI, 12/26/9 MACD, 20 BB")
        logger.info("  - Weights: Equal (25% each)")
        logger.info("=" * 80)

        # Override signal_engine threshold temporarily
        import src.strategy.signal_engine as sig_module
        from src.strategy.signal_engine import generate_signals as original_gen

        def generate_signals_035(df, symbol, weights, **kwargs):
            return original_gen(df, symbol, weights,
                                 buy_threshold=0.35, sell_threshold=-0.35)

        sig_module.generate_signals = generate_signals_035

        results = run_backtest(
            universe,
            weights,
            period="180d",
            interval="1d",  # DAILY BARS
            capital_per_trade=5000.0
        )

        print("\n" + "=" * 80)
        print("DAILY BARS BACKTEST SUMMARY")
        print("=" * 80)
        print(results.sort_values("total_net_pnl_inr", ascending=False).to_string(index=False))

        print(f"\nAggregate net P&L: {results['total_net_pnl_inr'].sum():.2f} INR")
        print(f"Total trades: {results['trades'].sum()}")
        print(f"Average trades per symbol: {results['trades'].mean():.1f}")

        # Restore original
        sig_module.generate_signals = original_gen

    finally:
        # Restore original compute_all
        ind_module.compute_all = current_compute_all
