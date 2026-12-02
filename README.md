# quant-trader

A research library and paper-trading system for leveraged Nasdaq strategies.

- **Research library** (Python): 46 strategies, each with its own code, report,
  provenance and backtest curve.
- **Paper-trading engine** (Rust): runs strategies from TOML configs against
  Alpaca's *paper* endpoint only.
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
| Default comparison window | **2016-10-07 → 2026-11-27** |
| Strategies above TQQQ on that window (TQQQ: 33.92% CAGR) | **19** |
| Strategies above QQQ on that window | **35** |

### Top strategies on the default window

Daily close, 1 bp cost.

| Strategy | CAGR | Max DD | Sharpe |
|---|---:|---:|---:|
| `ratio-froth` | 65.14% | 36.65% | 1.44 |
| `family-regime-switch` ⚠️ | **64.18%** | **31.22%** | **1.57** |
| `vol-scaled-crash-stop` | 53.57% | 37.88% | 1.31 |
| `family-session-timing` | 49.30% | 41.37% | 1.18 |
| `fomc-opex-window` | 48.52% | 40.64% | 1.19 |
| `family-crypto-risk-appetite` | 48.31% | 52.02% | 1.17 |
| `fast-trend-vol` | 45.48% | 44.56% | 1.07 |
| `family-change-point` | 45.17% | 54.10% | 1.12 |
| `vol-term-structure` | 44.68% | 35.80% | 1.18 |

> ⚠️ **`family-regime-switch` depends on the period tested.** It has the best
> Sharpe and drawdown here, but it lags `ratio-froth` recently: the 2024-2026
> holdout returned 38.70% vs 65.40%, and 2026 YTD returned 0.79% vs 29.83%.
> Treat it as a research overlay, not a live edge.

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
npm install
npm run dev                    # development
npm run build && npm run start # production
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
| Home | `/` | Library counts and 47 strategy cards (46 research + the S&P 500 bot) |
| All strategies | `/compare` | One growth chart with all 48 curves, date pickers, log/linear toggle, family and above-TQQQ/QQQ filters, and market-event bands |
| Strategy library | `/strategies` | A card per strategy with CAGR, max drawdown and Sharpe for the selected range, plus a [Methodology](#methodology) section |
| Strategy page | `/strategies/<slug>` | Research brief, provenance, metrics, a custom-range chart, the audit, the full report and the code. Old `/research/...` links redirect here. |
| Backtest lab | `/lab` | Rerun any research strategy's Python code with your own dates and parameters |
| Inversion test | `/inverse` | Every strategy's signal flipped on the default window, to see which weak strategies improve and which strong ones lose their edge |

Every chart opens on 2016-10-07 → 2026-11-27, and the date pickers reach back
to 1999-03-10.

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
  `data/`, which is gitignored.
- **Daily cross-asset series are committed** in `data/external/`. Their sources
  are in `data/external/SOURCE.md`, and `research/fetch_external.py` fetches them.
- **Pre-inception history is synthetic.** TQQQ is real from 2010-02-11 and a 3x
  daily-reset Nasdaq-100 series before that. BIL is real from 2007-05-30 and a
  1-3 month T-bill index before that. See `research/history/README.md`.

---

## Methodology

- **Published record:** 2016-01-04 → 2026-10-23, daily-close equity,
  long-only, with a 1 bp cost.
- **Default window:** 2016-10-07 → 2026-11-27, the default for every chart on
  the site. Each curve is the strategy's own code run from 1999 on real minute
  data from 2016 and on minutes rebuilt from daily bars before that, so it can
  differ slightly from the published record. One exception:
  `family-intraday-microstructure-day` goes to zero in its 1999 run, so the site
  shows its published curve instead.
- **Validation:** 2016-2023 is used for development and 2024-2026 is a one-shot
  holdout. No parameters are tuned on the holdout.
- **Execution:** signals use data up to the prior session's close, and orders
  fill at the next QQQ open. A position is only resized when it is more than 2%
  of the portfolio away from its target. Costs are 1 bp, with 5 bp and 10 bp
  stress tests.
- **Custom date ranges** cut a section out of the verified daily curve, start it
  at $100, and recompute the metrics. This is a diagnostic, not a new backtest.
  The lab is the exception: it reruns the actual Python strategy.
- **1999 stress test:** before 2016, minute data is rebuilt from daily bars. Each
  strategy is graded *close*, *rough* or *not reliable* by rebuilding 2016-2026
  the same way and comparing the result with the real run. Details are in
  `research/longrun/README.md` and `research/longrun/RESULTS.md`.
- **Winner policy:** one verified above-TQQQ winner per strategy category. Ties
  go to the higher Sharpe, then the lower drawdown.
- **Provenance:** 32 strategy pages link external papers. All 46 have source
  cards for each part, and 31 mark at least one part as our own test. The
  mapping is in `research/strategies/PARENT_PAPERS.md`. Citations are never
  inferred.

---

## Rebuilding the site data

The site reads precomputed JSON from `web/public/data/`. After changing the
research library, regenerate it in this order. You need `numpy`, `pandas` and
`pyarrow`, plus the minute data in `data/`.

```bash
# 1. Long-run (1999 → now) data and results
python research/history/build_from_1999.py
python research/longrun/build_data.py
python research/longrun/run.py                     # ~15 min
python research/longrun/inverse_check.py <slug...>
python research/longrun/inverse_default.py
python research/longrun/export_web.py
python research/longrun/earliest.py

# 2. Website data
python research/export_compare_full.py
python research/export_research_rebuild.py
python research/export_web_catalog.py
python research/export_research_detail.py
python research/export_param_schema.py
```

`npm run dev` and `npm run build` split the compare data into per-strategy files
automatically.

---

## Caveats

- **Regime-switch:** the 150/25 cell was the best result in the development
  grid, and its lead depends on the period tested (see above).
- **Turnover is high:** about 35,000x for the regime-switch overlay. Its CAGR
  falls to 53.87% at 10 bp costs.
- **Many strategies trail TQQQ:** several are below the TQQQ bar and some have
  large drawdowns. They are kept as research records, not recommendations.
- **Short custom ranges are noisy.** Use them to inspect a strategy, not in
  place of the development/holdout evidence.
- Past performance does not guarantee future results.
