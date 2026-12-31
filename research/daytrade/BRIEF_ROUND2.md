# Round 2: day-trade rules that beat holding QQQ

Read `BRIEF.md` first; all its rules hold except where this page differs.

**Target, fixed before any test:** after 2 bp per side, a higher CAGR AND a higher Sharpe than QQQ
buy-and-hold, with no deeper maximum drawdown (`beats_qqq` in result.json). On development data QQQ
made 18.0% a year, Sharpe 0.84, drawdown 35.6%. An honest "nothing passed" is a valid result.

* Still flat every night. Instruments: tradable Nasdaq-100 members, QQQ, TQQQ, SPY.
* Leverage is allowed: set `MAX_GROSS` (up to 4.0, multiples of equity) in strategy.py and size with
  `weight`. TQQQ already carries 3x, so keep weight x 3 at or below 4. Costs scale with
  size. Leverage does not raise Sharpe: find the edge at 1x first and report the 1x numbers too.
* Round 1 (74 variants, ten rules, all paused) is in `strategies/*/report.md`. Do not resubmit one of
  those rules with a new number; build on what the development reports say about cost and turnover.
* Do NOT read 2024-2026 results: `result.json` of round-1 strategies, `README.md`, `web/public/data`.
  Use `result_dev.json`. Papers whose sample reaches past 2023 are fine as ideas; say so in the report.
* Research first: at least 6 published sources opened and read, then choose at most 3 rules. Prefer few,
  large trades: 2 bp per side killed rules that earned under 4 bp gross per trade.
* At most 12 variants per rule, all counted. No choosing symbols or years by their result.
* Submit a folder in `strategies/` only for a rule worth publishing, win or lose. For ideas rejected
  earlier, list them with their numbers and variant counts in your final message: they count as trials.
* Before submitting, try to break your own result: signal one bar later, 5 bp cost, without its best 10
  days, and each sub-period.
* Shared 8 GB machine, on battery: one process at a time, under 1.5 GB, short runs. Do not commit.
