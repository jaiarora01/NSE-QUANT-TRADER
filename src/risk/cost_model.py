"""
Cost breakeven calculator for Shoonya intraday equity trades.

This module answers ONE question: "given statutory + broker charges, what gross
return per trade would just cover costs?" It is a floor, not a target, and it says
NOTHING about whether your strategy will actually clear that floor. Whether a
strategy has real edge can only be judged from its own out-of-sample backtest/
paper-trading results — never assume it from this calculator.

Charge components modeled (intraday equity, as commonly published for discount
brokers incl. Shoonya's zero-brokerage structure — VERIFY current rates on
shoonya.com and nseindia.com before relying on this for real trading, as
statutory rates change via government notification):
  - Brokerage: 0 (Shoonya intraday equity is zero-brokerage)
  - STT (Securities Transaction Tax): ~0.025% on sell side for intraday equity
  - Exchange transaction charges: ~0.00297% (NSE, approx, both sides)
  - SEBI charges: ~0.0001% (both sides)
  - Stamp duty: ~0.003% on buy side (varies by state, buyer-side only)
  - GST: 18% on (brokerage + exchange transaction charges)
  - Slippage: not a statutory cost, but real — you must supply an assumption
"""
from dataclasses import dataclass
import argparse


@dataclass
class CostAssumptions:
    brokerage_pct: float = 0.0          # Shoonya intraday equity: zero brokerage
    stt_sell_pct: float = 0.025
    exchange_txn_pct: float = 0.00297
    sebi_pct: float = 0.0001
    stamp_duty_buy_pct: float = 0.003
    gst_pct_on_brokerage_and_exchange: float = 18.0
    assumed_slippage_pct: float = 0.05  # your own assumption, not a statutory figure


def round_trip_cost_pct(assumptions: CostAssumptions = CostAssumptions()) -> float:
    """
    Total cost of one buy + one sell of equal value, expressed as a percentage
    of trade value (one side). This is what a trade's gross move must exceed
    just to break even, before any profit.
    """
    a = assumptions
    brokerage_total = a.brokerage_pct * 2
    exchange_total = a.exchange_txn_pct * 2
    gst = (brokerage_total + exchange_total) * (a.gst_pct_on_brokerage_and_exchange / 100.0)
    total = (
        brokerage_total
        + a.stt_sell_pct
        + exchange_total
        + a.sebi_pct * 2
        + a.stamp_duty_buy_pct
        + gst
        + a.assumed_slippage_pct * 2  # slippage typically hits both entry and exit
    )
    return total


def breakeven_report(capital_inr: float, avg_trade_value_inr: float,
                      assumptions: CostAssumptions = CostAssumptions()) -> dict:
    cost_pct = round_trip_cost_pct(assumptions)
    cost_inr_per_trade = avg_trade_value_inr * cost_pct / 100.0
    trades_possible = max(1, int(capital_inr // avg_trade_value_inr)) if avg_trade_value_inr else 0

    return {
        "round_trip_cost_pct": round(cost_pct, 4),
        "cost_per_trade_inr": round(cost_inr_per_trade, 2),
        "capital_inr": capital_inr,
        "avg_trade_value_inr": avg_trade_value_inr,
        "note": (
            "This is the minimum gross price move (%) a trade needs just to cover "
            "costs — NOT a profit target and NOT a guarantee your strategy clears it. "
            "Verify current statutory rates before trading; slippage assumption is "
            "yours to calibrate from your own paper-trading fills."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Shoonya intraday cost breakeven calculator")
    parser.add_argument("--capital", type=float, default=25000.0, help="Daily capital in INR")
    parser.add_argument("--avg-trade-value", type=float, default=5000.0,
                         help="Typical value of a single position in INR")
    parser.add_argument("--slippage-pct", type=float, default=0.05,
                         help="Your assumed one-side slippage %% (default 0.05)")
    args = parser.parse_args()

    assumptions = CostAssumptions(assumed_slippage_pct=args.slippage_pct)
    report = breakeven_report(args.capital, args.avg_trade_value, assumptions)

    print("\n--- Shoonya intraday equity: cost breakeven ---")
    for k, v in report.items():
        print(f"{k}: {v}")
    print()
