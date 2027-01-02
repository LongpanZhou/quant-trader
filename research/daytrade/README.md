# Day-trade research: QQQ and Nasdaq-100 stocks, 1-minute bars

**Where it stands (2026-12-30).** Rules that hold nothing overnight do not beat holding QQQ. Of ten rules that hold QQQ every night and change the
position during the session, four beat it in both 2017-2023 and 2024-2026 under the full fill model: `relvol`, `pair`, `noise` and `blend`. `pair`
(round 7) holds up best under stress, with hindsight in its choice. 606 variants were tried, nothing has traded, and only sessions after
2026-10-23 are a clean test. The rounds below are in the order they were done; later ones correct earlier ones.

**Archived on 2027-01-01.** `relvol`, `pair` and `noise` stay under observation. The six rules that did not beat QQQ in both periods are
archived, and so is `blend`: luck gives its 2024-2026 lead 93% of the time and a flat 2 bp per side removes it. Archived pages stay.
The reasons are in `web/lib/daytrade-screen.json`.

## Round 1 (paused, not on the site)

Ten intraday rules: eight on the stocks that were in the Nasdaq-100 on each day, two on QQQ. Development 2016-2023; one holdout run on
2024-01-02 to 2026-10-23 after the rules were frozen in git (commit `4f39b32`).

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
rules, stock selection and market timing. Two rules became strategies, frozen in `3279dc0` before their holdout run.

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

100% QQQ day and night plus `noise-area-tqqq` at half size, fixed in `aa93fb4` before its first run. This holds overnight,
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
bound for micro Nasdaq futures. Fixed in `59ba9f0` before its first run. From 2016-12-28, QQQ with dividends, drawdowns on daily closes.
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

Four published QQQ rules at 1x, fixed in `10ab905` before the first run. Each fill pays half a one-cent spread, the same again for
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

Fixed in `0a6c515` before its first run. Three rules chosen on 2016-2023 by the round-2 timing researcher had never been run on 2024-2026,
so for them it is a clean test. Costs itemised as in round 3.

| Rule alone | 2016-2023 CAGR / Sharpe | 2024-2026 CAGR / Sharpe | QQQ + rule against QQQ, 2024-2026 |
|---|---:|---:|---|
| `late`: follow a 1% day into the close when volatility is high | 3.2% / 0.69 | -1.6% / -0.69 | worse on all three |
| `rebound`: buy the day after -3% | 2.6% / 0.60 | -0.5% / -0.11 | worse on all three |
| `month`: last 4 days, against SPY's month | 4.2% / 0.53 | 3.4% / 0.59 | 26.0% against 22.0%, Sharpe 1.15 against 1.06, but drawdown 28.0% against 22.8% |
| `markets`: noise area on SPY, IWM, DIA, SMH, XLE, GLD, TLT, EEM | -3.5% / -0.86 | not run | |

**No second rule meets the target.** `month` is the nearest: it raised return and Sharpe in both periods and deepened the drawdown in both
(40.5% against 35.1% in 2017-2023); its own 2024-2026 result has t = 1.0. Noise area works on QQQ, and is not a general effect.
2024-2026 is now used up for these rules too.

### Round 5: own the index at night, day-trade the session (`round5.py`)

Researched like the main library: one mechanism per family, tuned on 2016-2023 only (`families.py`, `families_switch.py`), the middle of a
good area fixed in `8339c89`, then one run on 2024-2026. The finding behind the shape: in 2016-2023 TQQQ made 11.7% a year
from open to close before costs (2.7% at one cent a share per order) and 35.6% held day and night (`tqqq.py`; an earlier version said -5.9% and 38.7%,
which was after costs, from 9:31 and without the first 100 days), so a book that is flat every night starts far behind. Here the index is held every night and the
rule sets the session: 0 or 2 times QQQ, or 0 or 1 times TQQQ (no borrowing).

