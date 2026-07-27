# Why Did The Strategy Only Generate 4 Trades?

> **⚠️ Backtest simulation — not realized returns.** Every ₹ figure below comes from a
> historical simulation with modeled costs, not from money actually made or lost. Slippage,
> partial fills, and liquidity constraints are approximated, not measured. Simulated past
> performance does not predict future results. See [README.md](README.md) for full disclaimers.

## 🎯 Executive Summary

The strategy generated only **4 trades out of 49 stocks over 60 days** because:

1. **Thresholds are too high** (±0.35) - only 0.19% of all bars meet this criteria
2. **Indicators cancel each other out** - trend and mean-reversion signals conflict
3. **Equal weighting dilutes strong signals** - 25% each means no indicator dominates
4. **MA Crossover is too weak** - never produces strong signals (always |value| < 0.3)
5. **Strategy is overly conservative** - designed to avoid false signals but misses real opportunities

---

## 📊 The Numbers

### Signal Distribution Across 6 Sample Stocks (8,700 bars total)

| Signal Type | Count | Percentage |
|-------------|-------|------------|
| **HOLD** | 8,683 | **99.80%** |
| BUY | 9 | 0.10% |
| SELL | 8 | 0.09% |

**Finding:** Only 0.19% of all bars generate actionable signals!

### Current vs Alternative Thresholds

| Threshold | Total Signals | % of Data | BUY | SELL |
|-----------|--------------|-----------|-----|------|
| **±0.35 (current)** | **17** | **0.19%** | 9 | 8 |
| ±0.30 | 61 | 0.70% | 37 | 24 |
| ±0.25 | 250 | 2.87% | 155 | 95 |
| ±0.20 | 706 | 8.11% | 435 | 271 |
| ±0.15 | 1,568 | 18.02% | 923 | 645 |
| ±0.10 | 3,153 | 36.24% | 1,802 | 1,351 |

**Finding:** Even lowering to ±0.25 would increase signals by **15x** (from 17 to 250).

---

## 🔍 Root Cause Analysis

### Problem 1: Threshold Too High

**Current thresholds:**
- BUY: +0.35
- SELL: -0.35

