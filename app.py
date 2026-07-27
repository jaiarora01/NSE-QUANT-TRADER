"""
CLI entrypoint.

    python app.py --mode backtest --days 180
    python app.py --mode live                       # paper trading (default, safe)
    python app.py --mode live --trading live         # REAL ORDERS (needs CONFIRM_LIVE=YES)

Every run logs to stdout AND trading.log so a crashed live session leaves a trail.
"""
import argparse
import logging
import sys

from config import CONFIG
from src.data.universe import get_universe
from src.engine.backtest_engine import run_backtest
from src.engine.live_engine import LiveEngine
from src.execution.order_manager import OrderManager
from src.risk.risk_manager import RiskManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("trading.log")],
)
logger = logging.getLogger("app")


def run_backtest_mode(days: int):
    universe = get_universe()
    weights = CONFIG.weights.normalized()
    logger.info("Running backtest over %d symbols, %d-day lookback, weights=%s",
                len(universe), days, weights)
    results = run_backtest(universe, weights, period=f"{days}d")
    print("\n=== Backtest summary ===")
    print(results.sort_values("total_net_pnl_inr", ascending=False).to_string(index=False))
    print(f"\nAggregate net P&L across universe: {results['total_net_pnl_inr'].sum():.2f} INR")
    print(
        "\nReminder: this is a historical simulation with modeled costs, not a live-market "
        "guarantee. Slippage, partial fills, and liquidity constraints are approximated, "
        "not measured. Treat this as a filter for bad ideas, not proof of a good one."
    )


def run_live_mode(trading_mode: str):
    risk_manager = RiskManager(CONFIG.risk, kill_switch_path=CONFIG.kill_switch_path)

    live_client = None
    if trading_mode == "live":
        from src.broker.shoonya_client import ShoonyaClient
        live_client = ShoonyaClient(CONFIG.credentials)
        live_client.login()

    order_manager = OrderManager(
        risk_manager=risk_manager,
        live_client=live_client,
        trading_mode=trading_mode,
        confirm_live=CONFIG.confirm_live,
    )

    engine = LiveEngine(CONFIG, order_manager)
    engine.run_forever()


def main():
    parser = argparse.ArgumentParser(description="NSE Quant Trader")
    parser.add_argument("--mode", choices=["backtest", "live"], required=True)
    parser.add_argument("--trading", choices=["paper", "live"], default="paper",
                         help="Only relevant for --mode live. Defaults to paper (safe).")
    parser.add_argument("--days", type=int, default=180, help="Backtest lookback in days")
    args = parser.parse_args()

    if args.mode == "backtest":
        run_backtest_mode(args.days)
    else:
        if args.trading == "live" and not CONFIG.confirm_live:
            print(
                "\nRefusing to start live trading: CONFIRM_LIVE is not set to YES in your .env.\n"
                "Run with --trading paper first, review results, then set CONFIRM_LIVE=YES "
                "deliberately when you're ready.\n"
            )
            sys.exit(1)
        run_live_mode(args.trading)


if __name__ == "__main__":
    main()
