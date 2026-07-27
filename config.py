"""
Central configuration. Everything tunable lives here, loaded from .env.
No secrets are hardcoded; nothing here places an order by itself.
"""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


def _f(name: str, default: float) -> float:
    val = os.getenv(name)
    return float(val) if val not in (None, "") else default


def _i(name: str, default: int) -> int:
    val = os.getenv(name)
    return int(val) if val not in (None, "") else default


@dataclass
class ShoonyaCredentials:
    user_id: str = os.getenv("SHOONYA_USER_ID", "")
    password: str = os.getenv("SHOONYA_PASSWORD", "")
    totp_secret: str = os.getenv("SHOONYA_TOTP_SECRET", "")
    vendor_code: str = os.getenv("SHOONYA_VENDOR_CODE", "")
    api_secret: str = os.getenv("SHOONYA_API_SECRET", "")
    imei: str = os.getenv("SHOONYA_IMEI", "abc1234")

    def is_complete(self) -> bool:
        return all([self.user_id, self.password, self.totp_secret,
                    self.vendor_code, self.api_secret])


@dataclass
class RiskConfig:
    daily_capital_inr: float = _f("DAILY_CAPITAL_INR", 25000.0)
    max_daily_loss_pct: float = _f("MAX_DAILY_LOSS_PCT", 2.0)
    risk_per_trade_pct: float = _f("RISK_PER_TRADE_PCT", 0.5)
    max_concurrent_positions: int = _i("MAX_CONCURRENT_POSITIONS", 3)

    # Stop-loss configuration
    use_stop_loss: bool = os.getenv("USE_STOP_LOSS", "YES").strip().upper() == "YES"
    stop_loss_type: str = os.getenv("STOP_LOSS_TYPE", "atr")  # "fixed" or "atr"
    stop_loss_pct: float = _f("STOP_LOSS_PCT", 2.0)  # For fixed stop-loss
    stop_loss_atr_multiplier: float = _f("STOP_LOSS_ATR_MULTIPLIER", 2.0)  # For ATR-based
    use_trailing_stop: bool = os.getenv("USE_TRAILING_STOP", "NO").strip().upper() == "YES"

    @property
    def max_daily_loss_inr(self) -> float:
        return self.daily_capital_inr * self.max_daily_loss_pct / 100.0

    @property
    def risk_per_trade_inr(self) -> float:
        return self.daily_capital_inr * self.risk_per_trade_pct / 100.0


@dataclass
class StrategyWeights:
    ma_crossover: float = _f("WEIGHT_MA_CROSSOVER", 0.25)
    rsi: float = _f("WEIGHT_RSI", 0.25)
    macd: float = _f("WEIGHT_MACD", 0.25)
    bollinger: float = _f("WEIGHT_BOLLINGER", 0.25)

    def normalized(self) -> dict:
        total = self.ma_crossover + self.rsi + self.macd + self.bollinger
        if total <= 0:
            raise ValueError("Strategy weights must sum to a positive number")
        return {
            "ma_crossover": self.ma_crossover / total,
            "rsi": self.rsi / total,
            "macd": self.macd / total,
            "bollinger": self.bollinger / total,
        }


@dataclass
class AppConfig:
    credentials: ShoonyaCredentials = field(default_factory=ShoonyaCredentials)
    risk: RiskConfig = field(default_factory=RiskConfig)
    weights: StrategyWeights = field(default_factory=StrategyWeights)
    confirm_live: bool = os.getenv("CONFIRM_LIVE", "NO").strip().upper() == "YES"
    kill_switch_path: str = "KILL_SWITCH"

    # Intraday-only settings
    square_off_time: str = "15:15"   # force-exit all positions by this IST time
    market_open: str = "09:15"
    market_close: str = "15:30"


CONFIG = AppConfig()
