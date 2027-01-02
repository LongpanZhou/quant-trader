"""Checks of short positions and their costs, against hand-computed numbers.

    python research/test_short.py
"""
import numpy as np
import pandas as pd

import bt

SLIP = 1e-4


def bars(*stamps):
    return pd.DatetimeIndex(stamps, tz="America/New_York")


def run(ts, px, w, **kw):
    px = np.asarray(px, float).reshape(len(ts), -1)
    return bt.simulate(ts, px, px, np.asarray(w, float).reshape(len(ts), -1), start_equity=100_000.0, **kw)


def close(a, b, tol=1e-6):
    assert abs(a - b) < tol, (a, b)


def test_one_day_short_pays_both_sides_and_no_borrow_fee():
    r = run(bars("2024-01-03 15:29", "2024-01-03 15:30", "2024-01-03 15:59"), [100, 100, 99], [-1, 0, 0])
    close(r["equity"][-1], 100_000 + 1000 * (100 * (1 - SLIP) - 99 * (1 + SLIP)))
    assert r["fills"] == 2 and r["borrow_fees"] == 0


def test_weekend_costs_three_days():
    r = run(bars("2024-01-05 15:58", "2024-01-05 15:59", "2024-01-08 09:30"), [100, 100, 100], [-1, -1, -1])
    close(r["borrow_fees"], 1.02 * 100_000 * bt.BORROW_RATE * 3 / 360)
    close(r["equity"][-1], 100_000 - 1000 * 100 * SLIP - r["borrow_fees"])


def test_rising_price_loses_and_account_stops_at_zero():
    r = run(bars("2024-01-03 10:00", "2024-01-03 10:01", "2024-01-03 10:02", "2024-01-03 10:03"), [100, 100, 160, 90], [-2, -2, -2, -2])
    assert r["equity"][2] == 0 and r["equity"][3] == 0


def test_reversal_from_long_to_short():
    r = run(bars("2024-01-03 10:00", "2024-01-03 10:01", "2024-01-03 10:02"), [100, 100, 100], [1, -1, -1], fill_log=True)
    assert [x["side"] for x in r["fills_log"]] == ["buy", "sell"]
    close(r["fills_log"][1]["notional"] / r["fills_log"][0]["notional"], 2, 1e-3)


def test_short_proceeds_do_not_pay_for_purchases():
    ts = bars("2024-01-03 10:00", "2024-01-03 10:01")
    r = run(ts, [[100, 50], [100, 50]], [[-1, 1], [-1, 1]], fill_log=True)
    bought = sum(x["notional"] for x in r["fills_log"] if x["side"] == "buy")
    assert 99_900 < bought <= 100_000


def test_long_only_is_unchanged():
    rng = np.random.default_rng(0)
    n = 3000
    ts = pd.date_range("2024-01-03 09:30", periods=n, freq="37min", tz="America/New_York")
    o = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, (n, 3)), axis=0))
    c = o * np.exp(rng.normal(0, 0.002, (n, 3)))
    w = rng.dirichlet([1, 1, 1, 1], n)[:, :3] * (rng.random((n, 3)) > 0.3)
    w = np.repeat(w[::7], 7, axis=0)[:n]
    a, b = bt.simulate_python(ts, o, c, w), bt.simulate_signed(ts, o, c, w)
    assert a["fills"] == b["fills"]
    np.testing.assert_allclose(a["equity"], b["equity"], rtol=1e-11)


def test_limits():
    ts = bars("2024-01-03 10:00", "2024-01-03 10:01")
    try:
        run(ts, [100, 100], [-2.5, -2.5])
    except ValueError:
        return
    raise AssertionError("a short above the limit was accepted")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
