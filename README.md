# quant-trader

A quantitative research library and paper-trading system for leveraged Nasdaq
exposure. The tradable universe is **QQQ**, **TQQQ** (3x daily Nasdaq-100), and
**BIL** (T-bills); no real-money orders are ever placed.

The repository has two layers:

- **Paper-trading engine** — Rust execution/backtest engine and TOML strategy
  configs.
- **Research library** — Python strategies, one-shot holdouts, and the Next.js
  research portal.

## Current status

| Item | Value |
|---|---:|
| Visible research strategies | **46** |
| Curves on the compare page | **48** |
| Default comparison window | **2016-10-07 .. 2026-11-27** |
| Above TQQQ on the default window | **19** |
| Above QQQ on the default window | **35** |

### Default-window results (2016-10-07 .. 2026-11-27, daily close, 1 bp)

| Strategy | CAGR | Max DD | Sharpe |
|---|---:|---:|---:|
| `ratio-froth` (original trend/vol winner) | 65.14% | 36.65% | 1.44 |
| `family-regime-switch` (composite overlay; period-dependent) | **64.18%** | **31.22%** | **1.57** |
| `vol-scaled-crash-stop` | 53.57% | 37.88% | 1.31 |
| `family-session-timing` | 49.30% | 41.37% | 1.18 |
| `fomc-opex-window` | 48.52% | 40.64% | 1.19 |
| `family-crypto-risk-appetite` | 48.31% | 52.02% | 1.17 |
| `fast-trend-vol` | 45.48% | 44.56% | 1.07 |
| `family-change-point` | 45.17% | 54.10% | 1.12 |
| `vol-term-structure` | 44.68% | 35.80% | 1.18 |

`family-regime-switch` leads this group on Sharpe and drawdown, but the lead is
period-dependent: the 2024-2026 holdout returned 38.70% vs 65.40% for
`ratio-froth`, and 2026 YTD returned 0.79% vs 29.83%. Treat it as a research
overlay, not a current live edge. The full 1999-2026 stress test is still
available in each strategy page and in the compare date picker.

## Repository layout

```
src/                 Rust paper-trading engine and backtester
web/                 Next.js dashboard (compare, strategy library, lab)
research/            Python research and verification
research/strategies/    every strategy (one folder each), shared harness, curves, holdouts, audits;
                        a strategy the Rust bot can trade also has bot.toml there
research/archive/       historical experiments kept for provenance
research/history/       daily QQQ/TQQQ/BIL from 1999 (synthetic TQQQ before 2010)
research/longrun/       every strategy run 1999-2026 on minutes rebuilt from daily bars, graded
research/paper/         paper trading any strategy on live prices
research/ibkr/          trading through Interactive Brokers (sim, paper or live)
data/external/       committed Yahoo daily cross-asset series
scripts/             data export and intraday backtest helpers
docs/                notes and methodology
```

## Quick start

### Rust engine

```bash
cargo build --release
cargo test
cargo run -- --help
```

### Website

```bash
cd web
npm install
npm run dev      # http://localhost:3000
```

Production build:

```bash
cd web
npm run build
npm run start
```

### Research checks

```bash
pip install pandas numpy pyarrow
python research/strategies/final_check.py
python research/strategies/check_all_holdouts.py
```

`check_all_holdouts.py` verifies that every holdout partitions cleanly and
matches its published curve.

## Website

The dashboard is a dark research portal with a mint accent, built with Next.js
and Recharts. It has four main views:

| View | Route | What it shows |
|---|---|---|
| **Home** | `/` | Hero, library counts, and strategy cards |
| **All strategies** | `/compare` | One normalized growth chart, manual start/end dates, log/linear toggle, family filter, above-TQQQ/above-QQQ filters and market-event bands; defaults to 2016-10-07..2026-11-27 |
| **Strategy library** | `/strategies` | Every research strategy as a card with CAGR, max drawdown and Sharpe, recomputed for the selected range; defaults to the common 2016-10-07..2026-11-27 window |
| **Backtest lab** | `/lab` | Strategy selector, manual start/end dates, Python parameters, equity and drawdown charts; defaults to the common window but still reaches 1999 |
| **Inversion test** | `/inverse` | The default-window signal-complement test: every below-TQQQ strategy inverted, the one candidate, and the outperformers whose edge is destroyed by inversion |

The library page also carries a **Methodology** section (`/strategies#methodology`) that states the published record, validation split, custom-range behaviour, execution costs, provenance coverage and the period-dependent regime-switch caveat.

Every research strategy has one page at `/strategies/<slug>` (old `/research/...` links redirect) with a research brief (where the idea came from, how each part works, why it might work, what would falsify it), part-by-part provenance, full-window metrics, a custom start/end chart rebased to `$100`, the decision process, the audit assessment, the full report and hypothesis, and the code. Strategies with a `bot.toml` are also traded by the paper-trading bot; their research page remains read-only.

### Screenshots

**Home — one catalog of strategies**

<img src="docs/screenshots/home.png" alt="Home: strategy library" width="900">

**All strategies — one graph, 48 curves, 46 strategies**

<img src="docs/screenshots/compare.png" alt="All strategies: one normalized growth chart with filters and market-event bands" width="900">

**Strategy library — every strategy, same standard**

<img src="docs/screenshots/research.png" alt="Strategy library: 46 verified strategy cards with CAGR, drawdown and Sharpe" width="900">

