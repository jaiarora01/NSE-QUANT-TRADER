#!/bin/bash
# Quick status check for live paper trading

echo "════════════════════════════════════════════════════════════════"
echo "         LIVE PAPER TRADING STATUS CHECK"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Find latest log files
LATEST_SIGNALS=$(ls -t paper_trading_logs/signals_*.csv 2>/dev/null | head -1)
LATEST_TRADES=$(ls -t paper_trading_logs/trades_*.csv 2>/dev/null | head -1)

if [ -z "$LATEST_SIGNALS" ]; then
    echo "❌ No logs found - paper trading may not be running"
    echo ""
    echo "To start: python3 run_paper_trading.py"
    exit 1
fi

echo "📅 Current Time: $(date '+%Y-%m-%d %H:%M:%S IST')"
echo ""

# Check how recent the logs are
LAST_MODIFIED=$(stat -f "%Sm" -t "%H:%M:%S" "$LATEST_SIGNALS")
echo "📊 Latest Signal: $LAST_MODIFIED"
echo ""

# Count signals
SIGNAL_COUNT=$(wc -l < "$LATEST_SIGNALS")
SIGNAL_COUNT=$((SIGNAL_COUNT - 1))  # Remove header
echo "🔍 Total Signals Today: $SIGNAL_COUNT"
echo ""

# Count trades
if [ -f "$LATEST_TRADES" ]; then
    TRADE_COUNT=$(wc -l < "$LATEST_TRADES")
    TRADE_COUNT=$((TRADE_COUNT - 1))  # Remove header
    echo "💼 Trades Executed: $TRADE_COUNT"

    if [ $TRADE_COUNT -gt 0 ]; then
        echo ""
        echo "Recent Trades:"
        echo "────────────────────────────────────────────────────────────────"
        tail -5 "$LATEST_TRADES" | column -t -s','
    fi
else
    echo "💼 Trades Executed: 0"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo ""

# Show last 5 signals
echo "📈 Last 5 Signals:"
echo "────────────────────────────────────────────────────────────────"
tail -5 "$LATEST_SIGNALS" | awk -F',' 'NR>1 {
    timestamp=substr($1, 12, 8)
    printf "%-8s  %-12s  Score: %+7.3f  Action: %-4s  Status: %s\n",
           timestamp, $2, $3, $4, $7
}'
echo ""

# Check for strong signals (close to threshold)
echo "🎯 Strongest Signals Today:"
echo "────────────────────────────────────────────────────────────────"
tail -n +2 "$LATEST_SIGNALS" | sort -t',' -k3 -rn | head -3 | awk -F',' '{
    printf "%-12s  Score: %+7.3f  (Need 0.25 to BUY)\n", $2, $3
}'
echo ""

echo "════════════════════════════════════════════════════════════════"
echo "💡 Commands:"
echo "   Watch live: tail -f $LATEST_SIGNALS"
echo "   Dashboard:  python3 dashboard/monitor.py 10"
echo "   Session log: cat PAPER_TRADING_SESSION_2026-07-27.md"
echo "════════════════════════════════════════════════════════════════"
