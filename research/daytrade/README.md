# Day-trade research: Nasdaq-100 stocks, 1-minute bars, flat every night

## Round 1 (paused, not on the site)

Ten intraday rules: eight on the stocks that were in the Nasdaq-100 on each day, two on QQQ. Development 2016-2023; one holdout run on
2024-01-02 to 2026-10-23 after the rules were frozen in git (commit `86c4cd1`).

| Strategy | Verdict | 2016-2023 CAGR / Sharpe | 2024-2026 CAGR / Sharpe | 2024-2026 max drawdown | Breakeven per side, 2016-2023 |
|---|---|---:|---:|---:|---:|
| `noise-area-momentum` | marginal | 3.6% / 0.45 | 2.5% / 0.33 | 14.8% | 2.89 bp |
| `gap-and-go` | fails | -3.7% / -0.94 | -0.5% / -0.08 | 11.2% | none |
| `orb-stocks-in-play` | fails | -2.7% / -0.76 | -3.0% / -0.77 | 10.5% | 1.13 bp |
| `vwap-trend-stocks` | fails | -9.6% / -1.15 | -8.7% / -1.03 | 24.0% | 0.05 bp |
| `vwap-reversion` | fails | -4.4% / -1.06 | -4.5% / -1.06 | 15.9% | 0.52 bp |
| `gap-fade` | fails | -5.9% / -0.87 | -12.2% / -1.48 | 33.6% | none |
| `relative-reversal` | fails | -9.9% / -2.13 | -10.3% / -1.48 | 29.2% | none |
| `capitulation-bounce` | fails | -1.0% / -0.56 | -2.9% / -1.49 | 8.6% | none |
| `first-half-hour-reversal` | fails | -8.6% / -1.20 | -17.8% / -2.03 | 43.0% | 0.27 bp |
| `last-half-hour-momentum` | fails | -9.5% / -1.63 | -9.5% / -2.31 | 25.3% | 0.06 bp |

All at 2 bp per side, no leverage. **None passes.** Nine lose money after costs in both periods. The exception,
`noise-area-momentum` on QQQ, is marginal: it made money at 2 bp in both periods but loses at 5 bp, and with
74 variants tried across the programme its deflated-Sharpe probability is 0.12 against a bar of 0.95.
Holding QQQ made 18.0% a year in 2016-2023 and 21.8% in 2024-2026 (price only), with a deeper drawdown.

These ten are listed in `PAUSED` in `registry.py`. Comment a line out and rerun `export.py` to publish one again.

## Round 2: rules that beat holding QQQ

Target, fixed first (`BRIEF_ROUND2.md`): after 2 bp per side, higher CAGR and Sharpe than QQQ with no deeper
drawdown. Intraday leverage up to 4x was allowed. Three researchers tried 121 more variants (195 in the programme) of index trend
rules, stock selection and market timing. Two rules became strategies, frozen in `20fddbe` before their holdout run.

| | Verdict | 2016-2023 CAGR / Sharpe / max DD | 2024-2026 CAGR / Sharpe / max DD |
|---|---|---:|---:|
| `noise-area-tqqq` | marginal | 27.1% / 1.35 / 24.2% | 6.9% / 0.42 / 33.5% |
| `expiry-morning-reversal` | fails | 1.5% / 0.65 / 2.8% | -0.5% / -0.19 / 4.6% |
| Holding QQQ | | 18.0% / 0.84 / 35.6% | 21.8% / 1.06 / 22.9% |

**None beats QQQ out of sample.** `noise-area-tqqq` did in development, but not in the holdout, and it loses money there at
5 bp. Its 2016-2026 total still beats QQQ, only because that includes the years it was built on. The holdout had
already been used in round 1, so it is a weaker test than fresh data. About half of QQQ's 2016-2023 return came
overnight (8.8% a year overnight, 8.4% in the session, before costs), which a rule that is flat at night gives up.

### QQQ held, plus the rule on top (`overlay.py`)

100% QQQ day and night plus `noise-area-tqqq` at half size, fixed in `4df6550` before its first run. This holds overnight,
so it is no longer pure day trading. Arithmetic on saved daily returns, drawdowns on daily closes.

| | 2016-2023 CAGR / Sharpe / max DD | 2024-2026 CAGR / Sharpe / max DD |
|---|---:|---:|
| QQQ + rule | 33.8% / 1.34 / 26.6% | 26.4% / 1.15 / 23.6% |
| Holding QQQ | 18.0% / 0.84 / 35.6% | 21.4% / 1.04 / 22.9% |

**It misses the target in 2024-2026**: better return and Sharpe, but a slightly deeper drawdown. The gain there is one good
year: 2024 was 23 points ahead of QQQ and 2025 was 9 behind. The rule's 2024-2026 result was known beforehand, so this is
not a clean test. It is a candidate for paper trading, not a finding. Rows can differ by a few tenths of a point from the
tables above, which start each period at the first open and count calendar years.

### The same rule at lower cost (`futures.py`)

