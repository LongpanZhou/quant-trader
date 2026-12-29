"""Look-ahead test for one day-trade strategy.

    python research/daytrade/check.py <slug>

Reruns signals() on panels cut in the middle of a session (later minutes are NaN, later
days are gone). Every order decided up to the cut must be identical to the full run:
same stock, side, bar, weight, stop, target and trail. A planned exit may differ only if
both runs place it after the cut.
"""
from __future__ import annotations

import sys

import numpy as np

import registry
from engine import DEV, load_panel

CUTS = (("2017-03-08", 45), ("2018-02-05", 200), ("2020-03-12", 97), ("2021-01-27", 5),
        ("2021-11-26", 120), ("2022-09-13", 330), ("2023-05-25", 31),
        ("2019-08-14", 365), ("2018-11-23", 185))  # late signals: a full day and a half day


def rows(o, day: int, bar: int, first_day: int) -> dict:
    keep = (o.day >= first_day) & ((o.day < day) | ((o.day == day) & (o.signal_bar <= bar)))
    out = {}
    for i in np.flatnonzero(keep):
        cols = tuple(None if np.isnan(x) else round(float(x), 6)
                     for x in (o.weight[i], o.stop[i], o.target[i], o.trail[i]))
        planned = int(o.exit_bar[i])
        if o.day[i] == day and planned >= bar:
            planned = -1  # not decided yet at the cut
        out.setdefault((int(o.day[i]), int(o.signal_bar[i]), int(o.sym[i]), int(o.side[i])), []).append((*cols, planned))
    return out


def check(slug: str) -> list[str]:
    strategy = registry.load(slug)
    panel = load_panel(DEV[1])
    full = strategy.signals(panel, **strategy.PARAMS)
    problems = []
    for date, bar in CUTS:
        cut = panel.truncate(date, bar)
        day = len(cut.dates) - 1
        a = rows(full, day, bar, 0)
        b = rows(strategy.signals(cut, **strategy.PARAMS), day, bar, 0)
        diff = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
        today = sum(k[0] == day for k in a)
        print(f"  cut {date} bar {bar}: {len(a)} orders compared ({today} that day), {len(diff)} differ")
        if diff:
            k = sorted(diff)[-1]
            problems.append(f"{date} bar {bar}: {len(diff)} differ, e.g. {k}: full {a.get(k)} vs cut {b.get(k)}")
    return problems


if __name__ == "__main__":
    found = check(sys.argv[1])
    print("\n".join(found) if found else "PASS: no order depends on later data")
    sys.exit(bool(found))
