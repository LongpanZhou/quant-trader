"""paper.py against the backtest: replays saved sessions through the live loop with a fake broker and clock.
Run: python research/daytrade/test_paper.py"""
import contextlib
import io
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import families
import paper
import registry
from engine import FIELDS, load_panel

SESSIONS = 25  # the last ones of 2023, plus the half day before Thanksgiving
P = load_panel()
Q = P.sym("QQQ")
clock = [None]
paper.now = lambda: clock[0]
paper.wait_until = lambda t: clock.__setitem__(0, max(clock[0], t))
rows = []
paper.log = lambda **r: rows.append(r)


def day_bars(d):
    return np.stack([np.asarray(getattr(P, f)[d, Q], float) for f in FIELDS], 1)[: int(P.nbars[d])]


class Fake:
    def __init__(self, held=None):
        self.held, self.fail = dict(held or {}), 0

    def hours(self, start, end):
        return {str(x): int(n) for x, n in zip(P.dates, P.nbars) if start.isoformat() <= x <= end.isoformat()}

    def bars(self, symbol, start, end, feed):
        assert symbol == "QQQ" and end <= clock[0], "asked for bars from the future"
        out = []
        for d in np.flatnonzero((P.dates >= start.date().isoformat()) & (P.dates <= end.date().isoformat())):
            o = datetime.fromisoformat(str(P.dates[d])).replace(tzinfo=paper.NY) + timedelta(minutes=570)
            for m, b in enumerate(day_bars(d)):
                t = o + timedelta(minutes=m)
                if start <= t <= end:
                    out.append({"t": t.isoformat(), **dict(zip("ohlcv", b))})
        return out

    def equity(self):
        return 100_000.0

    def positions(self):
        return dict(self.held)

    def order(self, symbol, qty):
        if self.fail:
            self.fail -= 1
            raise paper.Rejected("test")
        self.held[symbol] = self.held.get(symbol, 0) + qty
        assert self.held[symbol] >= 0, "short"
        if not self.held[symbol]:
            del self.held[symbol]
        return 400.0


def play(d, held=None, start="09:00", fail=0, rule="noise"):
    rows.clear()
    clock[0] = datetime.fromisoformat(f"{P.dates[d]}T{start}").replace(tzinfo=paper.NY)
    api = Fake(held)
    api.fail = fail
    paper.session(api, True, rule)
    return api, [r for r in rows if r["event"] == "fill"]


def shares(d):
    return int(100_000 / day_bars(d)[0, 3])


def test_same_trades_as_backtest():
    s = registry.load("noise-area-momentum")
    o = s.signals(P, **s.PARAMS)
    half = P.day("2023-11-24")
    assert P.nbars[half] == 210
    trades = 0
    for d in [half, *range(len(P.dates) - SESSIONS, len(P.dates))]:
        # the backtest's side after every half-hourly check
        want, side = [], 0
        k = np.flatnonzero(o.day == d)
        for t in range(29, int(P.nbars[d]) - 1, 30):
            if any(o.exit_bar[i] == t for i in k):
                side = 0
            for i in k:
                if o.signal_bar[i] == t:
                    side = int(o.side[i])
            want.append(side)
        api, fills = play(d)
        assert [r["new"] for r in rows if r["event"] == "check"] == want, P.dates[d]
        n = shares(d)
        assert api.held == {"QQQ": n}, "wrong overnight position"
        position = np.cumsum([f["qty"] for f in fills])
        steps = [n * (1 + x) for x in [0, *want, 0]]
        assert position.tolist() == [x for i, x in enumerate(steps) if i == 0 or x != steps[i - 1]], P.dates[d]
        trades += len(k)
    assert trades > 10
    print(f"   {SESSIONS + 1} sessions, {trades} trades identical")


def test_drive_same_trades_as_backtest():
    half, yes = P.day("2023-11-24"), 0
    minutes, move = paper.RULES["drive"][1]
    data = type("D", (), {})()
    for d in [half, *range(len(P.dates) - SESSIONS, len(P.dates))]:
        b = day_bars(d)
        data.n, data.q, data.open = {d: len(b)}, {d: b.T}, {d: b[0, 0]}
        want = 2 * families.drive(data, d, minutes, move)
        n = shares(d)
        api, fills = play(d, {"QQQ": n}, rule="drive")
        path = np.r_[1, want[:-1], 1] * n     # overnight, after each minute's close, overnight again
        steps = path[1:][np.diff(path) != 0]
        assert (n + np.cumsum([f["qty"] for f in fills])).tolist() == steps.tolist(), P.dates[d]
        assert api.held == {"QQQ": n}
        yes += want[-1] > 0
    assert 3 < yes < SESSIONS
    print(f"   {SESSIONS + 1} sessions identical, {yes} with a position")


