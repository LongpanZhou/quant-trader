"""Short QQQ on the morning of monthly option expiry.

After Baltussen, Terstegge & Whelan (2024). Index options that settle on the third Friday's opening
prices are preceded by an overnight rise that reverses by about noon.
"""
from __future__ import annotations

from datetime import date

from engine import Orders

META = {
    "name": "Expiry morning reversal",
    "tagline": "Short the index from the open to noon on the third Friday of the month",
    "family": "Calendar flows",
    "hypothesis": "Hedging ahead of the third-Friday settlement pushes index prices up overnight. Once the options "
                  "settle on the opening prices the pressure ends, and the rise reverses by about noon.",
    "rules": [
        "Trade only on the third Friday of the month, when monthly index options settle at the open.",
        "Short QQQ at 9:31, one minute after the open, with 100% of equity and no stop.",
        "Buy it back at 12:00. If the exchange is closed that Friday, skip the month.",
    ],
    "sources": [{"title": "Baltussen, Terstegge & Whelan (2024), The Derivative Payoff Bias",
                 "url": "https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N"}],
}
PARAMS = {"entry_minute": 1, "exit_minute": 150}
NEIGHBOURS = {"entry_minute": [1, 5, 15], "exit_minute": [120, 150, 180]}
VARIANTS_TRIED = 14  # listed in report.md; two above the brief's limit of 12


def signals(panel, entry_minute: int, exit_minute: int) -> Orders:
    s = panel.sym("QQQ")
    rows = []
    for d, day in enumerate(panel.dates):
        x = date.fromisoformat(str(day))
        if x.weekday() == 4 and 15 <= x.day <= 21:
            rows.append({"day": d, "sym": s, "signal_bar": entry_minute - 1, "side": -1, "weight": 1.0,
                         "exit_bar": exit_minute - 1})
    return Orders.from_rows(rows)
