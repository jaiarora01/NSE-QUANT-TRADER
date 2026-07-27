"""
Two data paths behind one interface:
  - get_historical_bars(): for backtesting. Uses yfinance by default (free, no
    auth, good enough for daily/hourly bars) so backtests work even before you've
    set up broker credentials. Swap to ShoonyaClient.get_historical for closer-
    to-broker data once you're set up.
  - get_live_quote(): for the live/paper engine. Requires a logged-in
    ShoonyaClient (real quotes need the broker feed).
"""
import logging
import pandas as pd
import yfinance as yf

logger = logging.getLogger("feed")


def get_historical_bars(symbol: str, period: str = "180d", interval: str = "15m") -> pd.DataFrame:
    """
    NSE symbols on Yahoo Finance need a '.NS' suffix. Interval choices are
    yfinance's (e.g. '5m', '15m', '1h', '1d') — intraday intervals only cover
    a recent lookback window per Yahoo's own limits, which is fine for signal
    warm-up but not for multi-year intraday backtests.
    """
    ticker = f"{symbol}.NS"
    df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=True)
    if df.empty:
        logger.warning("No historical data returned for %s", ticker)
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    df = df.rename(columns={"Open": "open", "High": "high", "Low": "low",
                             "Close": "close", "Volume": "volume"})
    # yfinance sometimes returns MultiIndex columns for a single ticker; flatten defensively
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0].lower() if isinstance(c, tuple) else c for c in df.columns]
    return df[["open", "high", "low", "close", "volume"]]


def get_live_quote(shoonya_client, symbol: str) -> dict:
    """Returns the latest quote dict from Shoonya. Caller decides polling frequency."""
    return shoonya_client.get_quote(symbol)
