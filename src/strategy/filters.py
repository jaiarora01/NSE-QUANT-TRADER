"""
Signal quality filters to improve strategy performance.

Filters implemented:
- Volume filter: only trade on above-average volume
- Time-of-day filter: avoid volatile open/close periods
- Minimum holding period: prevent immediate whipsaws
"""
import pandas as pd
from datetime import time as dtime


def volume_filter(row, df, lookback: int = 20) -> bool:
    """
    Returns True if current volume is above the rolling average.

    Args:
        row: current bar
        df: full dataframe with volume column
        lookback: periods for rolling average

    Returns:
        True if volume > average, False otherwise
    """
    if pd.isna(row.get("volume")) or row.get("volume", 0) == 0:
        return False

    # Get the index position of this row
    try:
        idx = df.index.get_loc(row.name)
    except KeyError:
        return True  # If we can't find it, don't filter

    # Calculate rolling average up to (but not including) current bar
    if idx < lookback:
        return True  # Not enough history, allow trade

    avg_volume = df["volume"].iloc[max(0, idx - lookback):idx].mean()
    return row["volume"] > avg_volume


def time_of_day_filter(timestamp: pd.Timestamp,
                        avoid_open_minutes: int = 30,
                        avoid_close_minutes: int = 30,
                        market_open: str = "09:15",
                        market_close: str = "15:30") -> bool:
    """
    Returns True if timestamp is in the "safe trading window".

    Avoids:
    - First N minutes after market open (high volatility, wide spreads)
    - Last N minutes before market close (manipulation, liquidity dry-up)

    Args:
        timestamp: bar timestamp
        avoid_open_minutes: minutes to avoid after open
        avoid_close_minutes: minutes to avoid before close
        market_open: market open time (HH:MM)
        market_close: market close time (HH:MM)

    Returns:
        True if safe to trade, False if in blackout window
    """
    if not isinstance(timestamp, pd.Timestamp):
        return True  # Can't determine, allow

    bar_time = timestamp.time()

    # Parse market hours
    open_h, open_m = map(int, market_open.split(":"))
    close_h, close_m = map(int, market_close.split(":"))

    open_time = dtime(open_h, open_m)
    close_time = dtime(close_h, close_m)

    # Calculate safe window boundaries
    safe_start_m = open_m + avoid_open_minutes
    safe_start_h = open_h + (safe_start_m // 60)
    safe_start_m = safe_start_m % 60
    safe_start = dtime(safe_start_h, safe_start_m)

    safe_end_m = close_m - avoid_close_minutes
    safe_end_h = close_h + (safe_end_m // 60) if safe_end_m >= 0 else close_h - 1
    safe_end_m = safe_end_m % 60
    safe_end = dtime(safe_end_h, safe_end_m)

    return safe_start <= bar_time <= safe_end


def minimum_holding_period_check(entry_time: pd.Timestamp,
                                   current_time: pd.Timestamp,
                                   min_bars: int = 4,
                                   bar_interval_minutes: int = 15) -> bool:
    """
    Returns True if minimum holding period has elapsed.

    Args:
        entry_time: when position was entered
        current_time: current bar time
        min_bars: minimum number of bars to hold
        bar_interval_minutes: bar size in minutes

    Returns:
        True if enough time has passed, False if too soon to exit
    """
    if not isinstance(entry_time, pd.Timestamp) or not isinstance(current_time, pd.Timestamp):
        return True  # Can't determine, allow

    elapsed_minutes = (current_time - entry_time).total_seconds() / 60
    required_minutes = min_bars * bar_interval_minutes

    return elapsed_minutes >= required_minutes


def apply_all_filters(row, df, timestamp: pd.Timestamp,
                      volume_enabled: bool = True,
                      time_enabled: bool = True) -> bool:
    """
    Applies all entry filters. Returns True if all pass.

    Args:
        row: current bar
        df: full dataframe
        timestamp: current timestamp
        volume_enabled: enable volume filter
        time_enabled: enable time-of-day filter

    Returns:
        True if all enabled filters pass
    """
    if volume_enabled and not volume_filter(row, df):
        return False

    if time_enabled and not time_of_day_filter(timestamp):
        return False

    return True
