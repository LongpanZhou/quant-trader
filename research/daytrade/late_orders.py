"""How late may the orders be? Every session order of a rule delayed by some minutes, full fill model, $100,000.

    python research/daytrade/late_orders.py     # under a minute; a robustness check, nothing is chosen from it

"exact volume at 10:01" is how paper.py trades relvol and pair: whole-market volume is free once it is 15 minutes old, so the opening-volume
decision is taken at 10:01 instead of at 9:45 from the rough live feed. The noise-area half is on time.
"missed" leaves out all of a random share of sessions (the computer was off): on those days QQQ is simply held.
"close missed" skips the return to 1x at the close on a random share of sessions, so the extra or missing exposure is carried to the next
open and undone there (the cost of that order is taken as equal to the one skipped).
"""
import numpy as np

import families7 as S
import round7
from engine import FULL
from overlay import stats
from registry import save_stress

DELAYS, MISSED, WAIT, CATCH_UP = (0, 1, 2, 5, 10, 15, 30), (0.1, 0.25), 16, (45, 75, 105, 165, 225, 285)     # CATCH_UP: 10:30 to 14:30


def main() -> None:
    D = S.Data(FULL[1])
    h, added, want = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]], S.scorer(D), round7.exposures(D)
    periods, rng = {"2017-2023": (D.dates >= "2017") & (D.dates < "2024"), "2024-2026": D.dates >= "2024"}, np.random.default_rng(0)
    show = lambda s: f"{s['cagr']:6.1%} / {s['sharpe']:.2f} / {s['max_dd']:.1%}"
    both = lambda r: {p: {m: round(float(v), 5) for m, v in stats(r[k]).items() if m in ("cagr", "sharpe", "max_dd")} for p, k in periods.items()}
    out = {"qqq": both(h), "at_1001": {}, "late": {}, "worst_night": {}}
    print("QQQ held          " + "   ".join(show(stats(h[k])) for k in periods.values()))
    shift = lambda w, m: np.r_[np.ones(m), w[: len(w) - m]]
    waited = [shift(w, WAIT) for w in want["relvol"]]
    gap = np.array([b[0, 0] for b in D.q]) / D.prev - 1        # previous close to open
    for r, w in (("relvol", waited), ("pair", [(a + b) / 2 for a, b in zip(want["noise"], waited)])):
        x = added(w)
        out["at_1001"][r] = both(h + x)
        print(f"{r}, exact volume at 10:01  " + "   ".join(show(stats((h + x)[k])) for k in periods.values()))
    for late in CATCH_UP:
        x = added([shift(w, min(late, len(w))) for w in want["relvol"]])
        out.setdefault("relvol_decided_late", {})[late] = both(h + x)
        print(f"relvol, decided {late} minutes after 9:45  " + "   ".join(show(stats((h + x)[k])) for k in periods.values()))
    for r in ("pair", "noise", "relvol"):
        for late in DELAYS:
            x = added([shift(w, late) for w in want[r]])
            out["late"].setdefault(r, {})[late] = both(h + x)
            print(f"{r:7s} {late:2d} min late " + "   ".join(show(stats((h + x)[k])) for k in periods.values()))
            if not late:
                on_time = x
        for share in MISSED:
            runs = [np.where(rng.random(len(h)) < share, 0, on_time) for _ in range(200)]
            print(f"{r:7s} {share:4.0%} missed  " + "   ".join(
                show({m: float(np.median([stats((h + y)[k])[m] for y in runs])) for m in ("cagr", "sharpe", "max_dd")}) for k in periods.values()))
        carried = np.r_[0, [w[-1] - 1 for w in want[r]][:-1]] * np.nan_to_num(gap)
        carried[:254] = 0
        for share in (*MISSED, 1):
            runs = [on_time + np.where(rng.random(len(h)) < share, carried, 0) for _ in range(200 if share < 1 else 1)]
            for label, pick in (("typical", 50), ("unlucky", 95)):
                one = lambda k, m: float(np.percentile([stats((h + y)[k])[m] for y in runs], pick if m == "max_dd" else 100 - pick))
                print(f"{r:7s} {share:4.0%} close missed, {label} " + "   ".join(show({m: one(k, m) for m in ("cagr", "sharpe", "max_dd")}) for k in periods.values()))
        worst = np.argsort(carried)[:3]
        out["worst_night"][r] = {"date": str(D.dates[worst[0]]), "added": round(float(carried[worst[0]]), 5)}
        print(f"{r:7s} position not 1x at the close on {np.mean([w[-1] != 1 for w in want[r][254:]]):.0%} of days; worst nights "
              + ", ".join(f"{D.dates[d]} {carried[d]:.1%}" for d in worst))
    save_stress("late_orders", out)


if __name__ == "__main__":
    main()
