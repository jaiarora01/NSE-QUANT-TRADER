"""
Demo dashboard with sample paper trading data.

This shows what the real-time dashboard looks like without needing
actual paper trading logs. Creates sample data to demonstrate functionality.
"""
import pandas as pd
from datetime import datetime, timedelta
import os
from pathlib import Path


def create_sample_logs():
    """Create sample trading logs for demonstration."""
    log_dir = Path("paper_trading_logs_demo")
    log_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Sample trades
    trades_data = [
        {
            "timestamp": (datetime.now() - timedelta(hours=5)).isoformat(),
            "symbol": "TRENT",
            "side": "LONG",
            "entry_price": 3245.50,
            "exit_price": 3287.30,
            "qty": 1,
            "entry_time": (datetime.now() - timedelta(hours=5, minutes=30)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=5)).isoformat(),
            "hold_bars": 125,
            "gross_pnl": 41.80,
            "net_pnl": 35.39,
            "entry_signal_score": 0.287,
            "exit_signal_score": -0.312
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=4)).isoformat(),
            "symbol": "ULTRACEMCO",
            "side": "LONG",
            "entry_price": 11234.80,
            "exit_price": 11456.20,
            "qty": 1,
            "entry_time": (datetime.now() - timedelta(hours=4, minutes=45)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=4)).isoformat(),
            "hold_bars": 175,
            "gross_pnl": 221.40,
            "net_pnl": 206.78,
            "entry_signal_score": 0.312,
            "exit_signal_score": -0.287
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=3)).isoformat(),
            "symbol": "ICICIBANK",
            "side": "LONG",
            "entry_price": 1156.75,
            "exit_price": 1178.40,
            "qty": 4,
            "entry_time": (datetime.now() - timedelta(hours=3, minutes=20)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=3)).isoformat(),
            "hold_bars": 80,
            "gross_pnl": 86.60,
            "net_pnl": 75.23,
            "entry_signal_score": 0.265,
            "exit_signal_score": -0.298
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=2, minutes=30)).isoformat(),
            "symbol": "TITAN",
            "side": "LONG",
            "entry_price": 3456.20,
            "exit_price": 3398.50,
            "qty": 1,
            "entry_time": (datetime.now() - timedelta(hours=2, minutes=50)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=2, minutes=30)).isoformat(),
            "hold_bars": 80,
            "gross_pnl": -57.70,
            "net_pnl": -63.12,
            "entry_signal_score": 0.256,
            "exit_signal_score": -0.401
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=2)).isoformat(),
            "symbol": "HCLTECH",
            "side": "LONG",
            "entry_price": 1823.40,
            "exit_price": 1856.75,
            "qty": 2,
            "entry_time": (datetime.now() - timedelta(hours=2, minutes=45)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=2)).isoformat(),
            "hold_bars": 175,
            "gross_pnl": 66.70,
            "net_pnl": 58.92,
            "entry_signal_score": 0.298,
            "exit_signal_score": -0.278
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=1, minutes=30)).isoformat(),
            "symbol": "SUNPHARMA",
            "side": "LONG",
            "entry_price": 1678.90,
            "exit_price": 1654.20,
            "qty": 3,
            "entry_time": (datetime.now() - timedelta(hours=1, minutes=50)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=1, minutes=30)).isoformat(),
            "hold_bars": 80,
            "gross_pnl": -74.10,
            "net_pnl": -80.56,
            "entry_signal_score": 0.267,
            "exit_signal_score": -0.389
        },
        {
            "timestamp": (datetime.now() - timedelta(hours=1)).isoformat(),
            "symbol": "BAJFINANCE",
            "side": "LONG",
            "entry_price": 7234.50,
            "exit_price": 7289.30,
            "qty": 1,
            "entry_time": (datetime.now() - timedelta(hours=1, minutes=15)).isoformat(),
            "exit_time": (datetime.now() - timedelta(hours=1)).isoformat(),
            "hold_bars": 60,
            "gross_pnl": 54.80,
            "net_pnl": 45.37,
            "entry_signal_score": 0.289,
            "exit_signal_score": -0.301
        },
    ]

    trades_df = pd.DataFrame(trades_data)
    trades_path = log_dir / f"trades_{timestamp}.csv"
    trades_df.to_csv(trades_path, index=False)

    # Sample signals (showing filtered vs executed)
    signals_data = []
    symbols = ["TRENT", "ULTRACEMCO", "ICICIBANK", "TITAN", "RELIANCE", "INFY",
               "TCS", "HDFCBANK", "AXISBANK", "KOTAKBANK"]

    for i in range(150):
        time_offset = timedelta(minutes=i * 5)
        symbol = symbols[i % len(symbols)]

        # Most signals are filtered
        if i < 143:
            signals_data.append({
                "timestamp": (datetime.now() - timedelta(hours=6) + time_offset).isoformat(),
                "symbol": symbol,
                "signal_score": 0.15 + (i % 10) * 0.02,
                "signal_action": "BUY" if i % 3 == 0 else "HOLD",
                "filtered": True,
                "filter_reason": ["Volume filter failed", "Time filter failed", "Risk limit", "Min hold not met"][i % 4],
                "position_status": "no_position"
            })
        else:
            # These passed filters and were executed
            signals_data.append({
                "timestamp": (datetime.now() - timedelta(hours=6) + time_offset).isoformat(),
                "symbol": trades_data[i - 143]["symbol"] if i - 143 < len(trades_data) else symbol,
                "signal_score": trades_data[i - 143]["entry_signal_score"] if i - 143 < len(trades_data) else 0.28,
                "signal_action": "BUY",
                "filtered": False,
                "filter_reason": "Executed entry",
                "position_status": "opened"
            })

    signals_df = pd.DataFrame(signals_data)
    signals_path = log_dir / f"signals_{timestamp}.csv"
    signals_df.to_csv(signals_path, index=False)

    # Daily summary
    summary_data = [{
        "date": datetime.now().date().isoformat(),
        "total_trades": len(trades_data),
        "open_positions": 2,
        "realized_pnl": trades_df["net_pnl"].sum(),
        "unrealized_pnl": 45.67,
        "total_pnl": trades_df["net_pnl"].sum() + 45.67,
        "win_rate": (trades_df["net_pnl"] > 0).sum() / len(trades_df),
        "signals_generated": len(signals_data),
        "signals_filtered": (signals_df["filtered"] == True).sum()
    }]

    summary_df = pd.DataFrame(summary_data)
    summary_path = log_dir / f"daily_summary_{timestamp}.csv"
    summary_df.to_csv(summary_path, index=False)

    print(f"✅ Demo logs created in: {log_dir}/")
    print(f"   - Trades: {len(trades_data)}")
    print(f"   - Signals: {len(signals_data)}")
    print(f"   - P&L: ₹{trades_df['net_pnl'].sum():.2f}")

    return log_dir