def test_drive_started_late_or_with_failed_orders():
    api, fills = play(LAST, {"QQQ": 7}, start="12:10", rule="drive")
    assert [f["why"] for f in fills] == ["close"] and api.held == {"QQQ": fills[0]["qty"] + 7}
    for fail in (1, 2):
        api, _ = play(LAST, {"QQQ": 1}, fail=fail, rule="drive")
        assert api.held == {"QQQ": shares(LAST)} and any(r["event"] == "error" for r in rows)


LAST = len(P.dates) - 1


def test_wrong_overnight_position_is_fixed_at_the_open():
    n = shares(LAST)
    _, fills = play(LAST, {"QQQ": 2 * n})
    assert fills[0]["why"] == "core" and fills[0]["qty"] == -n


def test_failed_orders_are_made_up_later():
    for fail in (1, 2):
        api, _ = play(LAST, {"QQQ": 1}, fail=fail)
        assert api.held == {"QQQ": shares(LAST)} and any(r["event"] == "error" for r in rows)


def test_late_restart():
    api, fills = play(LAST, {"QQQ": 2 * shares(LAST)}, start="12:10")
    assert all(f["why"] != "core" for f in fills) and abs(api.held["QQQ"] - shares(LAST)) <= 5
    assert next(r for r in rows if r["event"] == "check")["side"] == 1
    _, fills = play(LAST, start="12:10")
    assert fills[0]["why"] == "core" and fills[0]["qty"] > 0


def test_closed_day_and_foreign_positions():
    clock[0] = datetime(2023, 12, 25, 9, tzinfo=paper.NY)
    paper.session(Fake(), True)
    try:
        play(LAST, {"AAPL": 1})
    except SystemExit:
        return
    raise AssertionError("traded in a shared account")


def test_fees():
    assert paper.fees(100, 600.0) == 0.01                 # 100 x 0.000008, rounded up
    assert paper.fees(-100, 600.0) == 1.26                # 60,000 x 0.0000206 + 0.0195 + 0.0008 = 1.2563
    assert paper.fees(-1_000_000, 1.0) == round(20.60 + 9.79 + 8.00, 2)


def test_practice_account_buys_at_the_ask_and_sells_at_the_bid():
    api = object.__new__(paper.DryRun)
    api.call = lambda method, url: {"quote": {"bp": 99.0, "ap": 101.0}}
    assert api.order("QQQ", 10) == 101.0 and api.order("QQQ", -10) == 99.0
    assert api.equity() == 100_000 - 20 and api.positions() == {}
    api.call = lambda method, url: {"quote": {"bp": 99.0, "ap": 0}}
    try:
        api.order("QQQ", 1)
    except paper.Rejected:
        return
    raise AssertionError("traded without an ask price")


def test_report_takes_fees_off():
    class Daily:
        def bars(self, symbol, start, end, feed, timeframe):
            return [{"t": f"2027-01-0{d}T05:00:00Z", "c": c} for d, c in ((4, 100.0), (5, 110.0), (6, 99.0))]

    clock[0] = datetime(2027, 1, 7, 9, tzinfo=paper.NY)
    day = lambda d, e: {"event": "day", "date": f"2027-01-0{d}", "equity": e, "qqq": 1.0}
    fill = lambda why, cost: {"event": "fill", "why": why, "fee": 1.0, "cost_bp": cost}
    log_rows = [fill("core", 50.0), day(4, 101), fill("signal", 1.0), day(5, 122), fill("close", 3.0), day(6, 111)]
    out, log = io.StringIO(), paper.LOG
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(out):
        paper.LOG = Path(t) / "paper.jsonl"
        paper.LOG.write_text("\n".join(map(json.dumps, log_rows)))
        paper.report(Daily())
    paper.LOG = log
    rule, qqq, last = out.getvalue().splitlines()
    assert "8.00%" in rule and "10.00%" in rule, rule      # 100, 120, 108 after fees
    assert "-1.00%" in qqq and "10.00%" in qqq, qqq
    assert "average cost 2.00 bp" in last and "$3.00 fees" in last, last


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
