# External daily series

First downloaded from the Yahoo Finance chart API on 2026-11-28 for the
new-family programme, and refreshed with `fetch_external.py --refresh` on
2026-12-21. Each file contains `date, open, high, low, close, adjclose,
volume` daily rows from 2015-01-02 through the refresh date (some symbols end
earlier); the daily job refreshes them again on every run.  `adjclose` is used for total-return signals; the TQQQ execution
panel remains the local 1-minute QQQ/TQQQ/BIL archive.

Symbols: `^VIX`, `^VIX3M`, `^TNX`, `^IRX`, `^TYX`, `^FVX`, `^MOVE`, `^SKEW`,
`^VVIX`, `TLT`, `IEF`, `SHY`, `HYG`, `LQD`, `TIP`, `UUP`, `GLD`, `USO`,
`CPER`, `XLU`, `XLK`, `XLE`, `XLF`, `XLV`, `XLY`, `XLP`, `XLI`, `XLB`,
`XLRE`, `XLC`, `IWM`, `EEM`, `EFA`, `RSP`, `SPY`, `QUAL`, `MTUM`, `GDX`,
`SLV`, `SMH`, `XBI`, `XHB`, `XRT`, `BTC-USD`, `JPY=X`.

`SSO` (2x S&P 500, same window) was added later as the traded fund for the
S&P 500 2x Trend strategy; it is a traded asset, not only a signal input.

Fetch script: `research/fetch_external.py`.  Loader/alignment helper:
`research/external.py`.  The external series are signal inputs only; the
traded assets remain TQQQ/BIL/QQQ on the local adjusted 1-minute panel.

## Fixed: `BTC-USD` and `JPY=X` were dated one day early

The committed `BTC-USD.parquet` and `JPY_X.parquet` were downloaded by an
older fetch script that converted every Yahoo timestamp to New York time before
taking the date. Yahoo stamps a crypto bar at 00:00 UTC and an FX bar at 00:00
London, which is the previous evening in New York, so each row carries the date
of the day *before* the bar (the Monday bar is labelled Sunday, and so on). A
signal reading these files therefore saw each value one session early.

The fetch script now dates crypto (`-USD`) and FX (`=X`) bars by the calendar
day in their own exchange timezone (Yahoo `meta.exchangeTimezoneName`, UTC if
absent); equity, ETF and index symbols are unchanged. The files here were
re-downloaded with the fixed script on 2026-12-21. To refresh them again:

    python research/fetch_external.py --refresh

`--refresh` re-downloads every symbol through today and overwrites its file
(without it, existing files are kept). After a refresh, also rerun
`python research/paper/live_data.py` so `data/live/` is rebuilt on the fixed
files. Expect `family-crypto-risk-appetite` and `family-yen-carry` to change
on rerun: their signals are now genuinely lagged by one session
(`family-crypto-risk-appetite` fell from about 48% to about 40% CAGR on the
default window).

## Fixed: `^SKEW` and `^VIX` closes

Yahoo's `^SKEW` history gives the previous session's value on about 300 days
(74 in 2019, 110 in 2020, 115 in 2021) and leaves out 56 sessions. Its `^VIX`
close of 2026-02-06 is 20.37; Cboe published 17.76. Since 2027-01-01
`fetch_external.official` replaces both with the closes in Cboe's own files
(`cdn.cboe.com/api/global/us_indices/daily_prices/`), for new downloads and for
rows already stored. If Cboe cannot be reached the stored file is kept. The
values were late, never early, so the old `family-skew-change` record did not
see the future. `^VIX3M` (2 days off by at most 0.15) and `^VVIX` (11 days)
still come from Yahoo; no published strategy reads them.

## Staleness guard

`research/external.py` forward-fills a series onto the QQQ session calendar for
at most 5 sessions (holidays and calendar mismatches), and raises an error
naming the symbol and both dates when a series ends more than 5 sessions before
the panel does, so a rerun needs files refreshed through the newest session.
Runs that reproduce the published record (which carried the 2026-09-21 values
forward to 2026-10-23) set `QT_ALLOW_STALE_EXTERNAL=1`.

**JPY=X timing (deliberately conservative).** A JPY=X bar dated d moves with QQQ's
session d-1 more than with session d (lag correlation +0.13 vs -0.02), so the
London-dated value is about one session staler than it could be. Strategies use it
one session late; they never see it early. Re-dating it earlier would depend on
Yahoo's exact bar cut-off and could introduce look-ahead, so it is left as is.

## NDX_LETF.csv

Dollars that ProShares' Nasdaq-100 leveraged funds (QLD, TQQQ, PSQ, QID, SQQQ) must trade per 100% move of the
index: the sum of L(L-1) x assets. Assets are the issuer's daily history
(`https://accounts.profunds.com/etfdata/ByFund/<ticker>-historical_nav.csv`), fetched by `research/fetch_external.py`.
