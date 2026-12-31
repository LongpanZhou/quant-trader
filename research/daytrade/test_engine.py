"""Hand-computed checks of the simulator. Run: python research/daytrade/test_engine.py"""
import numpy as np

from engine import Orders, Panel, simulate

NAN = np.nan


def panel(bars, nb=390, days=1):
    """One stock 'X' with the given {minute: (o, h, l, c)}; other minutes flat at 100."""
    a = {f: np.full((days, 2, 390), 100.0) for f in ("open", "high", "low", "close")}
    for t, q in bars.items():
        for f, v in zip(a, q):
            a[f][:, 0, t] = v
    for x in a.values():
        x[:, :, nb:] = NAN
    d = np.array([f"2020-01-{i + 2:02d}" for i in range(days)])
    ones = np.ones((days, 2), bool)
    return Panel(d, np.array(["X", "Y"]), ones, ones, np.full(days, nb, np.int32), **a, volume=np.ones((days, 2, 390)))


def run(p, cost=0.0, **o):
    n = len(o["day"])
    o = {"sym": [0] * n, "weight": [1.0] * n, "side": [1] * n, **o}
    return simulate(p, Orders(**o), "2020-01-01", "2020-12-31", cost)


def close_to(a, b):
    assert abs(a - b) < 1e-9, (a, b)


def test_next_open_fill_and_close_exit():
    r = run(panel({10: (100, 100, 100, 105), 11: (102, 102, 102, 102), 389: (110, 110, 110, 108)}), day=[0], signal_bar=[10])
    close_to(r["ret"][0], 108 / 102 - 1)
    assert r["trades"]["entry_bar"][0] == 11


def test_cost_both_sides():
    r = run(panel({389: (100, 110, 100, 110)}), cost=10, day=[0], signal_bar=[5])
    close_to(r["ret"][0], 0.10 - 0.001 - 0.001 * 1.10)


def test_stop_then_gap_through_stop():
    close_to(run(panel({20: (100, 100, 94, 96)}), day=[0], signal_bar=[5], stop=[95.0])["ret"][0], -0.05)
    close_to(run(panel({20: (90, 91, 89, 90)}), day=[0], signal_bar=[5], stop=[95.0])["ret"][0], -0.10)


def test_stop_beats_target_in_the_same_bar():
    close_to(run(panel({20: (100, 110, 90, 100)}), day=[0], signal_bar=[5], stop=[95.0], target=[105.0])["ret"][0], -0.05)


def test_short_target_and_stop():
    close_to(run(panel({20: (100, 100, 90, 92)}), day=[0], signal_bar=[5], side=[-1], target=[95.0])["ret"][0], 0.05)
    close_to(run(panel({20: (100, 107, 100, 100)}), day=[0], signal_bar=[5], side=[-1], stop=[104.0])["ret"][0], -0.04)


def test_signal_exit_fills_next_open():
    r = run(panel({30: (100, 100, 100, 120), 31: (103, 103, 103, 103)}), day=[0], signal_bar=[5], exit_bar=[30])
    close_to(r["ret"][0], 0.03)


def test_trailing_stop_uses_closed_bars():
    # Peak close 110 at bar 20, trail 4 -> stop 106 from bar 21; bar 20's own low does not trigger it.
    b = {20: (100, 112, 100, 110), 21: (109, 109, 105, 105)}
    close_to(run(panel(b), day=[0], signal_bar=[5], trail=[4.0])["ret"][0], 0.06)


def test_gross_cap_cuts_and_skips():
    r = run(panel({389: (100, 110, 100, 110)}), day=[0, 0, 0], signal_bar=[5, 6, 7], weight=[0.7, 0.7, 0.7], sym=[0, 1, 0])
    assert np.allclose(r["trades"]["weight"], [0.7, 0.3])


def test_exit_frees_room_for_entry_on_the_same_bar():
    r = run(panel({}), day=[0, 0], signal_bar=[5, 30], exit_bar=[30, 9999], sym=[0, 1])
    assert np.allclose(r["trades"]["weight"], [1.0, 1.0])


def test_half_day_closes_at_bar_209():
    r = run(panel({209: (100, 100, 100, 104)}, nb=210), day=[0], signal_bar=[5])
    close_to(r["ret"][0], 0.04)
    assert r["trades"]["exit_bar"][0] == 209


def test_last_bar_signal_is_dropped_and_void_setup_skipped():
    assert len(run(panel({}), day=[0], signal_bar=[389])["trades"]["day"]) == 0
    assert len(run(panel({6: (90, 90, 90, 90)}), day=[0], signal_bar=[5], stop=[95.0])["trades"]["day"]) == 0


def test_drawdown_is_marked_inside_the_day():
    r = run(panel({50: (100, 100, 80, 80)}), day=[0], signal_bar=[5])
    close_to(r["ret"][0], 0.0)
    close_to(r["max_dd"], 0.2)


def test_truncate_hides_the_future():
    p = panel({}, days=3)
    q = p.truncate("2020-01-03", 100)
    assert len(q.dates) == 2 and np.isnan(q.close[1, 0, 101:]).all() and not np.isnan(q.close[1, 0, :101]).any()
    assert np.isnan(q.close[:, 0, 101]).tolist() == [False, True]
    assert np.isnan(q.daily("close")[1]).all()
    assert np.isnan(q.close[np.array([0, 1]), np.array([0, 0]), np.array([200, 200])]).tolist() == [False, True]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