| CAGR / Sharpe / max drawdown | 2017-2023 | 2024-2026 | Beats the index in both |
|---|---:|---:|---|
| QQQ | 19.4% / 0.87 / 35.6% | 21.4% / 1.04 / 22.9% | |
| QQQ, `drive` | 25.7% / 1.08 / 25.6% | 37.4% / 1.48 / 19.9% | **yes** |
| QQQ, `blend` of five | 31.6% / 1.31 / 23.0% | 24.2% / 1.11 / 18.7% | **yes** |
| QQQ, `vwap` | 29.9% / 1.18 / 27.0% | 6.9% / 0.40 / 27.7% | no |
| QQQ, `late` | 23.4% / 0.94 / 25.4% | 18.6% / 0.90 / 22.8% | no |
| QQQ, `upvolume` | 35.8% / 1.17 / 30.5% | 21.1% / 0.81 / 29.1% | no |
| TQQQ | 38.2% / 0.82 / 81.8% | 40.9% / 0.86 / 58.3% | |
| TQQQ, `drive` | 47.7% / 1.03 / 63.5% | 63.8% / 1.25 / 50.1% | **yes** |
| TQQQ, `blend` | 56.6% / 1.14 / 62.7% | 41.8% / 0.97 / 48.7% | **yes** |

`vwap`, `late` and `upvolume` miss around TQQQ as well.

These are the first results, before the order-fill model; `realistic.py` below is the one to quote.

What speaks for `drive` (`round5_checks.py`): its signals dealt to random days match its Sharpe around QQQ 2.2% of the time in 2017-2023
and 6.5% in 2024-2026 (TQQQ: 1.8% and 4.4%); 20 of the 24 neighbouring settings have a higher Sharpe than QQQ in 2024-2026, 9 meet all three
conditions in both periods; correlation with noise area is 0.34; it survives double itemised costs (still under 1 bp per side)
and fills a minute later in 2024-2026. The random-day figures for 2017-2023 are in-sample, the one for 2024-2026 is before allowing for four new
rules (about 26% after a Bonferroni correction), and the 24 neighbours overlap, so they are not 24 confirmations.
What speaks against it: t of the return it added is only 0.77 and 1.37; without its ten best days it added nothing in 2024-2026; around
TQQQ it trails in 2017, 2019, 2020, 2021 and 2023 and wins through 2018 and 2022; at double costs in 2017-2023 around TQQQ its CAGR
falls below TQQQ's. One of four new rules passing is not far from what luck gives (random days beat QQQ in 2024-2026 19% of the time).
The main library's `family-intraday-microstructure-day` uses the same idea and was already known to be up in 2024-2026, so the period
was not completely unseen. The blend's own margin over QQQ in 2024-2026 is small (added t 0.50).

### Round 6: published mechanisms (`families6.py`, `round6.py`)

Ten mechanisms, 59 cells on 2016-2023. A cell went forward if it beat QQQ and the median Sharpe of the cells next to it did too: three did,
fixed in `bf29a42` before one run on 2024-2026. Gap trading, turn of the month, CPI days, market breadth, VIX level, VIX term structure, morning
volatility and yesterday's range did not go forward.

### Round 7: eight more mechanisms, two mixes (`families7.py`, `round7.py`)

Scored with the full fill model from the start. Recent-session trend, Treasuries' first minutes, small caps against QQQ, volatility management,
option-expiry weeks, moving averages, same half hour on earlier days and order flow: 41 cells, none beat QQQ on 2016-2023. Two readings turned
round after seeing that (12 cells): none either. Two equal-weight mixes, fixed in `e803e27` before the 2024-2026 run:

| CAGR / Sharpe / max drawdown | 2017-2023 | 2024-2026 | Beats QQQ in both |
|---|---:|---:|---|
| `pair`: noise area and opening volume | 28.1% / 1.15 / 30.7% | 38.1% / 1.50 / 19.0% | **yes** |
| `trio`: plus Treasuries rising in the first hour | 28.2% / 1.15 / 32.7% | 29.3% / 1.30 / 23.7% | no: drawdown |

