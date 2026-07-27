"""
Market regime detection using ADX (Average Directional Index).

Regime classification:
- Trending: ADX > 25 (use trend-following strategies)
- Ranging: ADX < 20 (use mean-reversion strategies)
- Transitional: ADX 20-25 (uncertain, require consensus)
"""
import pandas as pd
import numpy as np


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """
    Calculate True Range (TR) for ADX calculation.

    TR = max(high - low, abs(high - prev_close), abs(low - prev_close))
    """
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()

    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)


def directional_movement(high: pd.Series, low: pd.Series) -> tuple:
    """
    Calculate +DM and -DM (directional movement).

    Returns:
        (+DM, -DM) as tuple of Series
    """
    up_move = high - high.shift(1)
    down_move = low.shift(1) - low

    plus_dm = pd.Series(0.0, index=high.index)
    minus_dm = pd.Series(0.0, index=high.index)

    # +DM when up_move > down_move and up_move > 0
    mask_plus = (up_move > down_move) & (up_move > 0)
    plus_dm[mask_plus] = up_move[mask_plus]

    # -DM when down_move > up_move and down_move > 0
    mask_minus = (down_move > up_move) & (down_move > 0)
    minus_dm[mask_minus] = down_move[mask_minus]

    return plus_dm, minus_dm


def adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculate ADX (Average Directional Index).

    ADX measures trend strength (not direction):
    - ADX > 25: strong trend
    - ADX 20-25: weak trend
    - ADX < 20: ranging/choppy market

    Args:
        high: high prices
        low: low prices
        close: close prices
        period: smoothing period (default 14)

    Returns:
        Series with ADX values
    """
    tr = true_range(high, low, close)
    plus_dm, minus_dm = directional_movement(high, low)

    # Smooth TR and DMs using EMA
    atr = tr.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    plus_di = 100 * (plus_dm.ewm(alpha=1/period, min_periods=period, adjust=False).mean() / atr)
    minus_di = 100 * (minus_dm.ewm(alpha=1/period, min_periods=period, adjust=False).mean() / atr)

    # Calculate DX (Directional Index)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)

    # Calculate ADX (smoothed DX)
    adx_line = dx.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

    return adx_line.fillna(0)


def classify_regime(adx_value: float, trending_threshold: float = 25.0,
                     ranging_threshold: float = 20.0) -> str:
    """
    Classify market regime based on ADX value.

    Args:
        adx_value: current ADX value
        trending_threshold: ADX above this = trending
        ranging_threshold: ADX below this = ranging

    Returns:
        "trending", "ranging", or "transitional"
    """
    if pd.isna(adx_value) or adx_value == 0:
        return "unknown"

    if adx_value > trending_threshold:
        return "trending"
    elif adx_value < ranging_threshold:
        return "ranging"
    else:
        return "transitional"


def add_regime_to_signals(df: pd.DataFrame, adx_period: int = 14) -> pd.DataFrame:
    """
    Add ADX and regime classification columns to signals dataframe.

    Args:
        df: DataFrame with OHLCV data
        adx_period: ADX calculation period

    Returns:
        DataFrame with added 'adx' and 'regime' columns
    """
    df = df.copy()
    df["adx"] = adx(df["high"], df["low"], df["close"], adx_period)
    df["regime"] = df["adx"].apply(classify_regime)
    return df


def regime_strategy_router(regime: str, signal_score: float,
                            trend_threshold: float = 0.25,
                            reversion_threshold: float = 0.30) -> str:
    """
    Route signal to appropriate strategy based on regime.

    Args:
        regime: market regime ("trending", "ranging", "transitional", "unknown")
        signal_score: composite signal score
        trend_threshold: threshold for trending regime signals
        reversion_threshold: threshold for ranging regime signals

    Returns:
        "BUY", "SELL", or "HOLD"
    """
    if regime == "trending":
        # In trending markets, use lower threshold (catch trends earlier)
        if signal_score >= trend_threshold:
            return "BUY"
        elif signal_score <= -trend_threshold:
            return "SELL"
        else:
            return "HOLD"

    elif regime == "ranging":
        # In ranging markets, use higher threshold (wait for extremes)
        if signal_score >= reversion_threshold:
            return "BUY"
        elif signal_score <= -reversion_threshold:
            return "SELL"
        else:
            return "HOLD"

    elif regime == "transitional":
        # In transitional, require strong consensus (midpoint of thresholds)
        mid_threshold = (trend_threshold + reversion_threshold) / 2
        if signal_score >= mid_threshold:
            return "BUY"
        elif signal_score <= -mid_threshold:
            return "SELL"
        else:
            return "HOLD"

    else:  # unknown
        # If regime unknown, use conservative threshold
        if signal_score >= reversion_threshold:
            return "BUY"
        elif signal_score <= -reversion_threshold:
            return "SELL"
        else:
            return "HOLD"
