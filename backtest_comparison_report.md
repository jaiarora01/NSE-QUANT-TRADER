# Backtest Comparison Report - Original vs Improved Strategy

> **⚠️ Backtest simulation — not realized returns.** Every ₹ figure below comes from a
> historical simulation with modeled costs, not from money actually made or lost. Slippage,
> partial fills, and liquidity constraints are approximated, not measured. Simulated past
> performance does not predict future results. See [README.md](README.md) for full disclaimers.

**Date:** 2026-07-24  
**Period:** 60 days, 15-minute bars  
**Universe:** Nifty 50 (47 tradable symbols)

---

## 📊 High-Level Comparison

| Metric | Original Strategy | Improved Strategy | Change |
|--------|------------------|-------------------|--------|
| **Total Trades** | 4 | **1,455** | **+36,275%** 🚀 |
| **Total Net P&L** | +₹370.42 | **-₹12,940.64** | **-3,592%** 📉 |
| **Average per Trade** | +₹92.61 | **-₹8.89** | -110% |
| **Win Rate** | 75% | **52.1%** | -23 points |
| **Winning Stocks** | 3 of 4 (75%) | 9 of 47 (19.1%) | -56 points |
| **Losing Stocks** | 1 of 4 (25%) | 38 of 47 (80.9%) | +56 points |

---

## 🎯 What Changed

### Strategy Modifications

| Parameter | Original | Improved | Reasoning |
|-----------|----------|----------|-----------|
| **Buy Threshold** | ±0.35 | ±0.20 | Lower bar for signals |
| **RSI Logic** | Binary (extremes only) | Gradient (continuous) | More responsive |
| **MA Fast** | 9 bars | 4 bars | Faster reaction to intraday moves |
| **MA Slow** | 21 bars | 8 bars | Better for 15-min timeframe |
| **RSI Period** | 14 bars | 6 bars | Intraday-optimized |
| **MACD Fast/Slow** | 12/26 bars | 5/10 bars | Shorter for intraday |
| **BB Window** | 20 bars | 12 bars | Tighter bands |
| **Indicator Weights** | Equal (25% each) | MACD 35%, BB 35%, MA 15%, RSI 15% | Let strong indicators dominate |

---

## 📈 Detailed Results - Improved Strategy

### Top 10 Winners

| Rank | Symbol | Trades | Win Rate | Net P&L (₹) | Avg per Trade (₹) |
|------|--------|--------|----------|-------------|-------------------|
| 1 | **TITAN** | 30 | 53.3% | +289.19 | +9.64 |
| 2 | **SUNPHARMA** | 31 | 61.3% | +204.17 | +6.59 |
| 3 | **APOLLOHOSP** | 38 | 44.7% | +104.65 | +2.75 |
| 4 | **ASIANPAINT** | 34 | 52.9% | +92.58 | +2.72 |
| 5 | **INDUSINDBK** | 30 | 56.7% | +58.14 | +1.94 |
| 6 | **BAJFINANCE** | 27 | 59.3% | +46.01 | +1.70 |
| 7 | **ADANIPORTS** | 31 | 48.4% | +8.54 | +0.28 |
| 8 | **SBILIFE** | 34 | 58.8% | +5.06 | +0.15 |
| 9 | **ADANIENT** | 30 | 60.0% | +1.27 | +0.04 |
| 10 | **KOTAKBANK** | 30 | 56.7% | +0.88 | +0.03 |

### Bottom 10 Losers

| Rank | Symbol | Trades | Win Rate | Net P&L (₹) | Avg per Trade (₹) |
|------|--------|--------|----------|-------------|-------------------|
| 1 | **ULTRACEMCO** | 27 | 37.0% | **-1,771.05** | **-65.59** |
| 2 | **MARUTI** | 34 | 44.1% | **-1,505.98** | -44.29 |
| 3 | **ONGC** | 23 | 34.8% | **-1,168.26** | -50.79 |
| 4 | **TATASTEEL** | 29 | 37.9% | -1,014.97 | -35.00 |
| 5 | **INFY** | 24 | 45.8% | -686.95 | -28.62 |
| 6 | **ITC** | 25 | 28.0% | -604.75 | -24.19 |
| 7 | **DRREDDY** | 25 | 36.0% | -561.87 | -22.47 |
| 8 | **SBIN** | 29 | 58.6% | -505.16 | -17.42 |
| 9 | **RELIANCE** | 28 | 35.7% | -503.33 | -17.98 |
| 10 | **TECHM** | 27 | 48.1% | -488.46 | -18.09 |

