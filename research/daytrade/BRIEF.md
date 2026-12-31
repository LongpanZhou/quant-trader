# Day-trade research brief

Question: does any intraday rule on the Nasdaq-100 stocks make money after costs, flat every night?
Losing rules are results too. They get published with the same care as winners.

## Setup

Work in this checkout, from `research/daytrade/`, with `../../data/.venv/bin/python` (call it `$P`).

| File | Use |
|---|---|
| `engine.py` | panel, `Orders`, simulator. Read its docstring for the execution model. |
| `features.py` | causal building blocks (ATR, relative opening volume, VWAP, ...) |
| `strategies/orb-stocks-in-play/strategy.py` | the reference strategy: copy its shape |
| `check.py <slug>` | look-ahead test: must print PASS |
| `evaluate.py <slug>` | writes `strategies/<slug>/result.json` (development period only) |

Panel: 1-minute bars, 2016-01-04 to 2026-10-23, all stocks that were in the index at some point
(point-in-time membership in `panel.member`), plus QQQ, TQQQ and SPY. Trade only `panel.tradable[d]`
stocks or those three ETFs. Bar 0 is 9:30. Half days have 210 bars (`panel.nbars`).

## Rules

1. **Development data only (2016-2023).** `load_panel()` stops there by default. Do not pass a later
   end, do not run `evaluate.py --holdout` or `run.py`, and do not open the data any other way. The lead
   runs the 2024-2026 holdout once, after everything is frozen.
2. **Write the hypothesis first** (in META), with the published source if there is one. Use a real,
   checked URL or none; never invent a citation.
3. **Few variants.** Start from the published parameters. At most 12 variants per strategy, and count every
   one you looked at in `VARIANTS_TRIED`, including the ones you rejected
   and the NEIGHBOURS runs. Choose from a plateau, not a peak.
4. **No look-ahead.** Row d of a daily array is known only after day d closes. Within the day use
   columns up to the signal bar only.
5. **Do not edit shared files** (anything outside your own strategy folders). If you find a bug in the
   engine, stop and report it with a minimal example.
6. Costs are 2 bp per side at the headline. If the rule only works at 0 bp, say so plainly.
7. Signals must stay under about 60 s on the full development panel. The machine has 8 GB of RAM, shared
   with other agents: read one day at a time, never `panel.close[:]`, and run one process at a time.

## Deliverables, per strategy, in `strategies/<slug>/`

* `strategy.py` with META, PARAMS (numbers only), NEIGHBOURS (2-3 parameters, 3 values each including the
  chosen one), VARIANTS_TRIED and `signals(panel, **params)`.
* `result.json` from `evaluate.py`; `check.py` passing.
* `report.md`, one page, plain English: hypothesis, exact rule, development results at 0/2/5 bp, what was
  tried and rejected, why it works or fails (look at `breakdown`, `placebo`, `neighbours`), limits. Take
  every number from result.json. Mark it "development data only"; the site shows the holdout separately.