`pair` is the sturdiest result so far. It still beats QQQ in both periods at 3 bp per side, at $1 million, in the worst of ten draws of late and lost
orders, after tax, and with volume readings up to 50% off. Its added return has t = 2.3 and 2.5. Against it: both halves were known to do well
in 2024-2026 before they were put together, so this is hindsight, not a test. Only sessions after 2026-10-23 can confirm it. Around TQQQ without
borrowing: 53.5% / 1.00 / 78.0%, then 70.9% / 1.22 / 47.4%, better than TQQQ in both, with t of only 0.84 and 1.58.
A second version written from the rule text alone, from the raw minute file and with none of this code, gives 24.9% / 1.04 / 31.9% and
34.0% / 1.37 / 19.2% at a flat 2 bp per side, against 25.0% / 1.05 / 31.8% and 33.0% / 1.33 / 19.2% here.
`paper.py --rule pair` trades it; `test_paper.py` gets the backtest's positions.

### The realistic assessment (`fills.py`, `realistic.py`, `records.py`)

QQQ held plus the rule, $100,000. Orders arrive 10 seconds late, take at most 5% of the volume and move the price by the square-root law.
Half-spread and slippage are half a cent each and widen with the last five minutes' price range. Nothing fills during a halt (the data shows
the four of March 2020), stock is capped at 4x the account, 1 order in 50 is a minute late and 1 in 200 is lost; those odds are guesses.
Assumptions were committed in `0f2e025` before the run. CAGR / Sharpe / max drawdown:

| | 2017-2023 | 2024-2026 | Beats QQQ in both |
|---|---:|---:|---|
| QQQ | 19.4% / 0.87 / 35.6% | 21.4% / 1.04 / 22.9% | |
| `relvol` opening volume | 24.7% / 1.01 / 35.5% | 45.2% / 1.61 / 20.9% | **yes** |
| `noise` noise area | 29.0% / 1.15 / 30.6% | 31.0% / 1.29 / 21.7% | **yes** |
| `blend` of five | 27.4% / 1.17 / 25.9% | 23.1% / 1.07 / 18.8% | **yes** |
| `drive` opening drive | 17.7% / 0.80 / 31.1% | 32.8% / 1.33 / 20.5% | no: 2017-2023 |
| `semis` chip lead | 18.7% / 0.80 / 34.6% | 26.5% / 1.22 / 21.0% | no: 2017-2023 |
| `vwap`, `late`, `upvolume`, `fomc` | | | no: 2024-2026 |

* `drive` and `semis` passed with a one-cent spread that never widens (22.4% / 0.97 and 25.1% / 1.01 in 2017-2023). They trade just after the open,
  where the model widens it most. The widening is an assumption: `quotes.py` can replace it with the real bid and ask of every past trade.
* `relvol` meets the drawdown condition by 0.1 points in 2017-2023 and misses it in the worst of ten draws of delayed and lost orders (37.4%).
  In 2024-2026 its added return has t = 2.62. A bootstrap puts the chance of a Sharpe no better than QQQ's at 0.8% there (about 6% for the seven
  new rules run on that period) and 23% in 2017-2023, where it added nothing without its ten best days.
* `blend`: the same chance is 51% in 2024-2026, so its lead there is not evidence of anything.
* Taxes: at 37% a year against QQQ sold once at 20%, 2017-2023 after tax is 16.8% for QQQ, 15.7% `relvol`, 18.4% `noise`, 17.5% `blend`;
  2024-2026 is 17.6%, 28.5%, 19.5%, 14.5%. In a tax-free account this does not apply.
