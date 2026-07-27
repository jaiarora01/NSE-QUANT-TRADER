"""
Real-time monitoring dashboard for paper trading performance.

Displays:
- Current P&L (realized + unrealized)
- Open positions
- Recent trades
- Win rate and statistics
- Filter effectiveness
- Performance charts

Run with: python dashboard/monitor.py
"""
import pandas as pd
import time
from pathlib import Path
from datetime import datetime, timedelta
import os


class PaperTradingMonitor:
    """Monitor paper trading performance from CSV logs."""

    def __init__(self, log_dir: str = "paper_trading_logs"):
        self.log_dir = Path(log_dir)
        self.find_latest_logs()

    def find_latest_logs(self):
        """Find the most recent log files."""
        if not self.log_dir.exists():
            print(f"Log directory {self.log_dir} does not exist!")
            return

        trade_files = list(self.log_dir.glob("trades_*.csv"))
        signal_files = list(self.log_dir.glob("signals_*.csv"))
        summary_files = list(self.log_dir.glob("daily_summary_*.csv"))

        if not trade_files:
            print("No trade log files found!")
            self.trade_log_path = None
        else:
            self.trade_log_path = max(trade_files, key=lambda p: p.stat().st_mtime)

        if not signal_files:
            print("No signal log files found!")
            self.signal_log_path = None
        else:
            self.signal_log_path = max(signal_files, key=lambda p: p.stat().st_mtime)

        if not summary_files:
            self.summary_log_path = None
        else:
            self.summary_log_path = max(summary_files, key=lambda p: p.stat().st_mtime)

        print(f"Monitoring logs from: {self.trade_log_path.parent}")

    def load_trades(self) -> pd.DataFrame:
        """Load trade log."""
        if self.trade_log_path and self.trade_log_path.exists():
            df = pd.read_csv(self.trade_log_path)
            if len(df) > 0:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
                df["entry_time"] = pd.to_datetime(df["entry_time"])
                df["exit_time"] = pd.to_datetime(df["exit_time"])
            return df
        return pd.DataFrame()

    def load_signals(self) -> pd.DataFrame:
        """Load signal log."""
        if self.signal_log_path and self.signal_log_path.exists():
            df = pd.read_csv(self.signal_log_path)
            if len(df) > 0:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df
        return pd.DataFrame()

    def load_summary(self) -> pd.DataFrame:
        """Load daily summary."""
        if self.summary_log_path and self.summary_log_path.exists():
            df = pd.read_csv(self.summary_log_path)
            if len(df) > 0:
                df["date"] = pd.to_datetime(df["date"])
            return df
        return pd.DataFrame()

    def get_current_stats(self):
        """Calculate current performance statistics."""
        trades_df = self.load_trades()
        signals_df = self.load_signals()

        if len(trades_df) == 0:
            return {
                "total_trades": 0,
                "realized_pnl": 0.0,
                "win_rate": 0.0,
                "avg_pnl_per_trade": 0.0,
                "total_signals": len(signals_df),
                "filtered_signals": 0,
                "filter_rate": 0.0
            }

        stats = {
            "total_trades": len(trades_df),
            "realized_pnl": trades_df["net_pnl"].sum(),
            "win_rate": (trades_df["net_pnl"] > 0).sum() / len(trades_df),
            "avg_pnl_per_trade": trades_df["net_pnl"].mean(),
            "best_trade": trades_df["net_pnl"].max(),
            "worst_trade": trades_df["net_pnl"].min(),
            "avg_hold_bars": trades_df["hold_bars"].mean(),
            "total_signals": len(signals_df),
            "filtered_signals": (signals_df["filtered"] == True).sum() if len(signals_df) > 0 else 0,
        }

        if stats["total_signals"] > 0:
            stats["filter_rate"] = stats["filtered_signals"] / stats["total_signals"]
        else:
            stats["filter_rate"] = 0.0

        return stats

    def get_open_positions(self):
        """Get currently open positions from signal log."""
        signals_df = self.load_signals()
        if len(signals_df) == 0:
            return []

        # Find symbols with "opened" status that haven't been closed
        opened = signals_df[signals_df["position_status"] == "opened"]
        closed = signals_df[signals_df["position_status"] == "closed"]["symbol"].unique()

        open_positions = []
        for symbol in opened["symbol"].unique():
            if symbol not in closed:
                last_signal = opened[opened["symbol"] == symbol].iloc[-1]
                open_positions.append({
                    "symbol": symbol,
                    "entry_time": last_signal["timestamp"],
                    "entry_signal_score": last_signal["signal_score"]
                })

        return open_positions

    def print_dashboard(self):
        """Print dashboard to console."""
        os.system('clear' if os.name == 'posix' else 'cls')

        print("=" * 100)
        print(" " * 30 + "PAPER TRADING DASHBOARD")
        print("=" * 100)
        print(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 100)

        # Get stats
        stats = self.get_current_stats()

        # Performance Section
        print("\n📊 PERFORMANCE METRICS")
        print("-" * 100)
        print(f"  Total Trades:        {stats['total_trades']}")
        print(f"  Realized P&L:        ₹{stats['realized_pnl']:.2f}")
        print(f"  Win Rate:            {stats['win_rate']*100:.1f}%")
        print(f"  Avg P&L per Trade:   ₹{stats['avg_pnl_per_trade']:.2f}")

        if stats['total_trades'] > 0:
            print(f"  Best Trade:          ₹{stats['best_trade']:.2f}")
            print(f"  Worst Trade:         ₹{stats['worst_trade']:.2f}")
            print(f"  Avg Hold Period:     {stats['avg_hold_bars']:.1f} bars (~{stats['avg_hold_bars']*15/60:.1f} hours)")

        # Filter Statistics
        print("\n🔍 FILTER STATISTICS")
        print("-" * 100)
        print(f"  Total Signals:       {stats['total_signals']}")
        print(f"  Filtered Signals:    {stats['filtered_signals']} ({stats['filter_rate']*100:.1f}%)")
        print(f"  Passed Filters:      {stats['total_signals'] - stats['filtered_signals']} "
              f"({(1-stats['filter_rate'])*100:.1f}%)")

        # Open Positions
        open_positions = self.get_open_positions()
        print(f"\n📈 OPEN POSITIONS ({len(open_positions)})")
        print("-" * 100)
        if len(open_positions) > 0:
            for pos in open_positions:
                hold_time = datetime.now() - pd.to_datetime(pos["entry_time"])
                hours = hold_time.total_seconds() / 3600
                print(f"  {pos['symbol']:15s} | Entry Score: {pos['entry_signal_score']:+.3f} | "
                      f"Holding: {hours:.1f}h")
        else:
            print("  No open positions")

        # Recent Trades
        trades_df = self.load_trades()
        if len(trades_df) > 0:
            recent = trades_df.tail(10)
            print(f"\n📋 RECENT TRADES (Last 10)")
            print("-" * 100)
            print(f"{'Symbol':<12} {'Entry':<10} {'Exit':<10} {'Hold':>8} {'P&L':>10} {'Status':>8}")
            print("-" * 100)
            for _, trade in recent.iterrows():
                status = "✅ WIN" if trade["net_pnl"] > 0 else "❌ LOSS"
                print(f"{trade['symbol']:<12} "
                      f"₹{trade['entry_price']:<9.2f} "
                      f"₹{trade['exit_price']:<9.2f} "
                      f"{trade['hold_bars']:>6}b "
                      f"₹{trade['net_pnl']:>9.2f} "
                      f"{status:>8}")

        # Daily Progress (if available)
        summary_df = self.load_summary()
        if len(summary_df) > 0:
            print(f"\n📅 DAILY PROGRESS")
            print("-" * 100)
            print(f"{'Date':<12} {'Trades':>8} {'Win Rate':>10} {'Realized P&L':>15} {'Total P&L':>15}")
            print("-" * 100)
            for _, day in summary_df.tail(7).iterrows():
                print(f"{day['date']:<12} "
                      f"{day['total_trades']:>8} "
                      f"{day['win_rate']*100:>9.1f}% "
                      f"₹{day['realized_pnl']:>14.2f} "
                      f"₹{day['total_pnl']:>14.2f}")

        print("\n" + "=" * 100)
        print("Press Ctrl+C to exit monitoring")
        print("=" * 100)

    def monitor_loop(self, refresh_seconds: int = 10):
        """Continuously monitor and update dashboard."""
        print("Starting dashboard monitor...")
        print(f"Refreshing every {refresh_seconds} seconds")
        print("\nPress Ctrl+C to stop\n")

        try:
            while True:
                self.print_dashboard()
                time.sleep(refresh_seconds)
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped.")


if __name__ == "__main__":
    import sys

    refresh_interval = 10
    if len(sys.argv) > 1:
        try:
            refresh_interval = int(sys.argv[1])
        except ValueError:
            print(f"Invalid refresh interval: {sys.argv[1]}. Using default: 10s")

    monitor = PaperTradingMonitor()
    monitor.monitor_loop(refresh_seconds=refresh_interval)