The frozen round-1 rule `noise-area-momentum` (no volatility sizing, no 90-day lookback) at 1 bp per side, roughly an upper
bound for micro Nasdaq futures. Fixed in `52c00c0` before its first run. From 2016-12-28, QQQ with dividends, drawdowns on daily closes.
"Core" is the repo's `nasdaq-leveraged-trend`.

| 1 bp per side | 2017-2023 CAGR / Sharpe / max DD | 2024-2026 CAGR / Sharpe / max DD | Beats QQQ in both |
|---|---:|---:|---|
| Holding QQQ | 19.9% / 0.89 / 35.1% | 22.0% / 1.06 / 22.8% | |
| Rule alone, 1x | 10.0% / 1.12 / 10.7% | 6.9% / 0.82 / 9.9% | no |
| Rule alone, 2x | 20.0% / 1.12 / 20.9% | 13.5% / 0.82 / 19.1% | no |
| **QQQ held + rule 1x** | 32.1% / 1.25 / 29.9% | 30.4% / 1.27 / 21.3% | **yes**, also at 0.5 and 2 bp |
| Core alone | 42.0% / 1.16 / 38.4% | 27.5% / 0.81 / 29.4% | no |
| Core + rule 1x | 57.0% / 1.45 / 34.0% | 37.0% / 0.99 / 29.9% | no: Sharpe and drawdown miss in 2024-2026 |