* Buying power: a broker that lends only 2x changes no result by more than 0.2 points.
* TQQQ (`tqqq.py`, same model, no borrowing, fixed in `0080e7d` before the run). `noise` and `relvol` only step aside there. TQQQ itself:
  38.2% / 0.82 / 81.8%, then 40.9% / 0.86 / 58.3%. **`relvol` beats it in both periods: 48.5% / 0.95 / 73.3%, then 79.7% / 1.29 / 48.9%**, though the
  return it adds has t of only 0.25 and 1.53. The others fail on 2017-2023 and were not run further: `noise` 49.9% / 0.94 / 82.9% (drawdown),
  `blend` 34.1% / 0.83 / 65.1%, `semis` 17.8% / 0.58, `drive` 15.9% / 0.55. This replaces round 5's TQQQ wins for `drive` and `blend`.
* Not in the data: the real past bid and ask, order-book depth, and how often this broker rejects orders. Only `quotes.py` and paper trading can tell.

An independent review recomputed the round-5 returns within 0.1 points of CAGR and found no look-ahead. It found seven bugs in `paper.py`, since fixed.

### Paper trading it (`paper.py`)

`paper.py` trades **QQQ held + rule 1x** with QQQ shares only: the normal position N overnight, 2N after an upward breakout,
none after a downward one. It is never short. Orders go to an Alpaca **paper** account; the address is hard-wired, so it cannot
place live orders. `test_paper.py` replays saved sessions through the same loop and gets the backtest's trades. Real prices and
the practice mode have been tried against Alpaca with the earlier TQQQ version; sending orders has not.

Costs: buys pay the ask, sells get the bid, and commission (none at Alpaca), SEC, FINRA and CAT fees are deducted.
The paper account charges no fees and pays no dividends, so the report takes fees off and compares with QQQ without dividends.

```bash
research/daytrade/paper.command          # practice, no orders; asks for the keys once, then keeps them in the Mac's Keychain
research/daytrade/paper.command --send   # before 9:31 New York, every trading day
research/daytrade/paper.command --rule relvol --send  # opening volume (round 6), in a second paper account
research/daytrade/paper.command --rule pair --send    # half of each (round 7), in a third
research/daytrade/paper.command --rule drive --send   # the opening drive (round 5), in a fourth
data/.venv/bin/python research/daytrade/paper.py --report
```

How it will be judged, fixed before the first session: after 250 sessions, higher return and Sharpe than QQQ with no deeper
drawdown, and an average cost of at most 1 bp per side with spread and fees. No parameter changes on the way; a change restarts
the count. Stop early if the cost averages over 2 bp after 100 rule fills. A pass is encouraging, not proof: one year is short,
and paper fills ignore our own effect on the price.

`--rule drive` sells QQQ at 9:31, decides once at 9:45 (2N or nothing) and is back at N a minute before the close. `--rule relvol`
stays at N until 10:01, then holds 2N, N or nothing. Both are judged by the same conditions on their own logs, except that `drive` stops at
an average cost of 1.5 bp per side, because it no longer beats QQQ at 2 (and it does not pass the realistic assessment). `--rule pair` is judged like `noise`. None of these has run
against Alpaca yet. `relvol` and half of `pair` decide at 10:01, on the
whole market's volume.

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
| `export.py`, `run.py`, `run_switch.py` | website data, and the lab's backend: `run_switch.py` for the ten rules that hold QQQ overnight (`test_run_switch.py`) |
| `test_engine.py` | hand-computed simulator tests |
| `overlay.py`, `futures.py`, `paper.py`, `test_paper.py` | QQQ held plus the TQQQ rule: arithmetic on saved returns; the paper trader for the lower-cost version; its offline tests |
| `strategies/<slug>/` | `strategy.py`, `report.md` (development only), `result_dev.json`, `result.json` (with holdout) |
| `test_text.py`, `stress/` | figures typed on the pages against the results; saved by `late_orders.py`, `relvol_noise.py`, `tqqq.py` |
| `BRIEF.md` | rules the researchers worked under |
| `AUDIT.md`, `AUDIT_STRATEGIES.md` | independent audits, written before the data fixes below |

## Run it

