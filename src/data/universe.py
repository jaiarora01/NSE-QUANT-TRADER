"""
Nifty 50 constituent list for auto-scanning.

IMPORTANT: index constituents change periodically (quarterly reconstitution).
This list is a snapshot and WILL go stale. Before relying on it, verify against
the current official list at https://www.nseindia.com/market-data/live-equity-market
(Indices > NIFTY 50 > Constituents) and update NIFTY_50 below.
"""

NIFTY_50 = [
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BEL", "BHARTIARTL",
    "CIPLA", "COALINDIA", "DRREDDY", "EICHERMOT", "GRASIM",
    "HCLTECH", "HDFCBANK", "HDFCLIFE", "HEROMOTOCO", "HINDALCO",
    "HINDUNILVR", "ICICIBANK", "ITC", "INDUSINDBK", "INFY",
    "JSWSTEEL", "KOTAKBANK", "LT", "M&M", "MARUTI",
    "NTPC", "NESTLEIND", "ONGC", "POWERGRID", "RELIANCE",
    "SBILIFE", "SHRIRAMFIN", "SBIN", "SUNPHARMA", "TCS",
    "TATACONSUM", "TATAMOTORS", "TATASTEEL", "TECHM", "TITAN",
    "TRENT", "ULTRACEMCO", "WIPRO", "ADANIPORTS", "LTIM",
]

# de-dup while preserving order (in case of manual edit slip-ups)
NIFTY_50 = list(dict.fromkeys(NIFTY_50))


def get_universe() -> list:
    """Returns the tradable symbol list. Extend here if you add sector filters,
    liquidity filters, or a fixed custom watchlist instead."""
    return NIFTY_50
