# Complete Setup Guide - All 3 Features

> **⚠️ Backtest simulation — not realized returns.** Every ₹ figure below comes from a
> historical simulation with modeled costs, not from money actually made or lost. Slippage,
> partial fills, and liquidity constraints are approximated, not measured. Simulated past
> performance does not predict future results. See [README.md](README.md) for full disclaimers.

This guide covers setup and usage of all three new features:
1. ✅ Automated Paper Trading
2. ✅ Real-Time Monitoring Dashboard
3. ✅ Multi-Timeframe Testing

---

## Feature 1: Automated Paper Trading 📊

### What It Does
- Runs continuously during market hours (9:15-15:30 IST)
- Generates real-time signals every 60 seconds
- Applies all 3 filters (volume, time-of-day, min hold)
- Simulates order execution (no real money)
- Logs all trades, signals, and daily summaries to CSV

### How to Run

```bash
# Start paper trading engine
python run_paper_trading.py
```

**What happens:**
1. Engine polls all Nifty 50 stocks every 60 seconds
2. Generates signals using enhanced strategy
3. Applies filters (96%+ rejection rate)
4. Executes paper trades when signals pass
5. Tracks open positions and P&L
6. Auto-closes positions at 15:15 IST
7. Logs everything to CSV files

### Output Files

All logs saved to `paper_trading_logs/` directory:

**trades_YYYYMMDD_HHMMSS.csv**
- Entry/exit prices, timestamps
- Quantity, P&L (gross and net)
- Holding period in bars
- Entry/exit signal scores

**signals_YYYYMMDD_HHMMSS.csv**
- All signals generated
- Whether filtered or executed
- Filter failure reasons
- Position status

**daily_summary_YYYYMMDD_HHMMSS.csv**
- Daily P&L (realized + unrealized)
- Win rate
- Open positions count
- Filter effectiveness

### Stopping Paper Trading

Press `Ctrl+C` to stop gracefully. The engine will:
1. Close all open positions
2. Log final daily summary
3. Save all data to CSV

---

## Feature 2: Real-Time Monitoring Dashboard 📈

### What It Does
- Reads paper trading logs in real-time
- Displays current P&L, open positions, recent trades
- Shows filter effectiveness
- Updates every 10 seconds (configurable)
- Terminal-based (no browser needed)

### How to Run

**Option 1: Default (10 second refresh)**
```bash
python dashboard/monitor.py
```

**Option 2: Custom refresh interval**
```bash
python dashboard/monitor.py 5    # Refresh every 5 seconds
python dashboard/monitor.py 30   # Refresh every 30 seconds
```

### What You'll See

```
================================================================================
                        PAPER TRADING DASHBOARD
================================================================================
Last updated: 2026-07-24 15:30:45
================================================================================

📊 PERFORMANCE METRICS
--------------------------------------------------------------------------------
  Total Trades:        15
  Realized P&L:        ₹1,234.56
  Win Rate:            66.7%
  Avg P&L per Trade:   ₹82.30
  Best Trade:          ₹456.78
  Worst Trade:         ₹-123.45
  Avg Hold Period:     150.5 bars (~37.6 hours)

🔍 FILTER STATISTICS
--------------------------------------------------------------------------------
  Total Signals:       523
  Filtered Signals:    508 (97.1%)
  Passed Filters:      15 (2.9%)

📈 OPEN POSITIONS (3)
--------------------------------------------------------------------------------
  TRENT            | Entry Score: +0.287 | Holding: 2.5h
  ULTRACEMCO       | Entry Score: +0.312 | Holding: 4.2h
  ICICIBANK        | Entry Score: +0.265 | Holding: 1.8h

📋 RECENT TRADES (Last 10)
--------------------------------------------------------------------------------
Symbol       Entry      Exit       Hold      P&L    Status
--------------------------------------------------------------------------------
TITAN        ₹3245.50   ₹3287.30     125b  ₹234.56   ✅ WIN
SUNPHARMA    ₹1678.20   ₹1654.80     200b  ₹-89.45   ❌ LOSS
...
```

### Stopping the Dashboard

Press `Ctrl+C` to exit monitoring.

**Note:** Dashboard reads from logs - paper trading engine can run independently.

---

## Feature 3: Multi-Timeframe Testing 🔍

### What It Does
- Tests strategy across 6 different timeframes
- Validates robustness across time scales
- Identifies best timeframe for the strategy
- Compares performance across scales

### Timeframes Tested

| # | Timeframe | Period | Bars | Purpose |
|---|-----------|--------|------|---------|
| 1 | 5-minute | 30 days | ~3,600 | Ultra short-term scalping |
| 2 | 15-minute | 60 days | ~1,450 | Standard intraday (our main) |
| 3 | 1-hour | 60 days | ~360 | Medium-term intraday |
| 4 | Daily | 180 days | ~180 | Swing trading |
| 5 | Weekly | 180 days | ~26 | Position trading |
| 6 | Monthly | 365 days | ~12 | Long-term trends |

### How to Run

```bash
python test_multiple_timeframes.py
```

**Runtime:** ~10-15 minutes (downloads data for 6 timeframes × 49 stocks)

### Output

**Terminal Output:**
- Detailed results for each timeframe
- Top 5 winners and losers per timeframe
- Filter effectiveness (for intraday)
- Comprehensive comparison summary

**CSV File:**
`multi_timeframe_results.csv` contains:
- Timeframe, interval, period
- Total P&L, trades, win rate
- Average P&L per trade

### Understanding Results