```bash
uv venv --python 3.13 data/.venv
uv pip install --python data/.venv/bin/python -r scripts/requirements-daily.txt -r scripts/requirements-daytrade.txt
P=data/.venv/bin/python
$P research/daytrade/build_data.py                    # download (about 2.5 GB) and build
$P research/daytrade/test_engine.py
$P research/daytrade/check.py noise-area-momentum
$P research/daytrade/evaluate.py noise-area-momentum  # development only
$P research/daytrade/export.py                        # website data
cd web && bun install && bun run dev                       # http://localhost:3000/daytrade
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
* Luck (`luck.py`, White's reality check over the ten session switches): the chance that the best of ten worthless rules adds this much is
  4.7% for relvol, 6.6% for pair, 27.8% for noise and 92.6% for blend in 2024-2026; in 2017-2023, where rules were tuned, 63.9%, 5.6%, 1.8% and 8.0%. No rule is
  convincing in both periods. It does not correct for the other variants tried. New sessions need patience: at its 2024-2026 pace relvol
  needs about a year to stand out from noise, at its 2017-2023 pace far longer.
* Volume errors (`relvol_noise.py`): relvol with readings 10% off gives 23.6% / 0.97 / 37.7% and 40.9% / 1.49 / 20.8% (CAGR / Sharpe / drawdown),
  so it misses the drawdown condition in 2017-2023. Without the volume filter it is 23.2% / 0.89 / 39.2% and 39.0% / 1.36 / 18.3%. The free live
  feed (IEX) sees 2-3% of the volume, so `paper.py` does not use it for this: whole-market volume is free after 15 minutes, and it decides at 10:01.
* Speed (`late_orders.py`): deciding on exact volume at 10:01, `relvol` gives 26.4% / 1.07 / 32.8% and 40.7% / 1.51 / 16.2%, `pair` 28.9% / 1.18 / 30.3% and
  36.3% / 1.45 / 17.9%. With every order up to 30 minutes late, `pair`, `noise` and `relvol` still beat QQQ in both periods.
  `relvol` decided at 11:30 still does (24.6% and 41.4% a year), at 12:30 no longer, so `paper.py` makes up a missed decision until 11:30. Missing a random 10% of
  sessions costs about one to three points a year.
* Missed close (`late_orders.py`): the return to 1x skipped on a random 10% of sessions and made up at the next open. The median result hardly moves
  (`pair` 28.3% / 38.2% a year), but in the unluckiest 5% of draws `relvol` misses the drawdown condition in both periods (38.2%, 24.4%); `pair` keeps it
  (33.3%, 20.6%). The worst single night adds -7.0% for `relvol`, -5.7% for `noise`, -3.5% for `pair`. Each figure is its own 5% tail, not one draw.
  These are checks of the published rules; nothing was picked from them.
* A first look at unseen days (Yahoo 1-minute bars, 2026-12-03 to 12-30, 19 sessions, not on the site): every rule stayed inside its chance
  range. Yahoo's minute volume has errors of up to 80% of a day's volume, so the volume rules cannot be judged on it.
* The panel ends 2026-10-23 and is not part of the daily update job. The ten session switches are: `scripts/daily_update.py` has a
  `daytrade` step that downloads SMH minutes and runs `live.py`, which adds each new session to `web/public/data/daytrade/switch.json`.
  - `switch_base.json` is the frozen record (written by `records.py`); every run rebuilds the site's file from it, so a missed day repairs itself.
  - `live_check.json` holds the last 60 research sessions. The live minutes must reproduce them first, or nothing is written.
  - Incomplete sessions stop the update. A failure is a warning in the daily job and never blocks the main site.
  - New sessions use the full fill model without its random late and lost orders. They are simulated, not real fills.
  - By hand: `update.command` (uses the Alpaca paper keys saved in the Keychain, `scripts/alpaca_keys.sh`). Checks: `test_live.py`.
  - The Fed calendar in `families6.py` runs to the end of 2027 and must then be extended.