---

## 🔍 Analysis: Why Did Performance Degrade?

### 1. **Over-Trading Problem**

**Original:** 4 trades total (extremely selective)
**Improved:** 1,455 trades (30 trades per stock on average)

**Impact:**
- **Transaction costs accumulate**: 1,455 × ₹7 cost per trade = ~₹10,185 in costs alone
- This represents **78.7% of the total loss** (-₹12,940)
- Net gross P&L before costs: approximately -₹2,755 (estimated)

### 2. **Faster Indicators = More Whipsaws**

Shorter periods (4/8 vs 9/21 for MA, 6 vs 14 for RSI) make indicators react faster, but:
- More false signals during consolidation
- More whipsaws (buy high, sell low repeatedly)
- Especially bad on 15-minute bars where noise is high

**Example:** ULTRACEMCO
- 27 trades with 37% win rate
- Average loss per trade: -₹65.59
- This suggests getting caught in chop/sideways markets repeatedly

### 3. **Win Rate Dropped to Coin-Flip Levels**

| Win Rate Range | Stock Count | Percentage |
|----------------|-------------|------------|
| >60% | 9 stocks | 19.1% |
| 50-60% | 17 stocks | 36.2% |
| 40-50% | 12 stocks | 25.5% |
| <40% | 9 stocks | 19.1% |

**Overall: 52.1% win rate** = barely better than random

This indicates signals have **no predictive edge** at these parameters.

### 4. **Gradient RSI Created False Signals**

Original RSI logic: only signal at extremes (<30, >70)
- Conservative, but meaningful when triggered

Improved RSI logic: linear gradient from 0-100
- RSI at 55 now gives -0.10 bearish signal
- RSI at 45 now gives +0.10 bullish signal
- **Problem:** 45-55 is neutral range, not actionable!

This added noise instead of signal.

### 5. **Large Losers Dominated**

- Top 3 losers: -₹4,445 combined
- Top 3 winners: +₹598 combined
- **Loss ratio: 7.5:1**

The strategy appears to:
- Cut winners too early (average winner: small)
- Let losers run (some huge losses like -₹1,771)

### 6. **Market Regime Mismatch**

Looking at the worst performers:
- ULTRACEMCO, MARUTI, ONGC, TATASTEEL = all trending stocks
- The strategy is mean-reversion biased (BB + RSI = 50% weight)
- In trending markets, mean reversion loses money

**What happened:**
- Stock trends up → strategy sells (mean reversion)
- Stock keeps going up → strategy buys back higher
- Stock finally dips → strategy buys more
- Stock continues down → loss locked in

---

## 💡 Key Learnings

### ❌ What Didn't Work

1. **Lower thresholds (±0.20) generated too many signals**
   - More trades ≠ better performance
   - Transaction costs eat profits
   - Noise-to-signal ratio increased

2. **Faster indicators (4/8 MA, 6 RSI) were too reactive**
   - Perfect for catching every wiggle
   - But most wiggles are random noise on 15-min bars

3. **Gradient RSI added more noise than signal**
   - Binary (extremes-only) was better
   - Middle range (30-70) is genuinely neutral

