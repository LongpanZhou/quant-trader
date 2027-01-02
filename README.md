# quant-trader

A research library and paper-trading system for leveraged Nasdaq strategies.

**Live site:** https://longpanzhou.github.io/quant-trader/ (updated after every US
trading day; see [docs/deploy.md](docs/deploy.md)).

- **Research library** (Python): 46 strategies, each with its own code, report,
  provenance and backtest curve.
- **Paper-trading engine** (Rust): runs strategies from TOML configs against
  Alpaca's *paper* endpoint only.
- **Day-trade research** (Python): rules on 1-minute bars, tested with delays, spreads, fees and halts. Twelve that
  hold nothing overnight did not beat QQQ out of sample. Of ten that hold QQQ overnight and change the position
  during the day, four beat it in both test periods, with weak evidence; see
  [research/daytrade](research/daytrade/README.md).
- **Research portal** (Next.js): compare, inspect and rerun every strategy.

Research strategies trade only **QQQ**, **TQQQ** (3x daily Nasdaq-100) and
**BIL** (T-bills). Other series, such as VIX or sector ETFs, are used as
signals only. One extra bot strategy, `sp500-2x-trend`, trades SPY, SSO and SHY.

> This is research and paper trading, not investment advice.

---

## At a glance

| | |
|---|---:|
| Research strategies | **46** |
| Curves on the compare page (46 strategies + TQQQ + QQQ) | **48** |
| Default comparison window | **2016-10-07 → newest session** (2026-12-21 for the figures below) |
| Strategies above TQQQ on that window (TQQQ: 35.04% CAGR) | **19** |
| Strategies above QQQ on that window (QQQ: 19.43% CAGR) | **34** |

### Top strategies on the default window

