"""
Indicator calculations. Pure functions over a pandas DataFrame with columns:
open, high, low, close, volume — indexed by timestamp.
No lookahead: every value at row i only uses data from rows <= i.
"""
import pandas as pd
import numpy as np


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False, min_periods=span).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out = 100 - (100 / (1 + rs))
    return out.fillna(50)  # neutral when undefined (e.g. flat/insufficient data)


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    ema_fast = ema(series, fast)
    ema_slow = ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def bollinger_bands(series: pd.Series, window: int = 20, num_std: float = 2.0):
    mid = sma(series, window)
    std = series.rolling(window=window, min_periods=window).std()
    upper = mid + num_std * std
    lower = mid - num_std * std
    return upper, mid, lower


def compute_all(df: pd.DataFrame,
                 ma_fast: int = 6, ma_slow: int = 12,
                 rsi_period: int = 10,
                 macd_fast: int = 8, macd_slow: int = 16, macd_signal: int = 6,
                 bb_window: int = 16, bb_std: float = 2.0) -> pd.DataFrame:
    """Attaches all indicator columns to a copy of df and returns it."""
    out = df.copy()
    close = out["close"]

    out["sma_fast"] = sma(close, ma_fast)
    out["sma_slow"] = sma(close, ma_slow)

    out["rsi"] = rsi(close, rsi_period)

    macd_line, signal_line, hist = macd(close, macd_fast, macd_slow, macd_signal)
    out["macd"] = macd_line
    out["macd_signal"] = signal_line
    out["macd_hist"] = hist

    upper, mid, lower = bollinger_bands(close, bb_window, bb_std)
    out["bb_upper"] = upper
    out["bb_mid"] = mid
    out["bb_lower"] = lower

    return out
