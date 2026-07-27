"""
Stop-loss calculation utilities.

Supports:
1. Fixed percentage stop-loss (e.g., 2% below entry)
2. ATR-based stop-loss (adapts to volatility)
3. Trailing stop-loss (locks in profits)
"""
import pandas as pd
import logging

logger = logging.getLogger("stop_loss")


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Average True Range (ATR) for volatility-based stops.

    ATR measures market volatility - higher ATR = wider stops needed.

    Args:
        df: DataFrame with high, low, close columns
        period: ATR smoothing period (default 14)

    Returns:
        Series with ATR values
    """
    high = df["high"]
    low = df["low"]
    close = df["close"]

    # True Range = max(high-low, abs(high-prev_close), abs(low-prev_close))
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # ATR = EMA of True Range
    atr = tr.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

    return atr.fillna(0)


def calculate_fixed_stop_loss(entry_price: float, stop_pct: float) -> float:
    """
    Calculate fixed percentage stop-loss.

    Args:
        entry_price: Entry price
        stop_pct: Stop-loss percentage (e.g., 2.0 for 2%)

    Returns:
        Stop-loss price

    Example:
        Entry: ₹1,000, Stop: 2%
        Stop price: ₹980
    """
    if entry_price <= 0 or stop_pct <= 0:
        return 0.0

    stop_price = entry_price * (1 - stop_pct / 100.0)
    return round(stop_price, 2)


def calculate_atr_stop_loss(entry_price: float, atr: float,
                            multiplier: float = 2.0) -> float:
    """
    Calculate ATR-based stop-loss (adapts to volatility).

    Args:
        entry_price: Entry price
        atr: Current ATR value
        multiplier: ATR multiplier (default 2.0)

    Returns:
        Stop-loss price

    Example:
        Entry: ₹1,000, ATR: ₹30, Multiplier: 2.0
        Stop price: ₹1,000 - (2 × ₹30) = ₹940

    Benefits:
        - Wider stops in volatile markets (prevents whipsaws)
        - Tighter stops in calm markets (protects capital)
    """
    if entry_price <= 0 or atr <= 0 or multiplier <= 0:
        return 0.0

    stop_price = entry_price - (multiplier * atr)
    return round(stop_price, 2)


def update_trailing_stop(current_stop: float, current_price: float,
                         trail_pct: float) -> float:
    """
    Update trailing stop-loss (moves up with price, never down).

    Args:
        current_stop: Current stop-loss level
        current_price: Current market price
        trail_pct: Trail percentage (e.g., 3.0 for 3%)

    Returns:
        Updated stop-loss price

    Example:
        Current stop: ₹970, Price: ₹1,050, Trail: 3%
        New stop: ₹1,050 × 0.97 = ₹1,018.50 (raised!)

        Then price drops to ₹1,030:
        Stop stays at ₹1,018.50 (doesn't move down)
    """
    if current_price <= 0 or trail_pct <= 0:
        return current_stop

    # Calculate new trailing stop
    new_stop = current_price * (1 - trail_pct / 100.0)

    # Only raise stop, never lower it
    updated_stop = max(current_stop, new_stop)

    return round(updated_stop, 2)


class StopLossManager:
    """
    Manages stop-loss calculation and tracking for positions.
    """

    def __init__(self, config):
        """
        Initialize with risk configuration.

        Args:
            config: RiskConfig object with stop-loss settings
        """
        self.cfg = config
        self.use_stop_loss = config.use_stop_loss
        self.stop_type = config.stop_loss_type
        self.stop_pct = config.stop_loss_pct
        self.atr_multiplier = config.stop_loss_atr_multiplier
        self.use_trailing = config.use_trailing_stop

        logger.info(
            "StopLossManager initialized: enabled=%s, type=%s, "
            "pct=%.2f%%, atr_mult=%.1f, trailing=%s",
            self.use_stop_loss, self.stop_type, self.stop_pct,
            self.atr_multiplier, self.use_trailing
        )

    def calculate_initial_stop(self, entry_price: float,
                               atr: float = None) -> float:
        """
        Calculate initial stop-loss based on configuration.

        Args:
            entry_price: Entry price
            atr: Current ATR (required if stop_type='atr')

        Returns:
            Initial stop-loss price
        """
        if not self.use_stop_loss:
            return 0.0  # No stop-loss

        if self.stop_type == "atr":
            if atr is None or atr <= 0:
                logger.warning(
                    "ATR stop requested but ATR unavailable, falling back to fixed %.1f%%",
                    self.stop_pct
                )
                return calculate_fixed_stop_loss(entry_price, self.stop_pct)

            stop = calculate_atr_stop_loss(entry_price, atr, self.atr_multiplier)
            logger.debug(
                "ATR stop: entry=%.2f, atr=%.2f, mult=%.1f → stop=%.2f",
                entry_price, atr, self.atr_multiplier, stop
            )
            return stop

        else:  # fixed
            stop = calculate_fixed_stop_loss(entry_price, self.stop_pct)
            logger.debug(
                "Fixed stop: entry=%.2f, pct=%.2f%% → stop=%.2f",
                entry_price, self.stop_pct, stop
            )
            return stop

    def update_stop(self, current_stop: float, current_price: float) -> float:
        """
        Update stop-loss (for trailing stops).

        Args:
            current_stop: Current stop level
            current_price: Current market price

        Returns:
            Updated stop-loss price
        """
        if not self.use_stop_loss or not self.use_trailing:
            return current_stop

        updated = update_trailing_stop(current_stop, current_price, self.stop_pct)

        if updated > current_stop:
            logger.debug(
                "Trailing stop raised: %.2f → %.2f (price: %.2f)",
                current_stop, updated, current_price
            )

        return updated

    def is_stop_hit(self, current_price: float, stop_price: float) -> bool:
        """
        Check if stop-loss has been hit.

        Args:
            current_price: Current market price
            stop_price: Stop-loss level

        Returns:
            True if stop hit, False otherwise
        """
        if not self.use_stop_loss or stop_price <= 0:
            return False

        return current_price <= stop_price