**Regime-switch detail — the composite overlay, with its period-dependence caveat**

<img src="docs/screenshots/regime-switch.png" alt="Regime-switch detail page with 63.6% CAGR, 31.2% drawdown, a period-dependence caveat and a research brief" width="900">

**Backtest lab - select, inspect and rerun**

<img src="docs/screenshots/lab.png" alt="Backtest lab: strategy selector, start/end dates, Python parameters and equity curve" width="900">

**Inversion test - the losers, inverted**

<img src="docs/screenshots/inverse.png" alt="Inversion test: default-window below-TQQQ strategies and the one inverse candidate" width="900">

### Run the website

```bash
cd web
npm install
npm run dev
# open http://localhost:3000
```

Production build:

```bash
cd web
npm run build
npm run start
# http://localhost:3000
```

The library and compare pages read precomputed JSON from `web/public/data/`;
the lab runs Python on demand. If you change the research library, regenerate
the precomputed data with:

```bash
python research/export_compare_full.py
python research/export_research_rebuild.py
python research/export_web_catalog.py
python research/export_research_detail.py
python research/export_param_schema.py
```

The home page shows 47 cards: 46 research strategies plus the S&P 500 bot strategy.
The compare page shows 48 curves: 46 research strategies plus TQQQ and QQQ
benchmarks. The lab runs any research strategy over a custom start/end range.

### Common window and long-run stress test

Every chart defaults to **2016-10-07 .. 2026-11-27**, the first date on which
all 46 strategies have actual data. The date pickers still reach back to
1999-03-10; that 1999-2026 run is a stress test, with minutes before 2016
rebuilt from daily bars and synthetic TQQQ before 2010. Each strategy is graded
*close*, *rough* or *not reliable* by rebuilding the 2016-2026 minutes the same
way and comparing with the real result. The catalog cards recompute for the
selected window. To rebuild:

```bash
python research/history/build_from_1999.py
python research/longrun/build_data.py
python research/longrun/run.py
python research/longrun/export_web.py
python research/longrun/earliest.py
python research/longrun/inverse_check.py <slug...>
python research/longrun/inverse_default.py
python research/export_web_catalog.py
```

Method, grades and limits: `research/longrun/README.md`; the table:
`research/longrun/RESULTS.md`.

## Data

- The 1-minute QQQ/TQQQ/BIL panel lives under `data/` and is **not committed**
  (the directory is gitignored to keep the repository small).
- QQQ is the real fund. TQQQ is real from 2010-02-11 and a 3x Nasdaq-100 daily-reset synthetic before that; BIL is real from 2007-05-30 and a 1-3 month T-bill index before that. See `research/history/README.md`.
- Daily Yahoo cross-asset series used by the cross-asset strategies are committed
  under `data/external/`. Provenance is in `data/external/SOURCE.md`; the fetch
  script is `research/fetch_external.py`.
- Signals use daily closes through the prior session and fill at the next QQQ
  open. The research harness enforces the 2% rebalance band and 1 bp headline
  cost, with 5/10 bp stress tables.

## Methodology

- **Published record:** 2016-01-04 .. 2026-10-23, daily-close equity, long-only, with a 1 bp headline cost. The site's default comparison window is 2016-10-07 .. 2026-11-27, the first date every strategy has actual data; the 1999-2026 run remains a stress test.
- **Validation split:** 2016-2023 development; 2024-2026 one-shot holdout. Parameters are not tuned on the holdout.
- **Custom ranges:** `/strategies`, `/compare` and every strategy page default to the common 2016-10-07 .. 2026-11-27 window and can slice the published daily curve from 1999. The slice is rebased to `$100` on the start date, and CAGR, max drawdown and Sharpe are recomputed from that slice. A custom window is a diagnostic, not a new backtest or a new out-of-sample test.
- **Execution:** signals use data through the prior session; targets fill at the next QQQ open with a 2% rebalance band. The headline cost is 1 bp; 5 bp and 10 bp are cost-stress cases.
- **The lab:** reruns the actual Python strategy over the chosen dates. The site chart does not rerun it; it slices the verified daily equity curve.
- **Winner policy:** one verified above-TQQQ winner per strategy category; ties break on Sharpe, then lower drawdown.
- **Paper provenance:** 32 pages link extracted or session-recovered external papers, all 46 have part-level source cards, and 31 explicitly mark at least one part as an own test. The parent-session mapping is in `research/strategies/PARENT_PAPERS.md`; pages without a paper say so rather than implying external support. Citations are not inferred.
- **Current edge:** default-window CAGR is not a live ranking. The regime-switch overlay leads the default window on Sharpe and drawdown, but it is period-dependent, as the caveat below shows.

## Caveats

- This is research and paper trading, not investment advice.
- The regime-switch overlay's 150/25 cell was the development-grid maximum. Its default-window lead is period-dependent: 2026 YTD returned 0.79% vs 29.83% for ratio-froth, and the 2024-2026 holdout returned 38.70% vs 65.40%. It is a research overlay, not a current live edge.
- Turnover is high (about 35,000x for the overlay); the 10 bp CAGR is 53.87%.
- Several strategies are active but below the default-window TQQQ bar (33.92% CAGR), and some have large drawdowns. They are research records, not recommendations.
- Custom date ranges can be short and noisy. They are useful for inspecting a strategy, but they do not replace the frozen development/holdout evidence.
- Past performance does not guarantee future results.