**Example output:**
```
================================================================================
                        MULTI-TIMEFRAME SUMMARY
================================================================================

timeframe                 interval  period  total_pnl  total_trades  avg_pnl  win_rate
5-Minute Bars (30 days)   5m        30d     +1,234.56  45           +27.43   58.2%
15-Minute Bars (60 days)  15m       60d     +6,952.07  67           +103.76  60.0%
1-Hour Bars (60 days)     1h        60d     +3,456.78  38           +90.97   55.3%
Daily Bars (180 days)     1d        180d    +2,512.15  30           +83.74   43.3%
Weekly Bars (180 days)    1wk       180d    +1,567.89  12           +130.66  50.0%
Monthly Bars (365 days)   1mo       365d    -234.56    8            -29.32   37.5%

================================================================================
KEY INSIGHTS
================================================================================

✅ BEST TIMEFRAME: 15-Minute Bars (60 days)
   P&L: ₹6,952.07 | Trades: 67 | Win Rate: 60.0%

❌ WORST TIMEFRAME: Monthly Bars (365 days)
   P&L: ₹-234.56 | Trades: 8 | Win Rate: 37.5%

🎯 MOST CONSISTENT: 15-Minute Bars (60 days)
   Win Rate: 60.0% | P&L: ₹6,952.07

📊 OVERALL STATISTICS
   Profitable Timeframes: 5/6
   Total P&L (all timeframes): ₹15,489.89
   Average Win Rate: 50.7%

================================================================================
CONCLUSION
================================================================================
✅ Strategy is ROBUST across timeframes (profitable in >67% of tests)
================================================================================
```

---

## Running All 3 Together 🚀

### Recommended Workflow

**Step 1: Multi-Timeframe Test (one-time)**
```bash
# Validate strategy across all timeframes
python test_multiple_timeframes.py

# Review results
cat multi_timeframe_results.csv
```

**Step 2: Start Paper Trading (runs continuously)**
```bash
# Terminal 1: Start paper trading engine
python run_paper_trading.py
```

**Step 3: Monitor in Real-Time**
```bash
# Terminal 2: Start dashboard
python dashboard/monitor.py 10
```

### Folder Structure

```
nse-quant-trader/
├── run_paper_trading.py          # Launch paper trading
├── test_multiple_timeframes.py   # Multi-timeframe tests
├── multi_timeframe_results.csv   # Results from timeframe tests
│
├── dashboard/
│   └── monitor.py                # Real-time dashboard
│
├── paper_trading_logs/           # All paper trading logs
│   ├── trades_20260724_093000.csv
│   ├── signals_20260724_093000.csv
│   └── daily_summary_20260724_093000.csv
│
└── src/
    └── engine/
        └── paper_trading_engine.py  # Core paper trading logic
```

---

## FAQ

### Q: How long should I paper trade before going live?
**A:** Minimum 30 days, ideally 60-90 days. You need:
- 50+ trades to validate win rate
- Multiple market conditions (trending, ranging)
- Consistent profitability

### Q: Can I run paper trading outside market hours?
**A:** Yes, the engine will sleep automatically and resume during market hours (9:15-15:30 IST).

### Q: Do I need to keep the terminal open?
**A:** For paper trading: YES (or run in background with `nohup` or `screen`)
For dashboard: NO (it just reads logs, can start/stop anytime)

### Q: How much disk space do logs use?
**A:** Very little. Typical day:
- Trades: ~5 KB
- Signals: ~50 KB
- Summary: ~1 KB
- Total: ~50-100 KB/day

### Q: Can I modify the strategy while paper trading?
**A:** Yes, but stop the engine first, make changes, then restart. Old logs remain unchanged.

### Q: Which timeframe is best for my capital?
**A:** 
- Small capital (<₹50K): 15-min or 1-hour (frequent opportunities)
- Medium capital (₹50K-₹2L): Daily bars (swing trading)
- Large capital (>₹2L): Weekly/monthly (position trading)

### Q: What if paper trading P&L doesn't match backtest?
**A:** Normal! Differences due to:
- Backtests use perfect fills at close price
- Paper trading uses latest available data (slight lag)
- Market conditions change
- If difference >20%, investigate filters/logic

---

## Troubleshooting

### Paper Trading Engine Won't Start

**Error: "No module named 'src.engine.paper_trading_engine'"**
```bash
# Run from project root directory
cd /path/to/nse-quant-trader
python run_paper_trading.py
```

**Error: "Log directory doesn't exist"**
```bash
# Create directory manually
mkdir paper_trading_logs
```

### Dashboard Shows "No logs found"

**Solution:**
```bash
# Check if paper trading has run
ls paper_trading_logs/

# If empty, run paper trading first
python run_paper_trading.py
```

### Multi-Timeframe Test Fails

**Error: "15m data not available for startTime..."**
- Yahoo Finance limits intraday data to 60 days
- Solution: Use shorter periods or daily bars

**Error: "HTTP 404"**
- Symbol not found (e.g., TATAMOTORS)
- Normal - script will skip and continue

---

## Next Steps

After running all 3 features:

1. ✅ **Review multi-timeframe results** - identify best timeframe
2. ✅ **Start paper trading** on that timeframe
3. ✅ **Monitor daily** with dashboard
4. ✅ **Collect 30+ days** of paper trading data
5. ✅ **Validate:** Win rate >55%, filter rejection >90%, costs <15%
6. ⏳ **If validated:** Deploy live with small capital (₹10K)
7. ⏳ **Scale gradually** after 60-90 days profitable live trading

---

**Remember:** Paper trading is the FINAL validation before real money. Take it seriously!