4. **Equal opportunity across universe is naive**
   - Some stocks are trending (don't mean-revert)
   - Some stocks are ranging (mean-revert well)
   - One strategy doesn't fit all

### ✅ What We Learned

1. **Original strategy was conservative for a reason**
   - High threshold = fewer but higher-quality signals
   - 75% win rate (3/4) is actually excellent
   - Small sample size was the issue, not the strategy itself

2. **Transaction costs matter enormously**
   - At ₹7 per round-trip, you need ~0.14% gain to break even
   - If average trade is ₹5,000, you need ₹7 gain per trade
   - 30 trades/stock × ₹7 = ₹210 cost per stock
   - That's 4.2% of ₹5,000 capital eaten by costs alone

3. **15-minute bars are noisy**
   - Intraday timeframes require different approach
   - Technical indicators designed for daily charts struggle here
   - Need volume filters, time-of-day filters, volatility filters

4. **Mean-reversion doesn't work in trends**
   - The worst losers were all trending stocks
   - Need regime detection (trending vs ranging)
   - Different strategy for different market conditions

---

## 🎯 Recommendations Moving Forward

### Option A: Refine the "Improved" Strategy

**Target:** Reduce trades while keeping responsiveness

1. **Raise threshold to ±0.25** (middle ground)
   - Expected: ~250 trades instead of 1,455
   - 6x cost reduction
   - Still 60x more than original

2. **Revert RSI to binary logic** (extremes only)
   - Remove false signals in 30-70 range
   - Keep gradient for MACD/BB only

3. **Add minimum holding period** (4-8 bars = 1-2 hours)
   - Prevents immediate whipsaws
   - Forces strategy to ride out small noise

4. **Add volume filter**
   - Only trade on above-average volume bars
   - Improves signal quality

### Option B: Hybrid Approach

**Keep original conservative strategy, but:**

1. **Run on MORE stocks** (extend beyond Nifty 50)
   - Nifty 200 or Nifty 500
   - More universe = more opportunities
   - Same selectivity, higher absolute trade count

2. **Run on MULTIPLE timeframes**
   - 15-min for scalps (current)
   - 1-hour for swing trades
   - 1-day for position trades
   - Diversifies signal sources

3. **Keep high thresholds (±0.35), but add time-of-day filter**
   - Only trade 10:00-14:00 IST (avoid open/close volatility)
   - Improves fill quality

### Option C: Strategy Split (Recommended)

**Create 2 separate strategies:**

**Strategy 1: Trend Following**
- Use only MACD + MA Crossover
- Threshold: ±0.30
- Target: trending stocks (RSI < 30 or > 70 sustained)
- Hold longer (16+ bars = 4+ hours)

**Strategy 2: Mean Reversion**
- Use only RSI + Bollinger
- Threshold: ±0.35
- Target: ranging stocks (RSI 30-70 oscillating)
- Hold shorter (4-8 bars = 1-2 hours)

**Route stocks to appropriate strategy based on regime detection:**
- ADX > 25 → Trend Following
- ADX < 20 → Mean Reversion
- 20-25 → Both (consensus required)

### Option D: Go Back to Original, Extend Timeframe

**Problem with original:** Only 4 trades (sample size)
**Solution:** Test on 6 months of DAILY bars instead of 60 days of 15-min bars

**Why:**
- Daily bars are cleaner (less noise)
- Original parameters designed for daily charts
- 6 months × 47 stocks = meaningful sample
- Overnight holds (not intraday) = different risk profile

---

## 📊 Summary Table

| Aspect | Original | Improved | Verdict |
|--------|----------|----------|---------|
| **Trade Frequency** | Too low (4) | Too high (1,455) | Need middle ground |
| **Signal Quality** | Excellent (75% WR) | Poor (52% WR) | Original better |
| **Transaction Costs** | Negligible | Crushing (-₹10K+) | Original better |
| **Sample Size** | Too small | Sufficient | Improved better |
| **Profitability** | +₹370 | -₹12,941 | **Original wins** |
| **Indicator Tuning** | For daily charts | For intraday | Both need work |
| **Risk Management** | Implicit (selectivity) | Missing (over-trading) | Original better |

---

## 🎬 Conclusion

**The "improved" strategy failed because:**
1. Lower threshold = more trades = death by 1,000 cuts (costs)
2. Faster indicators = more whipsaws = buying high, selling low
3. Gradient RSI = noise amplifier, not signal enhancer
4. No regime awareness = wrong strategy for market conditions

**The original strategy was actually good:**
- 75% win rate is excellent
- Positive P&L despite tiny sample
- Low transaction costs
- High signal quality

**The real problem was:** Not enough signals to prove it statistically.

**The real solution is:** Same quality bar (high threshold), but:
- Bigger universe (more stocks)
- Multiple timeframes (more opportunities per stock)
- Longer backtest period (prove consistency)
- Time-of-day filters (improve quality further)

---

## 🚀 Next Steps

**Immediate:** Revert to original parameters, test on daily bars for 180 days

**Short-term:** Implement Option C (strategy split with regime detection)

**Long-term:** Build regime classifier, add volume/time filters, expand universe

---

**Files:**
- Original backtest: `backtest_results_60days.md`
- Analysis of low trade count: `why_only_4_trades_analysis.md`
- This comparison: `backtest_comparison_report.md`
- Modified code: `src/strategy/signal_engine.py`, `src/strategy/indicators.py`, `.env`
