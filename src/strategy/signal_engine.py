"""
Combines individual indicator signals into one weighted composite score in [-1, +1].
+1 = strongest bullish agreement, -1 = strongest bearish agreement, 0 = neutral/conflicting.

Each sub-signal returns a value in [-1, +1] so weights are comparable and configurable
from config.py / .env without touching this code.
"""
import pandas as pd
from dataclasses import dataclass
from src.strategy.indicators import compute_all


@dataclass
class Signal:
    timestamp: pd.Timestamp
    symbol: str
    score: float          # weighted composite, [-1, 1]
    action: str           # "BUY" | "SELL" | "HOLD"
    components: dict      # per-indicator raw contribution, for logging/debugging


def _ma_crossover_signal(row) -> float:
    if pd.isna(row["sma_fast"]) or pd.isna(row["sma_slow"]):
        return 0.0
    diff = row["sma_fast"] - row["sma_slow"]
    # normalize by slow MA to keep it scale-free across stocks priced differently
    normalized = diff / row["sma_slow"] if row["sma_slow"] else 0.0
    return max(-1.0, min(1.0, normalized * 20))  # scaled; tune the 20x if too jumpy


def _rsi_signal(row) -> float:
    if pd.isna(row["rsi"]):
        return 0.0
    # Binary extremes-only: <30 oversold (bullish), >70 overbought (bearish)
    # Returns 0.0 for neutral range (30-70) to avoid noise
    if row["rsi"] <= 30:
        return (30 - row["rsi"]) / 30.0        # 0..1
    if row["rsi"] >= 70:
        return -((row["rsi"] - 70) / 30.0)     # 0..-1
    return 0.0


def _macd_signal(row) -> float:
    if pd.isna(row["macd_hist"]):
        return 0.0
    ref = abs(row["macd_signal"]) if row["macd_signal"] else 1.0
    normalized = row["macd_hist"] / ref if ref else 0.0
    return max(-1.0, min(1.0, normalized))


def _bollinger_signal(row) -> float:
    if pd.isna(row["bb_upper"]) or pd.isna(row["bb_lower"]):
        return 0.0
    band_width = row["bb_upper"] - row["bb_lower"]
    if band_width <= 0:
        return 0.0
    # price near/through lower band -> bullish mean-reversion; near/through upper -> bearish
    position = (row["close"] - row["bb_mid"]) / (band_width / 2)  # ~ -1..+1 typically
    return max(-1.0, min(1.0, -position))  # inverted: below mid = bullish tilt


def generate_signals(df: pd.DataFrame, symbol: str, weights: dict,
                      buy_threshold: float = 0.25, sell_threshold: float = -0.25) -> pd.DataFrame:
    """
    df must have OHLCV columns. Returns df with an added 'signal' object column
    is avoided (not JSON/CSV friendly) — instead returns score/action columns plus
    per-component columns for transparency.
    """
    enriched = compute_all(df)

    scores = []
    actions = []
    comp_ma, comp_rsi, comp_macd, comp_bb = [], [], [], []

    for _, row in enriched.iterrows():
        s_ma = _ma_crossover_signal(row)
        s_rsi = _rsi_signal(row)
        s_macd = _macd_signal(row)
        s_bb = _bollinger_signal(row)

        composite = (
            weights["ma_crossover"] * s_ma +
            weights["rsi"] * s_rsi +
            weights["macd"] * s_macd +
            weights["bollinger"] * s_bb
        )
        composite = max(-1.0, min(1.0, composite))

        if composite >= buy_threshold:
            action = "BUY"
        elif composite <= sell_threshold:
            action = "SELL"
        else:
            action = "HOLD"

        scores.append(composite)
        actions.append(action)
        comp_ma.append(s_ma)
        comp_rsi.append(s_rsi)
        comp_macd.append(s_macd)
        comp_bb.append(s_bb)

    enriched["symbol"] = symbol
    enriched["signal_score"] = scores
    enriched["signal_action"] = actions
    enriched["comp_ma"] = comp_ma
    enriched["comp_rsi"] = comp_rsi
    enriched["comp_macd"] = comp_macd
    enriched["comp_bb"] = comp_bb
    return enriched


def latest_signal(df: pd.DataFrame, symbol: str, weights: dict) -> Signal:
    """Convenience wrapper for the live engine — returns just the newest bar's signal."""
    enriched = generate_signals(df, symbol, weights)
    last = enriched.iloc[-1]
    return Signal(
        timestamp=last.name if isinstance(last.name, pd.Timestamp) else pd.Timestamp.now(),
        symbol=symbol,
        score=float(last["signal_score"]),
        action=str(last["signal_action"]),
        components={
            "ma_crossover": float(last["comp_ma"]),
            "rsi": float(last["comp_rsi"]),
            "macd": float(last["comp_macd"]),
            "bollinger": float(last["comp_bb"]),
        },
    )
