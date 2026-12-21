"""Named research dates, in one place.

Every pipeline script imports its fixed dates from here instead of writing them
out. Two kinds of date are kept apart:

* fixed research dates: the published research record was frozen on
  RESEARCH_FREEZE; 2016-2023 was development and HOLDOUT_START..HOLDOUT_END the
  one-shot holdout. These never move.
* the end of the data: never written down. `data_end()` reads the last complete
  session from the data itself (data/live/ when the paper trader has extended
  it, else the frozen files), so a rerun extends to the newest data.

NYSE 13:00 early closes are computed by rule for any year (`nyse_half_days`).
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
NY = "America/New_York"

LONG_START = "1999-03-10"          # QQQ's first session; start of the long-run curves
REAL_MINUTES_START = "2016-01-04"  # first session with real 1-minute bars
RESEARCH_START = "2016-01-04"      # start of the published research window
DEFAULT_START = "2016-10-07"       # default chart window start on the website
DEV_END = "2023-12-29"             # last development session
HOLDOUT_START = "2024-01-02"       # first holdout session
RESEARCH_FREEZE = "2026-10-23"     # end of the frozen research record; later data is live out-of-sample
HOLDOUT_END = RESEARCH_FREEZE


def thanksgiving(year: int) -> date:
    """Fourth Thursday of November."""
    nov1 = date(year, 11, 1)
    return nov1 + timedelta(days=(3 - nov1.weekday()) % 7 + 21)


def nyse_half_days(first_year: int, last_year: int) -> set[date]:
    """NYSE 13:00 closes from `first_year` to `last_year` (inclusive), by rule:

    * the day after Thanksgiving;
    * July 3 when it and July 4 are both weekdays (Monday-Thursday);
    * December 24 when it and December 25 are both weekdays (Monday-Thursday).

    A Friday July 3 or December 24 is the observed holiday itself (market
    closed), and a weekend date is not a session, so neither is listed.
    Unscheduled closures are not modelled; intersect with the trading calendar
    where it is known.
    """
    out: set[date] = set()
    for y in range(first_year, last_year + 1):
        out.add(thanksgiving(y) + timedelta(days=1))
        for d in (date(y, 7, 3), date(y, 12, 24)):
            if d.weekday() <= 3:
                out.add(d)
    return out


def is_half_day(d) -> bool:
    d = d if isinstance(d, date) else date.fromisoformat(str(d)[:10])
    return d in nyse_half_days(d.year, d.year)


def _last_complete_minute_session(path: Path) -> str | None:
    import pandas as pd

    ts = pd.to_datetime(pd.read_parquet(path, columns=["ts"])["ts"], utc=True).dt.tz_convert(NY)
    if ts.empty:
        return None
    ts = ts[ts >= ts.max().normalize() - pd.Timedelta(days=14)]
    last = ts.groupby(ts.dt.date).max()
    for d, t in sorted(last.items(), reverse=True):
        close = 13 * 60 if is_half_day(d) else 16 * 60
        if t.hour * 60 + t.minute >= close - 1:  # the session's last minute bar is there
            return str(d)
    return None


def _last_complete_daily_session(path: Path) -> str | None:
    import pandas as pd

    d = pd.to_datetime(pd.read_parquet(path, columns=["date"])["date"]).dt.date
    if d.empty:
        return None
    now = pd.Timestamp.now(tz=NY)
    today, closed = now.date(), now.hour * 60 + now.minute >= (13 if is_half_day(now.date()) else 16) * 60 + 15
    done = [x for x in d if x < today or (x == today and closed)]
    return str(max(done)) if done else None


def data_end(root: Path | None = None) -> str:
    """Last complete session (YYYY-MM-DD, New York) in the QQQ data.

    data/live/ (the paper trader's extended copy, research/paper/live_data.py)
    when it exists, else the frozen files in data/intraday-hf/. Minute files are
    preferred: a session counts once its last minute bar is present.
    """
    data = (root or ROOT) / "data"
    for kind, path in (("1m", data / "live" / "store" / "QQQ-1m.parquet"),
                       ("1d", data / "live" / "intraday-hf" / "QQQ-1d-yahoo.parquet"),
                       ("1m", data / "intraday-hf" / "QQQ-1m.parquet"),
                       ("1d", data / "intraday-hf" / "QQQ-1d-yahoo.parquet")):
        if path.exists():
            end = (_last_complete_minute_session if kind == "1m" else _last_complete_daily_session)(path)
            if end:
                return end
    raise FileNotFoundError(f"no QQQ data under {data} to read the last session from")