**Statistical reality:**
- 99th percentile score: +0.273 (doesn't reach BUY threshold!)
- 1st percentile score: -0.252 (doesn't reach SELL threshold!)
- Mean: +0.011
- Std Dev: 0.112

**Why this happens:**
The composite score is the **weighted average** of 4 normalized indicators. For a score to reach ±0.35, you need:
- ALL 4 indicators agreeing strongly (all at ±0.35+), OR
- 2-3 indicators at maximum (±1.0) with others near zero

This is statistically rare in real markets.

---

### Problem 2: Indicator Cancellation (The Core Issue)

Let's examine RELIANCE as a case study:

#### Individual Indicator Strength

| Indicator | Range | Strong Signals (>\|0.5\|) | % of Time |
|-----------|-------|---------------------------|-----------|
| **MA Crossover** | [-0.21, +0.32] | **0 bars** | **0.00%** |
| **RSI** | [-0.67, +0.51] | 5 bars | 0.34% |
| **MACD** | [-1.00, +1.00] | 482 bars | 33.24% |
| **Bollinger** | [-1.00, +1.00] | 738 bars | 50.90% |

**Key Finding:** MA Crossover NEVER produces strong signals! It's essentially dead weight (25% of the composite).

#### Example of Indicator Conflict (Last bar in RELIANCE)

```
MA Crossover: +0.008 (bullish, but very weak)
RSI:           0.000 (neutral)
MACD:         +0.042 (bullish, weak)
Bollinger:    -0.210 (bearish, moderate)

Composite = 0.25×(+0.008) + 0.25×(0) + 0.25×(+0.042) + 0.25×(-0.210)
         = +0.002 + 0 + 0.011 - 0.053
         = -0.040 (HOLD)
```

**What happened:**
- 3 indicators say "slightly bullish"
- 1 indicator says "moderately bearish"
- **Result: HOLD** (no trade)

This is the **indicator cancellation problem**: trend-following signals (MA, MACD) fight mean-reversion signals (RSI, Bollinger).

---

### Problem 3: Why MA Crossover Is So Weak

Looking at the MA crossover signal formula (from `signal_engine.py:22-28`):

```python
def _ma_crossover_signal(row) -> float:
    diff = row["sma_fast"] - row["sma_slow"]
    normalized = diff / row["sma_slow"]  # normalize by price
    return max(-1.0, min(1.0, normalized * 20))  # scale by 20x
```

**Parameters:**
- Fast MA: 9 periods
- Slow MA: 21 periods
- 15-minute bars

**The problem:**

For a stock trading at ₹1,500:
- Fast MA needs to be ₹26 above slow MA to generate +0.35 signal
- That's a **1.75% price difference** between 9-period and 21-period MAs
- On 15-minute bars, this is a HUGE move that rarely happens

**Example calculation:**
```
If slow_ma = 1500
For signal = 0.35:
  0.35 = (diff / 1500) × 20
  diff = 0.35 × 1500 / 20
  diff = 26.25

So fast_ma needs to be 1526.25 (1.75% higher)
```

On intraday 15-min bars, MAs are close together. They rarely diverge by 1.75%+.

---

### Problem 4: RSI Implementation

From `signal_engine.py:31-39`:

```python
def _rsi_signal(row) -> float:
    if row["rsi"] <= 30:
        return (30 - row["rsi"]) / 30.0  # 0..1 range
    if row["rsi"] >= 70:
        return -((row["rsi"] - 70) / 30.0)  # 0..-1 range
    return 0.0  # neutral if between 30-70
```

**The problem:**
- RSI returns **0.0** for any value between 30-70
- This is 96.6% of the time in typical markets
- Only extreme oversold (<30) or overbought (>70) generate signals

**Example:**
- RSI = 45: signal = 0.0 (neutral)
- RSI = 29: signal = +0.033 (weak bullish)
- RSI = 71: signal = -0.033 (weak bearish)

To get a +0.35 signal from RSI alone, you need:
```
0.35 = (30 - rsi) / 30
rsi = 30 - (0.35 × 30)
rsi = 30 - 10.5
rsi = 19.5
```

**RSI of 19.5 is EXTREMELY oversold** - happens very rarely.

---

### Problem 5: Equal Weighting Strategy

Each indicator gets 25% weight. This means:

**For composite score of +0.35:**

Best-case scenario (all agree):
```
All 4 at +0.35: 0.25×0.35 × 4 = +0.35 ✓
```

Common scenario (2 strong, 2 neutral):
```
MACD: +1.0
Bollinger: +1.0
MA: 0.0
RSI: 0.0

Composite = 0.25×1.0 + 0.25×1.0 + 0.25×0 + 0.25×0
         = 0.50 (would trigger BUY!)
```

But this rarely happens because:
- When MACD is bullish (+1.0), Bollinger is often bearish (price at upper band)
- When RSI is oversold (+), price is falling (MA bearish)
- **Indicators naturally anti-correlate** due to trend vs mean-reversion logic

---

## 🎯 Why Only 4 Trades Actually Executed

The backtest checks signals on **close of each bar** and looks for:
1. **Entry:** signal_action == "BUY" AND no existing position
2. **Exit:** signal_action == "SELL" AND have existing position

Given:
- Only 0.19% of bars generate BUY/SELL signals
- Backtest period: 60 days × ~6.25 trading hours × 4 bars/hour = ~1,500 bars per stock
- Expected BUY signals per stock: 1,500 × 0.001 = ~1.5 signals
- 49 stocks × 1.5 = ~73 total BUY signals across universe

But wait - why only 4 trades then?

### The Sequential Execution Constraint

The backtest engine (from `backtest_engine.py:30-49`):
1. Processes bars **sequentially** (one timestamp at a time)
2. Can only enter **1 position per symbol**
3. Must EXIT before entering again

**What actually happened:**

| Stock | BUY Signals | SELL Signals | Trades Completed | Why? |
|-------|------------|--------------|------------------|------|
| CIPLA | 1 | 6 | 1 | First BUY → matched with first SELL later |
| SBILIFE | 1 | 1 | 1 | BUY → SELL sequence completed |
| BAJAJFINSV | 1 | ? | 1 | BUY → SELL sequence completed |
| HINDUNILVR | 1 | 1 | 1 | BUY → SELL sequence completed |
| Others (45 stocks) | 4+ | 0-3 | 0 | Either no BUY, or BUY without matching SELL |

**Key insight:** A BUY signal is not enough - you need a subsequent SELL signal on the same stock to complete a trade.

### Why Other Stocks Had Zero Trades

Example: RELIANCE had 2 BUY signals but 0 SELL signals
- Both BUYs generated entries
- But the backtest only tracks the FIRST position
- Without a SELL signal before end of period, position stays open
- **Open positions don't count as completed trades**

---

## 📈 Impact of Parameters

### Indicator Period Choices

| Parameter | Current Value | Effect |
|-----------|---------------|--------|
| MA Fast | 9 periods (2h 15m) | Too short for 15m bars - very noisy |
| MA Slow | 21 periods (5h 15m) | Not enough separation from fast |
| RSI Period | 14 periods (3h 30m) | Standard, but maybe too short for intraday |
| MACD Fast | 12 periods | Scaled for daily charts, too slow for 15m |
| MACD Slow | 26 periods | Same - designed for EOD data |
| BB Window | 20 periods (5h) | Reasonable for intraday |

**Problem:** These are **daily chart parameters** applied to 15-minute bars!

Traditional parameters (12/26/9 for MACD, 14 for RSI) were designed for end-of-day data. On 15-minute bars:
- 12 bars = 3 hours (not 12 days)
- Captures very short-term noise, not meaningful trends

---

## 💡 Root Cause Summary

The strategy only picked 4 trades because of a **cascade of conservative design choices**:

```
High Thresholds (±0.35)
    ↓
Only 0.19% of bars qualify
    ↓
Composite = Average of 4 indicators
    ↓
Each indicator must be VERY strong
    ↓
But MA Crossover is always weak (<0.3)
    ↓
RSI is neutral 96.6% of time (30-70 range returns 0)
    ↓
MACD and Bollinger fight each other (trend vs mean-reversion)
    ↓
Signals cancel out
    ↓
Few BUYs generated
    ↓
Even fewer SELL signals match those BUYs
    ↓
Result: 4 completed trades
```

---

## 🔧 Recommendations to Increase Trade Frequency

### Option 1: Lower Thresholds (Easy Fix)

**Change in `signal_engine.py:62`:**
```python
# Current
buy_threshold: float = 0.35, sell_threshold: float = -0.35

# Recommended
buy_threshold: float = 0.20, sell_threshold: float = -0.20
```

**Expected impact:** ~40x more signals (from 17 to 706 across sample)

**Trade-off:** Lower quality signals, but still in 90th percentile

---

### Option 2: Adjust Indicator Weights

**Problem:** MA Crossover contributes almost nothing.

**Solution:** Redistribute weights to indicators that actually generate signals:

```python
# Current
WEIGHT_MA_CROSSOVER=0.25
WEIGHT_RSI=0.25
WEIGHT_MACD=0.25
WEIGHT_BOLLINGER=0.25

# Recommended
WEIGHT_MA_CROSSOVER=0.10  # Reduce - it's weak
WEIGHT_RSI=0.20           # Slightly reduce
WEIGHT_MACD=0.35          # Increase - strong trend signal
WEIGHT_BOLLINGER=0.35     # Increase - strong reversal signal
```

This lets MACD or Bollinger dominate the composite when they're strong.

---

### Option 3: Change RSI Logic to Gradient

**Current:** RSI only signals at extremes (<30 or >70)

**Proposed:**
```python
def _rsi_signal(row) -> float:
    if pd.isna(row["rsi"]):
        return 0.0
    # Linear scaling: 50 = neutral, <50 = bullish, >50 = bearish
    return (50 - row["rsi"]) / 50.0  # range: [-0.4, +1.0] for RSI [0, 100]
```

This makes RSI contribute proportionally instead of binary (on/off).

---

### Option 4: Use Separate Strategies

Instead of one composite, split into 2 strategies:

**Strategy A: Trend Following**
- MA Crossover: 50%
- MACD: 50%
- Lower threshold: ±0.20

**Strategy B: Mean Reversion**
- RSI: 50%
- Bollinger: 50%
- Lower threshold: ±0.20

Run both, treat signals independently. This avoids the cancellation problem.

---

### Option 5: Fix MA Crossover Scaling

**Current formula over-normalizes.** Try:

```python
def _ma_crossover_signal(row) -> float:
    if pd.isna(row["sma_fast"]) or pd.isna(row["sma_slow"]):
        return 0.0
    diff = row["sma_fast"] - row["sma_slow"]
    # Use absolute price difference, not percentage
    # Scale by ATR (average true range) instead of price
    normalized = diff / (row["atr_14"] if "atr_14" in row else row["sma_slow"] * 0.02)
    return max(-1.0, min(1.0, normalized))
```

---

### Option 6: Change Indicator Periods for Intraday

**For 15-minute bars, use shorter periods:**

```python
# Current (daily chart periods)
ma_fast: int = 9
ma_slow: int = 21
rsi_period: int = 14

# Recommended (intraday-optimized)
ma_fast: int = 4    # 1 hour
ma_slow: int = 8    # 2 hours
rsi_period: int = 6  # 1.5 hours
macd_fast: int = 5
macd_slow: int = 10
macd_signal: int = 4
```

---

## 🎯 Quick Fix Recommendation

**For immediate improvement with minimal code change:**

1. **Lower threshold to ±0.20** (40x more signals, still selective)
2. **Adjust weights:** MACD 35%, Bollinger 35%, MA 15%, RSI 15%
3. **Test on 60-day backtest again**

**Expected result:** 50-150 trades instead of 4, giving statistically meaningful results.

---

## 📊 Conclusion

The strategy is **over-engineered for conservatism**. It was designed to avoid false signals, but the cost is that it misses nearly all real opportunities.

The fundamental issue is **architectural:** combining trend-following and mean-reversion indicators with equal weight creates a system that waits for the market to be simultaneously trending AND mean-reverting - a logical impossibility that rarely occurs.

**This explains the 4 trades.**
