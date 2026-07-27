# Paper Trading Session Log — 2026-07-27

> **Historical record of a single paper-trading session. Not a live status page.**
> Nothing described here is currently running. No real money was involved at any point.
> To check whether the engine is actually running now, use `./check_live_status.sh`
> or `pgrep -f run_paper_trading.py` — do not rely on this file.

---

## Session summary

| | |
|---|---|
| Date | 2026-07-27 (Monday) |
| Mode | Paper trading (`run_paper_trading.py`) — no broker connection, `CONFIRM_LIVE` unset |
| Window | 11:20 – 15:14 IST (market close 15:30) |
| Universe | 49 symbols configured, 47 with usable data |
| Poll interval | 60s |
| Cycles completed | 136 |
| Signals logged | 6,392 |
| **Trades executed** | **0** |

Log files (untracked, regenerated per run): `paper_trading_logs/*_20260727_112040.csv`

## Signal breakdown

```
HOLD              5,973
SELL                258
BUY                 161   ← all 161 rejected before execution
Max score         0.458   (BUY threshold is 0.25)
```

An earlier session (10:21) ran only ~26 signals across 22 symbols before dying on a wave
of yfinance connection timeouts, and produced no BUY candidates at all.

---

## ⚠️ Why zero trades: a filter bug, not selectivity

161 signals crossed the BUY threshold and **every single one** was rejected with
`Filters failed`. A 100% rejection rate is not the intended selectivity — it is a
timezone defect in `src/strategy/filters.py`.

`get_historical_bars()` returns a **UTC-indexed** DataFrame. `time_of_day_filter()`
compares `timestamp.time()` against **IST** market hours (`09:15`–`15:30`) without
converting. An NSE session spans `03:45`–`09:45` UTC, so almost no bar can ever land
inside the filter's expected window.

Measured on RELIANCE, 2026-07-27:

```
bar index tz          : UTC
last bar              : 09:45 UTC  ==  15:15 IST
time-filter passes    : 1 of 25 bars today
```

The one bar that does pass (`09:45` UTC) only passes because its UTC clock-time
coincidentally falls in the IST window — and it maps to 15:15 IST, which is
*past square-off*. So the filter admits roughly one bar per day, and it is the
worst possible one.

**Effect:** entry is effectively disabled whenever `time_filter=True`. The engine will
log BUY signals indefinitely and never open a position.

**Not yet fixed** — correcting it changes live trading behaviour and should be
backtested before deployment. Options:

1. Convert to IST inside `time_of_day_filter` (`timestamp.tz_convert("Asia/Kolkata")`),
   guarding for tz-naive input.
2. Normalise bars to IST once in `src/data/feed.py` so all downstream consumers agree.

Option 2 is the more durable fix — the same UTC/IST mismatch will otherwise resurface in
any other time-sensitive logic. Either way, re-run the backtests afterwards: prior
backtest results in this repo were produced under the same buggy filter, so their
trade counts are not trustworthy either.

### Secondary issues observed

- **`TATAMOTORS` and `LTIM` return HTTP 404 from Yahoo** and are silently skipped every
  cycle — 2 of 49 symbols are effectively absent from the universe. Tickers appear to
  have been renamed or delisted upstream; see `src/data/universe.py`.
- **A detached engine cannot be shut down gracefully.** Started via `nohup` from a
  non-interactive shell, the process inherits `SIGINT → SIG_IGN`, so `kill -INT` is
  ignored and the `KeyboardInterrupt` handler that squares off positions and writes the
  daily summary is unreachable. Only SIGTERM stops it, which skips that cleanup. With
  open positions this would leave them untracked. A `signal.signal(signal.SIGTERM, ...)`
  handler in `run_forever()` would close the gap.

---

## What this session does and does not establish

**Does:** the engine runs for hours without crashing, polls on schedule, fetches live
15-minute bars, and writes a complete CSV audit trail.

**Does not:** validate the strategy in any way. Zero trades executed, so there is no
live-market P&L evidence — and the filter bug above means the entry path was never
actually exercised.
