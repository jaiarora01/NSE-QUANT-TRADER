# NSE Quant Trader

A configurable intraday quant trading app for NSE equities via the **Shoonya (Finvasia)**
API — combines Moving Average, RSI, MACD, and Bollinger Band signals into one weighted
composite score, and can run against historical data (backtest) or a live/paper market
feed with the *same* strategy code.

## ⚠️ Read this before you touch live mode

- This software can place real orders with real money. It is provided as-is, with no
  guarantee of profitability. Past backtest performance does not predict future results.
- **No feature in this app can tell you how much to invest to "guarantee a profit."**
  What it *can* do is tell you your broker/statutory breakeven cost, and show you your
  strategy's own backtested edge (or lack of one) transparently. You decide what to risk.
- Retail algo trading in India carries SEBI/broker compliance obligations (order tagging,
  broker-side algo oversight). Confirm current requirements with Shoonya/SEBI directly —
  this app does not handle regulatory registration for you.
- Every startup defaults to **paper mode**. Live mode requires an explicit
  `--trading live` flag AND `CONFIRM_LIVE=YES` in your `.env`. This is intentional
  friction, not a bug.
- A filesystem kill switch (`KILL_SWITCH` file in the project root) halts all new order
  placement immediately if present — check for it, delete it to resume.
- Shoonya's login flow needs more than an API key: **user id, password, TOTP/2FA,
  vendor code, api secret, and an IMEI/device id.** There's no way around providing all
  of these — the broker's session API requires them.

## Project layout

```
nse-quant-trader/
  config.py                  # all tunables: capital, risk limits, strategy weights
  src/broker/shoonya_client.py   # Shoonya REST/WS wrapper + paper-mode simulator
  src/data/universe.py           # Nifty 50 symbol list (verify before relying on it)
  src/data/feed.py                # unified historical + realtime data interface
  src/strategy/indicators.py      # MA, RSI, MACD, Bollinger Bands
  src/strategy/signal_engine.py   # weighted composite signal
  src/risk/cost_model.py          # Shoonya cost breakeven calculator
  src/risk/risk_manager.py        # position sizing, daily loss limit, kill switch
  src/execution/order_manager.py  # routes orders to paper simulator or live broker
  src/engine/backtest_engine.py   # runs strategy over historical bars
  src/engine/live_engine.py       # runs strategy against live/paper feed, market hours
  app.py                          # CLI entrypoint
  requirements.txt
  .env.example
```

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then fill in your real credentials
```

## Running it

```bash
# Backtest the strategy over the last N days on the Nifty 50 universe
python app.py --mode backtest --days 180

# Paper-trade live (default trading mode — no real orders reach the broker)
python app.py --mode live

# Live-trade for real (requires CONFIRM_LIVE=YES in .env as well)
python app.py --mode live --trading live
```

## Cost breakeven check

```bash
python -m src.risk.cost_model --capital 25000 --avg-trade-value 5000
```

This prints the minimum gross return per trade needed just to cover statutory charges —
not a profit target, a floor.

## Known issues

**Entry is effectively disabled by a timezone bug in the time-of-day filter.**
`src/data/feed.py` returns UTC-indexed bars, but `time_of_day_filter()` in
`src/strategy/filters.py` compares against IST market hours without converting. An NSE
session is `03:45`–`09:45` UTC, so nearly every bar is rejected. In a 136-cycle paper
session on 2026-07-27, all 161 BUY signals were filtered out and zero trades executed.
Not yet fixed — the fix alters trading behaviour and needs a backtest first. See
[PAPER_TRADING_SESSION_2026-07-27.md](PAPER_TRADING_SESSION_2026-07-27.md).

**Backtest results in this repo predate that discovery** and were produced under the same
filter, so their trade counts and P&L figures should be re-derived after the fix.

**`TATAMOTORS` and `LTIM` 404 from Yahoo Finance** and are silently skipped each cycle,
so 2 of the 49 configured symbols never trade. Verify tickers in `src/data/universe.py`.

**A detached engine can't be stopped gracefully.** Launched via `nohup` from a
non-interactive shell, the process inherits `SIGINT → SIG_IGN`; `kill -INT` is ignored and
only SIGTERM stops it — which bypasses the square-off and daily-summary handler. Run it in
the foreground if you have open positions, or add a SIGTERM handler to `run_forever()`.

## Performance claims

Every ₹ figure in this repository's markdown files comes from **historical simulation**,
not realized trading. Costs are modeled; slippage, partial fills, and liquidity
constraints are approximated. No live-market P&L evidence exists for this strategy.
Simulated past performance does not predict future results.