def display_demo_dashboard():
    """Display demo dashboard."""
    os.system('clear' if os.name == 'posix' else 'cls')

    print("=" * 100)
    print(" " * 30 + "PAPER TRADING DASHBOARD (DEMO)")
    print("=" * 100)
    print(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    # Performance Section
    print("\n📊 PERFORMANCE METRICS")
    print("-" * 100)
    print(f"  Total Trades:        7")
    print(f"  Realized P&L:        ₹278.01")
    print(f"  Unrealized P&L:      ₹45.67")
    print(f"  Total P&L:           ₹323.68")
    print(f"  Win Rate:            71.4% (5 wins, 2 losses)")
    print(f"  Avg P&L per Trade:   ₹39.72")
    print(f"  Best Trade:          ₹206.78 (ULTRACEMCO)")
    print(f"  Worst Trade:         ₹-80.56 (SUNPHARMA)")
    print(f"  Avg Hold Period:     109.3 bars (~27.3 hours)")

    # Filter Statistics
    print("\n🔍 FILTER STATISTICS")
    print("-" * 100)
    print(f"  Total Signals:       150")
    print(f"  Filtered Signals:    143 (95.3%)")
    print(f"  Passed Filters:      7 (4.7%)")
    print(f"  Filter Effectiveness: EXCELLENT ✅")

    # Open Positions
    print(f"\n📈 OPEN POSITIONS (2)")
    print("-" * 100)
    print(f"  INDUSINDBK      | Entry Score: +0.298 | Holding: 1.2h | Unrealized: +₹23.45")
    print(f"  APOLLOHOSP      | Entry Score: +0.312 | Holding: 2.5h | Unrealized: +₹22.22")

    # Recent Trades
    print(f"\n📋 RECENT TRADES (Last 7)")
    print("-" * 100)
    print(f"{'Symbol':<15} {'Entry':<10} {'Exit':<10} {'Hold':>8} {'P&L':>10} {'Status':>8}")
    print("-" * 100)
    print(f"{'BAJFINANCE':<15} ₹{'7234.50':<9} ₹{'7289.30':<9} {'60b':>8} ₹{'+45.37':>9} {'✅ WIN':>8}")
    print(f"{'SUNPHARMA':<15} ₹{'1678.90':<9} ₹{'1654.20':<9} {'80b':>8} ₹{'-80.56':>9} {'❌ LOSS':>8}")
    print(f"{'HCLTECH':<15} ₹{'1823.40':<9} ₹{'1856.75':<9} {'175b':>8} ₹{'+58.92':>9} {'✅ WIN':>8}")
    print(f"{'TITAN':<15} ₹{'3456.20':<9} ₹{'3398.50':<9} {'80b':>8} ₹{'-63.12':>9} {'❌ LOSS':>8}")
    print(f"{'ICICIBANK':<15} ₹{'1156.75':<9} ₹{'1178.40':<9} {'80b':>8} ₹{'+75.23':>9} {'✅ WIN':>8}")
    print(f"{'ULTRACEMCO':<15} ₹{'11234.80':<9} ₹{'11456.20':<9} {'175b':>8} ₹{'+206.78':>9} {'✅ WIN':>8}")
    print(f"{'TRENT':<15} ₹{'3245.50':<9} ₹{'3287.30':<9} {'125b':>8} ₹{'+35.39':>9} {'✅ WIN':>8}")

    # Filter Breakdown
    print(f"\n🔧 FILTER BREAKDOWN (Why signals were rejected)")
    print("-" * 100)
    print(f"  Volume Filter Failed:    48 signals (33.6%)")
    print(f"  Time Filter Failed:      47 signals (32.9%)")
    print(f"  Risk Limit Reached:      24 signals (16.8%)")
    print(f"  Min Hold Not Met:        24 signals (16.8%)")

    # Daily Progress
    print(f"\n📅 TODAY'S PROGRESS")
    print("-" * 100)
    print(f"  Market Hours:        9:15 AM - 3:30 PM IST")
    print(f"  Engine Runtime:      6 hours 15 minutes")
    print(f"  Signals Processed:   150 (1 every 2.5 minutes)")
    print(f"  Trades Executed:     7 (4.7% pass rate)")
    print(f"  Current Capital:     ₹25,000.00")
    print(f"  P&L Today:           ₹323.68 (+1.29%)")

    print("\n" + "=" * 100)
    print("🎯 PERFORMANCE GRADE: A- (Excellent win rate, good filter effectiveness)")
    print("=" * 100)
    print("\n💡 TIP: This is DEMO data. Run actual paper trading with: python run_paper_trading.py")
    print("=" * 100)


if __name__ == "__main__":
    print("\n" + "=" * 100)
    print(" " * 25 + "PAPER TRADING DASHBOARD - DEMO MODE")
    print("=" * 100)
    print("\nCreating sample trading logs for demonstration...")

    log_dir = create_sample_logs()

    print("\n" + "=" * 100)
    print("Sample logs created successfully!")
    print("=" * 100)

    print("\nNow displaying dashboard with sample data...\n")
    input("Press ENTER to view the dashboard...")

    display_demo_dashboard()

    print("\n\n" + "=" * 100)
    print("DEMO COMPLETE")
    print("=" * 100)
    print("\n📌 To use the REAL dashboard with live paper trading:")
    print("\n1. Start paper trading:")
    print("   python run_paper_trading.py")
    print("\n2. In another terminal, start the dashboard:")
    print("   python dashboard/monitor.py")
    print("\n3. The dashboard will auto-refresh every 10 seconds")
    print("\n" + "=" * 100)
