# Backtest Results - 60 Days (15-minute intervals)

> **⚠️ Backtest simulation — not realized returns.** Every ₹ figure below comes from a
> historical simulation with modeled costs, not from money actually made or lost. Slippage,
> partial fills, and liquidity constraints are approximated, not measured. Simulated past
> performance does not predict future results. See [README.md](README.md) for full disclaimers.

**Date:** 2026-07-24  
**Universe:** Nifty 50 (49 symbols)  
**Period:** 60 days lookback  
**Interval:** 15 minutes  
**Strategy:** Multi-indicator composite (MA, RSI, MACD, Bollinger)  
**Weights:** Equal (25% each indicator)  

---

## 📊 Summary Statistics

| Metric | Value |
|--------|-------|
| **Total Net P&L** | **₹370.42** |
| **Total Trades** | 4 |
| **Winning Trades** | 3 (75%) |
| **Losing Trades** | 1 (25%) |
| **Average Trade P&L** | ₹92.61 |
| **Capital per Trade** | ₹5,000 |
| **Return on Capital (approx)** | 7.4% over 60 days |

---

## 🏆 Top Performers

| Symbol | Trades | Win Rate | Net P&L (₹) | Avg P&L per Trade (₹) |
|--------|--------|----------|-------------|----------------------|
| **CIPLA** | 1 | 100% | **390.44** | 390.44 |
| **SBILIFE** | 1 | 100% | **110.05** | 110.05 |
| **BAJAJFINSV** | 1 | 100% | **108.95** | 108.95 |

---

## 📉 Losers

| Symbol | Trades | Win Rate | Net P&L (₹) | Avg P&L per Trade (₹) |
|--------|--------|----------|-------------|----------------------|
| **HINDUNILVR** | 1 | 0% | **-239.02** | -239.02 |

---

## 📈 Analysis

### Key Findings:

1. **Low Signal Generation**: Only 4 trades generated across 49 stocks over 60 days
   - Indicates conservative strategy (high thresholds)
   - Most stocks did not meet the composite signal criteria (±0.35 threshold)

2. **High Win Rate**: 75% (3 out of 4 trades profitable)
   - Suggests signal quality is decent when it triggers
   - Small sample size - statistical significance is limited

3. **Positive Expectancy**: Average ₹92.61 per trade
   - Better than breakeven threshold (~₹40-50 for ₹5,000 trades)
   - One large winner (CIPLA ₹390) offset one large loser (HINDUNILVR -₹239)

4. **Symbol Coverage**: 
   - 45 symbols generated NO trades (91.8%)
   - Only 4 symbols had activity (8.2%)
   - Concentration risk: strategy is very selective

### Strategy Characteristics:

- **Conservative**: Very few signals generated
- **Trend/momentum biased**: MA crossover and MACD have 50% weight
- **Mean-reversion component**: RSI and Bollinger provide 50% counterbalance

### Cost Impact:

Each trade includes:
- STT: 0.025% (sell side)
- Exchange charges: 0.00297%
- SEBI fees: 0.0001%
- Stamp duty: 0.003% (buy side)
- GST on charges
- Assumed slippage: 0.05%

**Round-trip cost: ~0.13-0.15% of trade value**

For ₹5,000 trades: ~₹6.50-7.50 cost per round-trip

---

## ⚠️ Limitations & Caveats

1. **Data Constraint**: Yahoo Finance limits 15-min intraday data to 60 days
   - Original request was 180 days (not possible with 15m bars)
   - For longer backtests, need to use daily bars or Shoonya historical API

2. **Small Sample Size**: Only 4 trades
   - NOT statistically significant
   - Need minimum 30+ trades for meaningful conclusions
   - One bad/good trade heavily skews results

3. **Survivorship Bias**: Uses current Nifty 50 constituents
   - Doesn't account for index rebalancing
   - Historical composition may have been different

4. **Simulated Fills**: 
   - Assumes fills at close price of signal bar
   - No partial fills, no order rejections
   - Slippage is modeled, not measured

5. **Market Regime**: 
   - 60-day period may not capture different market conditions
   - Bull/bear/sideways cycles affect strategy performance

6. **Intraday-only**: 
   - All positions closed by 15:15 IST
   - Misses overnight moves (can be good or bad)

---

## 🎯 Recommendations

### To Improve Strategy:

1. **Lower Signal Thresholds**:
   - Current: ±0.35 composite score
   - Test: ±0.25 or ±0.20 for more signals
   - Trade-off: more trades vs. lower quality

2. **Add Volume Filter**:
   - Require above-average volume for signal confirmation
   - Reduces false signals in low-liquidity periods

3. **Time-of-Day Filter**:
   - Avoid first 15 mins (9:15-9:30) - high volatility
   - Focus on 10:00-14:30 for cleaner signals

4. **Dynamic Position Sizing**:
   - Size positions based on signal strength
   - Stronger signals (score >0.5) → larger size

5. **Stop-Loss Optimization**:
   - Current: fixed 1% stop
   - Test: ATR-based stops (2x ATR) for volatility adjustment

### To Extend Backtest:

1. **Use Daily Bars for 180 Days**:
   ```bash
   # Modify src/data/feed.py to use interval="1d"
   python app.py --mode backtest --days 180
   ```

2. **Use Shoonya Historical API**:
   - After credentials setup
   - Provides authentic broker data
   - Unlimited lookback (subject to broker limits)

3. **Walk-Forward Analysis**:
   - Train on 30 days, test on next 10 days
   - Roll forward, repeat
   - More realistic performance estimate

---

## 📁 Files Generated

- `trading.log` - Detailed execution log
- This report: `backtest_results_60days.md`

---

**Disclaimer**: This is a historical simulation with modeled costs. Past performance does not guarantee future results. The system can lose real money in live trading. Paper trade extensively before deploying capital.