Daily close, 1 bp cost, 2016-10-07 → 2026-12-21. The site recomputes these every
trading day, so they will drift from this snapshot. † = 2024-2026 holdout is
in-sample (see [Holdout status](#holdout-status)).

| Strategy | CAGR | Max DD | Sharpe |
|---|---:|---:|---:|
| `ratio-froth` † | **64.99%** | 36.65% | 1.44 |
| `family-regime-switch` † ⚠️ | 64.36% | **31.22%** | **1.57** |
| `vol-scaled-crash-stop` † | 54.39% | 38.71% | 1.33 |
| `family-session-timing` | 50.48% | 41.45% | 1.22 |
| `fomc-opex-window` | 50.33% | 37.30% | 1.21 |
| `family-hurst-persistence` | 46.77% | 56.25% | 1.08 |
| `family-short-reversal` | 45.78% | 66.46% | 0.92 |
| `fast-trend-vol` | 45.07% | 45.71% | 1.06 |
| `family-change-point` | 44.71% | 54.10% | 1.12 |

> ⚠️ **`family-regime-switch` depends on the period tested.** It has the best
> Sharpe and drawdown here, but it lagged `ratio-froth` in 2024-2026 (38.70% vs
> 65.40% in the published record, both in-sample) and in 2026 to the research
> freeze (0.79% vs 29.83%). Treat it as a research overlay, not a live edge.

### Under observation and archived

On 2027-01-01 every strategy was compared with holding QQQ by Sharpe ratio after the
T-bill return: 2016-2023, from 2024, before 2016 (where the rebuilt data is close enough),
at 5 bp costs, and without its best year, plus a small price-shift test. Failing two or
more checks archives a strategy: 34 did, and `ratio-pairs` and `dual-speed-regime` were
archived on review. The rules that need only daily prices were then run unchanged in ten foreign
stock markets; `ratio-froth`, `family-regime-switch`, `family-short-reversal` and
`nasdaq-leveraged-trend` did not beat the local index and were archived too.
**6 stay under observation, 40 are archived.** None is proven to beat QQQ
(`research/foundations/RESULTS.md`). Archived pages, code and daily curves stay.
The result and the reason for each one are in `research/strategies/SCREEN.json`, which the
exporters read.

### Holdout status

2024-2026 was meant as a one-shot holdout, but the strategies' own reports show
that these parameters were chosen on windows that include it, so their 2024-2026
results are **in-sample**, not out-of-sample evidence:

| Strategy | What was tuned on data including 2024-2026 |
|---|---|
| `ratio-froth` | the 200-day / 0.18 froth overlay (35-point grid scored on 2017-2026 and 2021-2026) and the base rule (165-day SMA, 20-day arm, +1% buffer, 4% stop) |
| `vol-scaled-crash-stop` | `ATR_MULT = 0.70` and the 2.5% floor / 4% cap (0.45-0.95x ATR sweep on 2017-2026) |
| `nasdaq-leveraged-trend` | the 165-day SMA and 40% volatility target (5-year sweep ending 2026-10) |
| `vol-term-structure` | inherits the 165-day trend length from that sweep (partly in-sample) |
| `family-regime-switch` | built to beat `ratio-froth` on the full window, holdout included, and the best cell of a 3x3 grid; also inherits `ratio-froth`'s parameters |
| `family-intraday-microstructure-day` | kept as a winner because its full-window result passes, which its own report says depends on 2024-2026 |
| `ml-classifier` | not tuned on it, but until 2026-12 its monthly refits stopped at 2023-12, so 2024-2026 used a frozen model; now refit monthly through the newest session |

The other strategies' settings were not chosen on 2024-2026 as far as their reports
show, but the results of those years were used to pick family winners, to drop weak
strategies and to build `family-regime-switch`. The best ones therefore look better
than they should. For every strategy, the
sessions after the 2026-10-23 research freeze are genuinely out-of-sample: no
code or parameter was chosen with them.

---

## Quick start

**Rust engine**

```bash
cargo build --release
cargo test
cargo run -- --help
```

**Website**: open http://localhost:3000

```bash
cd web
bun install
bun run dev                    # development
bun run build && bun run start # production
```

**Research checks** (needs Python with `numpy`)

```bash
python research/strategies/final_check.py         # curves, catalog and metrics agree
python research/strategies/check_all_holdouts.py  # the 34 holdouts partition cleanly and match their curves
```

---

## Website

A dark research portal built with Next.js and Recharts.

| Page | Route | What it shows |
|---|---|---|
| Home | `/` | Library counts and 46 long-term system cards |
| Long-term | `/compare` | One growth chart with all 48 curves, date pickers, log/linear toggle, family and above-TQQQ/QQQ filters, and market-event bands |
| Library | `/strategies` | A card per long-term system with CAGR, max drawdown and Sharpe for the selected range, plus a [Methodology](#methodology) section |
| System page | `/strategies/<slug>` | Research brief, provenance, metrics, a custom-range chart, the audit, the full report and the code. Old `/research/...` links redirect here. |
| Backtest lab | `/lab` | Rerun any research strategy's Python code with your own dates and parameters |
| Day trading | `/daytrade` | The same chart, map and table as the long-term page for ten day-trading systems, updated daily, with a page each; `/daytrade/method` for both test periods, the sessions since, how they were tested and the rules that lost, `/daytrade/lab` to rerun them |
| Inversion test | `/inverse` | Every strategy's signal flipped on the default window, to see which weak strategies improve and which strong ones lose their edge |

Every chart opens on 2016-10-07 → the newest session (read from
`web/public/data/manifest.json`), and the date pickers reach back to 1999-03-10.

### Screenshots

| | |
|---|---|
| **Home** <br><img src="docs/screenshots/home.png" alt="Home: strategy library" width="440"> | **All strategies** <br><img src="docs/screenshots/compare.png" alt="One normalized growth chart with filters and market-event bands" width="440"> |
| **Strategy library** <br><img src="docs/screenshots/research.png" alt="Strategy cards with CAGR, drawdown and Sharpe" width="440"> | **Regime-switch page** <br><img src="docs/screenshots/regime-switch.png" alt="Regime-switch detail page with the period-dependence caveat" width="440"> |
| **Backtest lab** <br><img src="docs/screenshots/lab.png" alt="Strategy selector, dates, Python parameters and equity curve" width="440"> | **Inversion test** <br><img src="docs/screenshots/inverse.png" alt="Below-TQQQ strategies, inverted" width="440"> |

---

## Repository layout

```
src/                    Rust paper-trading engine and backtester
web/                    Next.js research portal
research/
  strategies/           one folder per strategy, plus the shared harness, curves, holdouts and audits
                        (strategies the Rust bot can trade also have a bot.toml)
  daytrade/             day-trade rules on QQQ and Nasdaq-100 stocks, with their own data, simulator, audits and paper trader
  paper/                paper-trade any strategy on live prices (fake money, no broker)
  history/              daily QQQ/TQQQ/BIL back to 1999
  longrun/              every strategy rerun from 1999 and graded
  archive/              historical experiments kept for reference
data/external/          committed daily cross-asset series from Yahoo
scripts/                data export and intraday backtest helpers
docs/                   notes, methodology and screenshots
```

---

## Data

- **Minute data is not committed.** The 1-minute QQQ/TQQQ/BIL panel lives in
  `data/`, which is gitignored. Rebuild it from Alpaca's SIP feed (free plan,
  1-minute bars from 2016) with `python research/fetch_alpaca_minutes.py`
  (keys in `APCA_API_KEY_ID` / `APCA_API_SECRET_KEY`). It writes the frozen
  research files in `data/intraday-hf/` (2016-01-04 → 2026-10-23, plus the
  Yahoo daily files) and the live copy in `data/live/store/` through the newest
  complete session. Rerun it daily to append new sessions, then run
  `python research/paper/live_data.py` to extend the daily files in `data/live/`.
  The daily history cache in `data/history/raw/` comes from
  `python research/history/build_long_history.py --refresh`.
- **Daily cross-asset series are committed** in `data/external/`. Their sources
  are in `data/external/SOURCE.md`, and `research/fetch_external.py` fetches them.
- **Pre-inception history is synthetic.** TQQQ is real from 2010-02-11 and a 3x
  daily-reset Nasdaq-100 series before that. BIL is real from 2007-05-30 and a
  1-3 month T-bill index before that. See `research/history/README.md`.

---

## Methodology

- **Published record:** 2016-01-04 → 2026-10-23, daily-close equity,
  with a 1 bp cost per side. Three strategies also go short (`overnight-crash-filter`,
  `intraday-momentum`, `letf-rebalance-flow`): a short pays slippage both ways, a 0.5%
  yearly borrow fee when held overnight, and dividends, at most 2x the account. The rest are long-only.
- **Default window:** 2016-10-07 → the newest session, the default for every
  chart on the site. Each curve is the strategy's own code run from 2016-01-04 on
  real minute data only (the research setup, extended to the newest session), so
  it never depends on minutes rebuilt from daily bars. Windows that start before
  2016-10-07 use the 1999 run (real minutes from 2016, rebuilt before).
- **Validation:** 2016-2023 is used for development and 2024-2026 was intended as
  a one-shot holdout. For seven strategies it is in-sample (see
  [Holdout status](#holdout-status)). Everything after the 2026-10-23 research
  freeze is out-of-sample for every strategy.
- **Execution:** signals use data up to the prior session's close, and orders
  fill at the next QQQ open. A position is only resized when it is more than 2%
  of the portfolio away from its target. Costs are 1 bp, with 5 bp and 10 bp
  stress tests.
- **Custom date ranges** cut a section out of the verified daily curve, start it
  at $100, and recompute the metrics. This is a diagnostic, not a new backtest.
  The lab is the exception: it reruns the actual Python strategy.
- **1999 stress test:** before 2016, minute data is rebuilt from daily bars. A
  rebuilt day is flat at its open and its last minute carries the day's high, low
  and close, so nothing about the day leaks to intraday rules before the close
  (an earlier straight-line path did leak the day's range). Intraday rules
  therefore show only their daily layer before 2016. Each
  strategy is graded *close*, *rough* or *not reliable* by rebuilding 2016-2026
  the same way and comparing the result with the real run. Details are in
  `research/longrun/README.md` and `research/longrun/RESULTS.md`.
- **Metrics:** CAGR uses calendar years. Sharpe and Sortino are computed on raw
  returns (risk-free rate 0), so time parked in BIL counts as return; with T-bill
  yields of 0-5% this flatters low-volatility strategies by up to ~0.1 Sharpe.
- **Signal directions:** for `family-efa-spy`, `family-hyg-spy`,
  `family-mtum-spy`, `family-qual-spy` and `family-skew-change` the direction
  of the signal (lead vs lag) was chosen on the 2016-2023 development data, where
  the opposite direction lost money. Their development results are in-sample.
- **Winner policy:** one verified above-TQQQ winner per strategy category. Ties
  go to the higher Sharpe, then the lower drawdown.
- **Provenance:** 34 strategy pages link outside sources. All 46 have source
  cards for each part, and 37 mark at least one part as our own test. The
  mapping is in `research/strategies/PARENT_PAPERS.md`. Citations are never
  inferred.

---

## Rebuilding the site data

The site reads precomputed JSON from `web/public/data/`. After changing the
research library, regenerate it in this order. You need `numpy`, `pandas` and
`pyarrow`, plus the minute data in `data/`. Fixed research dates (the
2026-10-23 research freeze, the holdout, the 2016-10-07 default start) live in
`research/dates.py`; the end of the data is read from the data itself
(`data/live/` when present), so a rerun extends to the newest session.

`scripts/daily_update.py` runs all of this in order (plus the checks) and is what
the daily GitHub Actions job uses; see [docs/deploy.md](docs/deploy.md).

```bash
# -1. Append new 1-minute sessions from Alpaca (keys in APCA_API_KEY_ID / APCA_API_SECRET_KEY)
python research/fetch_alpaca_minutes.py

# 0. Append the newest sessions to the cross-asset series (a short download per symbol;
#    a symbol whose recent prices no longer match, e.g. after a split, is downloaded in full).
#    --refresh downloads every series again from 2015.
python research/fetch_external.py --update

# 1. Long-run (1999 → now) data and results
python research/history/build_from_1999.py
python research/longrun/build_data.py
python research/longrun/run.py                     # ~15 min
python research/longrun/inverse_check.py <slug...>  # every slug in data/longrun/results/hybrid/
                                                   # except family-close-location and
                                                   # family-intraday-microstructure-day (~13 min)
python research/longrun/export_web.py
python research/longrun/earliest.py
python research/longrun/inverse_default.py         # after export_web: it reads the end date from all-long.min.json

# 2. Website data
python research/export_compare_full.py
python research/export_research_rebuild.py
python research/export_web_catalog.py
python research/export_research_detail.py
python research/export_param_schema.py          # ends by writing manifest.json
```

The last step also runs `python research/write_manifest.py`, which writes
`web/public/data/manifest.json` (the newest published session as `asOf`, the
fixed research dates and a consistency check). It reads only
`web/public/data/`, so it can be rerun on its own.

`bun run dev` and `bun run build` split the compare data into per-strategy files
automatically.

---

## Caveats

- **Regime-switch:** the 150/25 cell was the best result in the development
  grid, and its lead depends on the period tested (see above).
- **Turnover is high:** about 35,000x for the regime-switch overlay. Its CAGR
  falls to 53.87% at 10 bp costs.
- **In-sample holdouts:** the 2024-2026 results of five strategies are in-sample
  (see [Holdout status](#holdout-status)).
- **Many strategies trail TQQQ:** several are below the TQQQ bar and some have
  large drawdowns. They are kept as research records, not recommendations.
- **Short custom ranges are noisy.** Use them to inspect a strategy, not in
  place of the development/holdout evidence.
- Past performance does not guarantee future results.
