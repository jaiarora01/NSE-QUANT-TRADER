"""
Launch automated paper trading engine.

Runs continuously during market hours, generating real-time signals,
applying filters, and executing paper trades.

Usage:
    python run_paper_trading.py
"""
import logging
import sys
from config import CONFIG
from src.engine.paper_trading_engine import PaperTradingEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("paper_trading.log")
    ],
)

if __name__ == "__main__":
    weights = CONFIG.weights.normalized()

    engine = PaperTradingEngine(
        config=CONFIG,
        weights=weights,
        poll_seconds=60,        # Poll every 60 seconds
        min_hold_bars=4,        # 1 hour minimum hold
        volume_filter=True,
        time_filter=True,
        log_dir="paper_trading_logs"
    )

    print("\n" + "=" * 80)
    print("PAPER TRADING ENGINE - READY TO START")
    print("=" * 80)
    print("\nThis will run continuously during market hours (9:15-15:30 IST)")
    print("Press Ctrl+C to stop gracefully")
    print("\nLogs will be saved to:")
    print(f"  - Trades: {engine.trade_log_path}")
    print(f"  - Signals: {engine.signal_log_path}")
    print(f"  - Summary: {engine.summary_log_path}")
    print("=" * 80)

    input("\nPress ENTER to start paper trading...")

    engine.run_forever()
