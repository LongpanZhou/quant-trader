# Paper trading any strategy

Every folder in `research/strategies/` with a `strategy.py` can be paper traded
on live prices. Each strategy gets its own fake-money account
(`data/paper/<slug>/`, $100,000 to start). No orders go to any broker.

```powershell
python research/paper/paper.py list      # strategies, mode, verification
python research/paper/paper.py check     # compute every target now (no trading)
python research/paper/paper.py run       # trade during market hours; Ctrl+C stops
python research/paper/paper.py run --only ratio-froth,fomc-opex-window
python research/paper/paper.py status    # equity, return, holdings per account
```

`scripts/paper-trade.ps1` wraps the same commands.

## How it trades

Once a minute while the market is open:

1. `live_data.py` appends the minutes that just closed (Yahoo Finance) to
   `data/live/`, a copy of the research data. The frozen research files are
   never changed. Daily files keep their frozen rows and only gain new days.
2. `compute.py` runs each strategy's own `build_weights` -- the same call that
   produced its published curve -- on data through the newest completed minute.
   The forming session is padded flat at the live price, so every completed
   minute is computed on a full-length session, as in research.
3. Each account moves toward that minute's weights at the live price, with the
   research backtester's rules: 2% rebalance band, 1 bp slippage, long-only
   fractions of equity, the rest in cash. Dividends and splits on QQQ, TQQQ and
   BIL are credited on their ex-dates.

Research fills row *i* at bar *i+1*'s open; live fills it at the price a few
seconds after bar *i* closes.

## Checks

| Script | What it proves |
|---|---|
| `calibrate.py` | `compute.py` reproduces each published curve on the frozen data, and records the mode in `registry.json` |
| `verify_live.py` | On the live data, weights equal research up to 2026-10-23, and a run cut at a session's open or mid-session gives the same rows as the full run (no look-ahead) |
| `replay.py` | The live loop, run minute by minute on a past session, ends with the same equity as the research simulator |

Known differences from the published research:

- `dual-speed-regime`: the published curve could not be reproduced from its
  current `strategy.py` (final 1130 vs 172). It still paper trades its current code.
- `family-close-location` has no published curve to compare against.
- The frozen cross-asset files end 2026-09-21, so the published curves carried
  those values forward to 2026-10-23. The live data has the real values, so
  cross-asset strategies differ from research after 2026-09-21.

## Adding a strategy

Create `research/strategies/<slug>/strategy.py` with
`build_weights(ts, opens, closes)` returning an `(n, 3)` array of QQQ/TQQQ/BIL
weights (non-negative, each row summing to at most 1). If it takes the daily
panel instead, add `PAPER_MODE = "daily"`. The next `paper.py run` picks it up
and calibrates it automatically.
