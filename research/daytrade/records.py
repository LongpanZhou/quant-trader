"""The research record of every session switch: idea, mechanism, falsifiers, sources, results. Written for the website.

    python research/daytrade/records.py     # reruns realistic.py (minutes) and writes switch_base.json and the site's switch.json

The base ends with the research data, 2026-10-23, and is committed. live.py adds the sessions since then, every day.

A source's `role` follows research/strategies/PARENT_PAPERS.md: inspired (gave the idea), supports (a component, not the exact rule),
caveat (evidence against), own test (nothing outside this project).
"""
from __future__ import annotations

import json

import live
import luck
import realistic
import registry

GAO = ("Gao, Han, Li & Zhou (2018), Market Intraday Momentum", "https://doi.org/10.1016/j.jfineco.2018.05.009")
HEDGE = ("Baltussen, Da, Lammers & Martens (2021), Hedging Demand and Market Intraday Momentum", "https://doi.org/10.1016/j.jfineco.2021.04.029")
ORB = ("Zarattini & Aziz (2023), Can Day Trading Really Be Profitable?", "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622")
PLAY = ("Zarattini, Barbon & Aziz (2024), A Profitable Day Trading Strategy for the U.S. Equity Market", "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284")
BEAT = ("Zarattini, Aziz & Barbon (2024), Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)", "https://ssrn.com/abstract=4824172")
VWAP = ("Zarattini & Aziz (2023), Volume Weighted Average Price: The Holy Grail for Day Trading Systems", "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4631351")
RANGE = ("Holmberg, Lönnbark & Lundström (2013), Assessing the Profitability of Intraday Opening Range Breakout Strategies", "https://doi.org/10.1016/j.frl.2012.09.001")
LEAD = ("Hong, Torous & Valkanov (2007), Do Industries Lead Stock Markets?", "https://doi.org/10.1016/j.jfineco.2005.09.010")
CGW = ("Campbell, Grossman & Wang (1993), Trading Volume and Serial Correlation in Stock Returns", "https://doi.org/10.2307/2118454")
FED = ("Lucca & Moench (2015), The Pre-FOMC Announcement Drift", "https://doi.org/10.1111/jofi.12196")
TUG = ("Lou, Polk & Skouras (2019), A Tug of War: Overnight Versus Intraday Expected Returns", "https://doi.org/10.1016/j.jfineco.2019.03.011")


def src(paper, role, claim, limit):
    return {"title": paper[0], "url": paper[1], "role": role, "claim": claim, "limit": limit}


def own(claim, evidence):
    return {"title": "Own test", "url": None, "role": "own test", "claim": claim, "limit": evidence}


SHAPE = [own("Hold QQQ every night and let the rule set only the session's position", "2016-2023: TQQQ made 11.7% a year from open to close before costs, "
             "2.7% after one cent a share per order, and 35.6% held day and night. Being flat every night gives up most of the return."),
         src(TUG, "supports", "Returns earned overnight and during the day behave differently", "About single stocks; it does not test an index switch.")]

