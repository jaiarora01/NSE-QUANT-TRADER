"""
Thin wrapper over NorenRestApiPy's ShoonyaApiPy for the specific calls this app
needs: login, quotes, historical bars, and order placement. Kept separate from
strategy/risk code so the broker can be swapped later without touching those.

Shoonya's session login requires: user id, password, a TOTP code (generated from
your TOTP secret), vendor code, api secret, and an IMEI/device string. There is
no simpler "API key only" login for this broker.
"""
import logging
import pyotp
import pandas as pd

logger = logging.getLogger("shoonya_client")

try:
    from NorenRestApiPy.NorenApi import NorenApi

    class _Api(NorenApi):
        def __init__(self):
            super().__init__(
                host="https://api.shoonya.com/NorenWClientTP/",
                websocket="wss://api.shoonya.com/NorenWSTP/",
            )
except ImportError:
    _Api = None  # allows the rest of the app (backtest, paper mode) to run without the SDK installed


class ShoonyaClient:
    def __init__(self, credentials):
        if _Api is None:
            raise ImportError(
                "NorenRestApiPy is not installed. Run: pip install NorenRestApiPy"
            )
        self.creds = credentials
        self.api = _Api()
        self._logged_in = False

    def login(self):
        if not self.creds.is_complete():
            raise ValueError(
                "Shoonya credentials incomplete. Fill SHOONYA_USER_ID, SHOONYA_PASSWORD, "
                "SHOONYA_TOTP_SECRET, SHOONYA_VENDOR_CODE, SHOONYA_API_SECRET in .env"
            )
        totp_code = pyotp.TOTP(self.creds.totp_secret).now()
        ret = self.api.login(
            userid=self.creds.user_id,
            password=self.creds.password,
            twoFA=totp_code,
            vendor_code=self.creds.vendor_code,
            api_secret=self.creds.api_secret,
            imei=self.creds.imei,
        )
        if not ret or ret.get("stat") != "Ok":
            raise RuntimeError(f"Shoonya login failed: {ret}")
        self._logged_in = True
        logger.info("Shoonya login successful for user %s", self.creds.user_id)
        return ret

    def _ensure_login(self):
        if not self._logged_in:
            self.login()

    def get_quote(self, symbol: str, exchange: str = "NSE") -> dict:
        self._ensure_login()
        token = self._resolve_token(symbol, exchange)
        return self.api.get_quotes(exchange=exchange, token=token)

    def get_historical(self, symbol: str, exchange: str = "NSE",
                        start_secs: int = None, end_secs: int = None,
                        interval: str = "5") -> pd.DataFrame:
        """interval is minutes as a string, per Shoonya's get_time_price_series."""
        self._ensure_login()
        token = self._resolve_token(symbol, exchange)
        raw = self.api.get_time_price_series(
            exchange=exchange, token=token,
            starttime=start_secs, endtime=end_secs, interval=interval,
        )
        if not raw:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        df = pd.DataFrame(raw)
        df = df.rename(columns={
            "into": "open", "inth": "high", "intl": "low",
            "intc": "close", "intv": "volume", "time": "timestamp",
        })
        df["timestamp"] = pd.to_datetime(df["timestamp"], format="%d-%m-%Y %H:%M:%S", errors="coerce")
        df = df.set_index("timestamp").sort_index()
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        return df[["open", "high", "low", "close", "volume"]]

    def _resolve_token(self, symbol: str, exchange: str) -> str:
        result = self.api.searchscrip(exchange=exchange, searchtext=symbol)
        values = (result or {}).get("values", [])
        for v in values:
            if v.get("tsym", "").upper() in (f"{symbol}-EQ".upper(), symbol.upper()):
                return v["token"]
        if values:
            return values[0]["token"]
        raise ValueError(f"Could not resolve token for {symbol} on {exchange}")

    def place_order(self, symbol: str, qty: int, side: str, order_type: str = "MKT",
                     price: float = 0.0, exchange: str = "NSE", product: str = "I"):
        """
        side: 'B' (buy) or 'S' (sell). product 'I' = intraday (MIS-equivalent).
        This method genuinely places a LIVE order — the caller (order_manager)
        is responsible for only reaching this in live mode after risk checks.
        """
        self._ensure_login()
        return self.api.place_order(
            buy_or_sell=side, product_type=product, exchange=exchange,
            tradingsymbol=f"{symbol}-EQ", quantity=qty, discloseqty=0,
            price_type=order_type, price=price, trigger_price=None,
            retention="DAY", remarks="nse-quant-trader",
        )

    def get_positions(self):
        self._ensure_login()
        return self.api.get_positions()