Why to be careful: the rule's and the core's 2024-2026 results were known when this was written; the rule alone has a 2024-2026 Sharpe
of 0.82 over 2.8 years, which is not significant; the core's settings were chosen on these years; at 2 bp the margin over
QQQ in 2024-2026 is thin (Sharpe 1.08 against 1.06). Outside tests on real Nasdaq futures disagree:
[one](https://edgelabtrading.com/blog/zarattini-intraday-momentum-nasdaq/) with a different stop lost 3.1% a year (our estimate) in 2010-2017 and
made 6.1% after; [another](https://github.com/dylbryant28/futures-strategy-research) stayed profitable in 2010-2014 with extra
filters but failed on seven other markets. The data here starts in 2016, so it misses the weak years.

### Round 3: more rules, itemised costs (`multi.py`)

Four published QQQ rules at 1x, fixed in `3d499c3` before the first run. Each fill pays half a one-cent spread, the same again for
slippage, and the SEC and FINRA fees on sales: 1.04 bp per side in 2016, 0.29 bp in 2026, because QQQ's price rose sixfold.

| Rule alone, 2016-2023 | CAGR / Sharpe / max DD | At double costs | Used |
|---|---:|---:|---|
| `noise` (noise-area momentum) | 9.8% / 1.14 / 10.4% | 6.8% | yes |
| `orb` (5-minute opening range) | 2.4% / 0.28 / 21.8% | -0.9% | no |
| `gao` (first half hour into the last) | -3.1% / -0.50 / 28.6% | -6.2% | no |
| `vwap` (VWAP trend, 33 fills a day) | -24.5% / -1.50 / 91.0% | -56.6% | no |

| | 2017-2023 CAGR / Sharpe / max DD | 2024-2026 CAGR / Sharpe / max DD | Beats in both |
|---|---:|---:|---|
| Holding QQQ | 19.9% / 0.89 / 35.1% | 22.0% / 1.06 / 22.8% | |
| **QQQ + rule** | 34.4% / 1.32 / 29.8% | 34.0% / 1.39 / 21.0% | **QQQ** |
| Holding TQQQ (price only) | 36.9% / 0.81 / 81.8% | 40.9% / 0.86 / 58.3% | |
| **TQQQ + rule** | 54.1% / 0.97 / 78.3% | 55.1% / 1.00 / 55.7% | **TQQQ** |
| Trend core | 42.0% / 1.16 / 38.4% | 27.5% / 0.81 / 29.4% | |
| Trend core + rule | 59.8% / 1.50 / 33.9% | 40.8% / 1.06 / 29.2% | neither: drawdown against QQQ, 0.1 points of CAGR against TQQQ |

Both winners also hold at a flat 2 bp per side, and the rule added to QQQ's and TQQQ's return in every year from 2017 to 2026.
Limits: all the winners rest on ONE rule, so this is one finding, not several. The rule's 2024-2026 result has t = 1.9, was
already known, and is -0.1% without its best 10 days. TQQQ + rule at full size is at or beyond usual broker margin (3x funds are
commonly margined at 75%) and still fell 78%, so treat it as arithmetic, not a plan.

### Round 4: looking for a second, different rule (`round4.py`)

Fixed in `3a60f5c` before its first run. Three rules chosen on 2016-2023 by the round-2 timing researcher had never been run on 2024-2026,
so for them it is a clean test. Costs itemised as in round 3.

| Rule alone | 2016-2023 CAGR / Sharpe | 2024-2026 CAGR / Sharpe | QQQ + rule against QQQ, 2024-2026 |
|---|---:|---:|---|
| `late`: follow a 1% day into the close when volatility is high | 3.2% / 0.69 | -1.6% / -0.69 | worse on all three |
| `rebound`: buy the day after -3% | 2.6% / 0.60 | -0.5% / -0.11 | worse on all three |
| `month`: last 4 days, against SPY's month | 4.2% / 0.53 | 3.4% / 0.59 | 26.0% against 22.0%, Sharpe 1.15 against 1.06, but drawdown 28.0% against 22.8% |
| `markets`: noise area on SPY, IWM, DIA, SMH, XLE, GLD, TLT, EEM | -3.5% / -0.86 | not run | |

**No second rule meets the target.** `month` is the nearest: it raised return and Sharpe in both periods and deepened the drawdown in both
(40.5% against 35.1% in 2017-2023); its own 2024-2026 result has t = 1.0. Noise area works on QQQ, and is not a general effect.
The search stops here: 208 variants have been tried, and 2024-2026 is now used up for these rules too.

### Paper trading it (`paper.py`)

`paper.py` trades **QQQ held + rule 1x** with QQQ shares only: the normal position N overnight, 2N after an upward breakout,
none after a downward one. It is never short. Orders go to an Alpaca **paper** account; the address is hard-wired, so it cannot
place live orders. `test_paper.py` replays saved sessions through the same loop and gets the backtest's trades. Real prices and
the practice mode have been tried against Alpaca with the earlier TQQQ version; sending orders has not.

Costs: buys pay the ask, sells get the bid, and commission (none at Alpaca), SEC, FINRA and CAT fees are deducted.
The paper account charges no fees and pays no dividends, so the report takes fees off and compares with QQQ without dividends.

```bash
research/daytrade/paper.command          # asks for the keys; practice, no orders
research/daytrade/paper.command --send   # before 9:31 New York, every trading day
data/.venv/bin/python research/daytrade/paper.py --report
```

How it will be judged, fixed before the first session: after 250 sessions, higher return and Sharpe than QQQ with no deeper
drawdown, and an average cost of at most 1 bp per side with spread and fees. No parameter changes on the way; a change restarts
the count. Stop early if the cost averages over 2 bp after 100 rule fills. A pass is encouraging, not proof: one year is short,
and paper fills ignore our own effect on the price.

The site shows the published rules at `/daytrade`, one page per strategy, and a lab to rerun them.

## Files

| Path | What it is |
|---|---|
| `membership.py`, `ndx_members.csv` | point-in-time index membership, from Wikipedia's dated change log |
| `build_data.py`, `data_quality.json` | downloads and cleans the minute panel into `data/daytrade/` (gitignored, about 6 GB) |
| `engine.py` | orders, simulator, statistics. The docstring is the execution model |
| `features.py` | causal building blocks |
| `check.py` | look-ahead test: reruns a strategy on panels cut mid-session |
| `evaluate.py` | the common evaluation and the verdict rule, fixed before any strategy was run |
| `export.py`, `run.py` | website data, and the lab's backend |
| `test_engine.py` | hand-computed simulator tests |
| `overlay.py`, `futures.py`, `paper.py`, `test_paper.py` | QQQ held plus the TQQQ rule: arithmetic on saved returns; the paper trader for the lower-cost version; its offline tests |
| `strategies/<slug>/` | `strategy.py`, `report.md` (development only), `result_dev.json`, `result.json` (with holdout) |
| `BRIEF.md` | rules the researchers worked under |
| `AUDIT.md`, `AUDIT_STRATEGIES.md` | independent audits, written before the data fixes below |

## Run it

```bash
uv venv --python 3.13 data/.venv
uv pip install --python data/.venv/bin/python -r scripts/requirements-daily.txt numba
P=data/.venv/bin/python
$P research/daytrade/build_data.py                    # download (about 2.5 GB) and build
$P research/daytrade/test_engine.py
$P research/daytrade/check.py noise-area-momentum
$P research/daytrade/evaluate.py noise-area-momentum  # development only
$P research/daytrade/export.py                        # website data
cd web && npm ci && npm run dev                       # http://localhost:3000/daytrade
```

A new strategy is a folder in `strategies/`. The 2024-2026 holdout has now been seen, so for any new
idea it is no longer a clean test: only sessions after 2026-10-23 are.

## What the audits changed

The audits found no simulator error (10,169 random trades matched a second implementation). They did find
data errors, all fixed before the freeze and the holdout run: volume not adjusted for splits, days
rejected using their own close, and prices shown before a stock's first trade. Checking the rebuilt panel
turned up more: sessions where the source flips split convention part-way (CRWD 2026, EXC 2021) and single
bad prints. `capitulation-bounce` did not follow its own written rule and was corrected, which made it worse.

## Limits

* Usable prices cover 82% of 2016-2023 member-days (73% in 2016) and 97% of 2024-2026. Most missing names were
  later acquired or delisted, so the early results lean towards survivors. The size of that bias is unknown.
* A few 10-20% bad prints on 2026-05-26 (CSX, CTSH, EXC, KHC, PYPL) are below the 15% clipping threshold or only partly clipped.
* No halts, short locates, short-sale restriction, market impact or taxes. Cash earns nothing.
* The panel ends 2026-10-23 and is not part of the daily update job.