RECORDS = {
    "relvol": {
        "name": "Opening volume", "tagline": "Follow QQQ's first 15 minutes, but only when they trade more than usual",
        "origin": "Zarattini, Barbon & Aziz trade opening breakouts only in stocks with unusually high opening volume. Here the same filter is put on "
                  "one index fund. No paper tests this exact rule.",
        "rules": ["Hold QQQ at 1x every night and until 9:45.",
                  "At 9:45 compare the volume of the first 15 minutes with the average of the same 15 minutes over the last 14 sessions.",
                  "Above average and QQQ is up from its open: 2x for the rest of the session. Above average and down: nothing.",
                  "Otherwise stay at 1x.", "Back to 1x at the close."],
        "why": "Heavy trading at the open suggests large investors are repositioning. They split orders over the day, so their direction tends to "
               "persist. With ordinary volume the first minutes carry little information, and the rule does nothing.",
        "falsify": ["A lower Sharpe than QQQ over the first 250 paper sessions.", "Paper fills costing more than 3 bp per side: at that cost the 2017-2023 "
                    "Sharpe is no better than QQQ's.", "Live signals differing from the backtest's on more than one day in twenty."],
        "sources": [src(PLAY, "inspired", "Opening moves on high relative volume continue", "Tested on 5-minute breakouts in thousands of single stocks, not on an index."),
                    src(GAO, "supports", "The first half hour predicts later returns, more so on high-volume days", "Predicts the last half hour, not the whole session."),
                    own("Ratio of 1.0, 15 minutes, 1x on ordinary days", "Chosen on 2016-2023 from 6 settings. The other half, 0x on ordinary days, was worse. "
                        "Ratios of 0.8 to 1.25 all beat QQQ's Sharpe in both periods; 1.5 does not in 2017-2023.")],
        "caveat": "The drawdown condition was met by a hair in 2017-2023 (35.5% against 35.6%), and unlucky draws of delayed orders miss it, as does an account of $1 million. After a 37% "
                  "short-term tax it trailed QQQ in those years, and without its ten best days it added nothing in them. 2024-2026 is much stronger. "
                  "It needs exact market volume: with readings 10% off, the 2017-2023 drawdown is 37.7%, deeper than QQQ's, and the free live feed sees only 2-3% of the volume. Exact volume is free after 15 minutes, and deciding at 10:01 instead costs little: 26.4% a year with a 32.8% drawdown, then 40.7% with 16.2%. It borrows up to 1x during the session. Around TQQQ, without borrowing, it beat holding TQQQ in both periods: 48.5% against 38.2% a "
                  "year, then 79.7% against 40.9%, with worst drops of 73.3% and 48.9%."},
    "drive": {
        "name": "Opening drive", "tagline": "Own QQQ for the day only after a strong first 15 minutes",
        "origin": "Opening-range papers buy a strong open. Opening-drive intraday, in the long-term library, uses the same idea in TQQQ and is flat overnight. "
                  "This version keeps QQQ overnight.",
        "rules": ["Hold QQQ at 1x every night; sell it at 9:31.", "At 9:45, if QQQ is more than 0.15% above its open: 2x for the rest of the session.",
                  "Otherwise hold nothing until the close.", "Back to 1x at the close."],
        "why": "A clear early gain suggests buyers who are not finished. On other days the session has earned little on average, so sitting out costs little.",
        "falsify": ["A lower Sharpe than QQQ over the first 250 paper sessions.", "Costs of 2 bp per side: at that level it no longer beats QQQ."],
        "sources": [src(ORB, "inspired", "The direction of the first minutes can be followed after costs", "Uses the first 5 minutes with a stop and a target."),
                    src(GAO, "supports", "The first half hour predicts later returns", "Predicts the last half hour only."),
                    src(RANGE, "supports", "Moves a set distance from the open tend to continue", "Crude oil futures."),
                    own("15 minutes and 0.15%", "Middle of a good area among 12 settings on 2016-2023; 30 and 60 minutes are clearly worse.")],
        "caveat": "Beat QQQ in both periods with a fixed one-cent spread, but not at a flat 2 bp per side. It also fails in 2017-2023 once the spread "
                  "widens with the jumpy prices just after the open, when it trades. Whether it really widened that much needs historical quotes."},
    "semis": {
        "name": "Semiconductor lead", "tagline": "Let chip stocks' first 15 minutes decide the day",
        "origin": "Hong, Torous & Valkanov found that some industries lead the whole market. Chip makers are a large and early-moving part of the Nasdaq-100.",
        "rules": ["Hold QQQ at 1x every night; sell it at 9:31.", "At 9:45, if the chip fund SMH is more than 0.2% above its open: 2x QQQ for the rest of the session.",
                  "Otherwise hold nothing until the close.", "Back to 1x at the close."],
        "why": "News about demand for chips may reach chip stocks first and the rest of the index over the following hours.",
        "falsify": ["A lower Sharpe than QQQ over 250 sessions.", "No advantage over the opening drive, which reads QQQ itself."],
        "sources": [src(LEAD, "inspired", "Industry returns lead the market", "Monthly returns, not minutes; semiconductors are not singled out."),
                    own("SMH, 15 minutes and 0.2%", "9 settings on 2016-2023. The 30-minute versions lose to QQQ, so the good area is narrow.")],
        "caveat": "Passed with a fixed one-cent spread, but not in 2017-2023 once the spread widens after the open. It overlaps with the opening drive "
                  "(correlation about 0.5) and is weaker."},
    "noise": {
        "name": "Noise-area momentum", "tagline": "Follow QQQ when it leaves its usual range for the time of day",
        "origin": "A direct application of Zarattini, Aziz & Barbon's SPY rule to QQQ, added to a QQQ holding.",
        "rules": ["Hold QQQ at 1x every night.", "Every half hour from 10:00, compare QQQ with its usual range: the 14-day average move from the open by that "
                  "minute, around the open and the previous close.", "Above the range and above VWAP: 2x. Below the range and below VWAP: nothing.",
                  "Leave when the price returns inside the range or through VWAP. Back to 1x at the close."],
        "why": "A move larger than usual for the hour points to a real imbalance. Market makers and leveraged funds must trade in the same direction, "
               "which pushes it further.",
        "falsify": ["A lower Sharpe than QQQ over the first 250 paper sessions.", "Average cost above 2 bp per side."],
        "sources": [src(BEAT, "inspired", "The rule and its settings", "Published on SPY, 2007-2024."),
                    src(HEDGE, "supports", "Hedging demand makes intraday moves continue", "Shown for the last half hour."),
                    own("The same rule on eight other markets", "Failed on six of eight in 2016-2023: it is a Nasdaq and S&P effect, not a general one.")],
        "caveat": "2024-2026 was used several times while this rule was studied, so it is not a clean test. Its strongest evidence is 2017-2023."},
    "blend": {
        "name": "Blend of five", "tagline": "The average position of five rules",
        "origin": "Built here: the equal average of noise area, opening drive, VWAP trend, late strength and selling volume, fixed before the 2024-2026 run.",
        "rules": ["Hold QQQ at 1x every night.", "During the session hold the average of the five rules' positions, between 0x and 2x.", "Back to 1x at the close."],
        "why": "The rules are wrong at different times, so their average swings less than any one of them.",
        "falsify": ["A lower Sharpe than QQQ over 250 sessions.", "Doing worse than holding the same average amount of QQQ."],
        "sources": [own("Equal weights, no selection", "Three of the five members failed on their own in 2024-2026 and were kept, because the blend was fixed beforehand.")],
        "caveat": "Its 2024-2026 lead is small: a bootstrap finds its Sharpe no better than QQQ's half of the time, and it trails QQQ there at 2 bp per side, "
                  "at $1 million and after tax."},
    "pair": {
        "name": "Noise area and opening volume", "tagline": "Half the money follows each of the two strongest rules",
        "origin": "Built here in round 7, after 53 more settings of published ideas gave no new rule. The two rules strongest at different times are "
                  "held side by side.",
        "rules": ["Hold QQQ at 1x every night.", "During the session hold the average of the positions of noise-area momentum and opening volume: 0x, 0.5x, 1x, 1.5x or 2x.",
                  "Back to 1x at the close."],
        "why": "One rule reads the size of the move for the time of day, the other the volume at the open. They are often wrong at different times, so the "
               "average depends less on either.",
        "falsify": ["A lower Sharpe than QQQ over the first 250 sessions after 2026-10-23.", "Doing worse than holding the same average amount of QQQ."],
        "sources": [src(BEAT, "inspired", "The noise-area half", "Published on SPY, 2007-2024."),
                    src(PLAY, "inspired", "The opening-volume half", "Tested on single stocks, not on an index."),
                    own("Equal weights", "The only weights tried. A version with a third rule, based on Treasury bonds, missed the drawdown condition in 2024-2026.")],
        "caveat": "Chosen with hindsight: both halves were already known to have done well in 2024-2026, so neither period is a clean test. Only sessions "
                  "after 2026-10-23 are. It does not depend on speed: with the volume half decided at 10:01, when exact volume is free, "
                  "it made 28.9% and 36.3% a year, and with every order 30 minutes late it still beat QQQ in both periods. Around TQQQ, without borrowing, it beat holding TQQQ in both: 53.5% against 38.2% a year, "
                  "then 70.9% against 40.9%, with worst drops of 78.0% and 47.4%."},
    "vwap": {
        "name": "VWAP trend", "tagline": "Hold only while QQQ trades above its average price of the day",
        "origin": "A slower, long-only version of Zarattini & Aziz's VWAP rule.",
        "rules": ["Hold QQQ at 1x every night.", "Every half hour: 2x while QQQ is more than 0.1% above its session VWAP and above the previous close; nothing "
                  "once it is 0.1% below VWAP.", "Back to 1x at the close."],
        "why": "The price above its volume-weighted average means buyers have been paying up.",
        "falsify": ["A 2024-2026 result below QQQ. This happened."],
        "sources": [src(VWAP, "inspired", "The side of VWAP gives the day's trend", "Checked every minute, 2018-2023. That version lost money here after costs.")],
        "caveat": "Failed: 1.8% a year in 2024-2026 against QQQ's 21.4%."},
    "late": {
        "name": "Late strength", "tagline": "Double up for the last 90 minutes of a good day",
        "origin": "Market intraday momentum: the day's direction continues into the close.",
        "rules": ["Hold QQQ at 1x.", "90 minutes before the close, if QQQ is up more than 0.5% on the day: 2x.", "Back to 1x at the close."],
        "why": "Option hedgers and leveraged funds must buy late on up days.",
        "falsify": ["A 2024-2026 result below QQQ. This happened."],
        "sources": [src(HEDGE, "inspired", "Hedging demand pushes the last half hour in the day's direction", "Last 30 minutes, long and short, many markets."),
                    src(GAO, "supports", "Early returns predict the last half hour", "The 90-minute window is an own choice.")],
        "caveat": "Failed: 18.6% a year in 2024-2026 against QQQ's 21.4%."},
    "upvolume": {
        "name": "After little buying volume", "tagline": "Hold double after a day when rising minutes had less volume than usual",
        "origin": "Campbell, Grossman & Wang: price falls on heavy volume tend to reverse.",
        "rules": ["Hold QQQ at 1x every night.", "If yesterday's share of volume in rising minutes was below its 60-day median: 2x for the session. Otherwise nothing.",
                  "Back to 1x at the close."],
        "why": "Investors who must sell pay others to take the other side, and earn it back for them the next day.",
        "falsify": ["A 2024-2026 result below QQQ. This happened."],
        "sources": [src(CGW, "supports", "Returns after high-volume days tend to reverse", "Daily data to 1988; the measure here is different."),
                    own("The direction of the rule", "The opposite direction was also tried and lost money, so the sign was picked on 2016-2023.")],
        "caveat": "Failed: 30.6% a year in 2017-2023, then a lower return and Sharpe and a deeper drawdown than QQQ in 2024-2026."},
    "fomc": {
        "name": "Fed mornings", "tagline": "Hold double before scheduled Fed decisions",
        "origin": "Lucca & Moench found that much of the stock market's yearly gain came in the hours before Fed announcements.",
        "rules": ["Hold QQQ at 1x.", "On days with a scheduled Fed decision: 2x from 9:31 until 13:55.", "Then back to 1x."],
        "why": "Investors are paid for holding risk before a known, important event.",
        "falsify": ["A 2024-2026 result below QQQ. This happened."],
        "sources": [src(FED, "inspired", "The market rises before scheduled Fed decisions", "S&P 500 until 2011, over 24 hours; much of that gain is overnight.")],
        "caveat": "Failed: with eight days a year it moved the result by a fraction of a percent, in the wrong direction after 2023."},
}


def main() -> None:
    results = realistic.main()
    rows = []
    for slug in realistic.ORDER:
        r = RECORDS[slug]
        rows.append({"slug": slug, **r, "sources": r["sources"] + SHAPE, **results[slug]})
    rows.sort(key=lambda x: (not x["beats"], -x["periods"]["2024-2026"]["main"]["sharpe"]))
    trim = lambda v: round(v, 5) if isinstance(v, float) else {k: trim(x) for k, x in v.items()} if isinstance(v, dict) else [trim(x) for x in v] if isinstance(v, list) else v
    base = luck.add({"variants_tried": registry.trials(), "account": live.ACCOUNT, "rows": trim(rows)})
    live.BASE.write_text(json.dumps(base, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    live.write(live.extend(base, None))


if __name__ == "__main__":
    main()
