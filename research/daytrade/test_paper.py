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
import families6
import paper
import registry
import round6
from engine import FIELDS, load_panel

SESSIONS = 25  # the last ones of 2023, plus the half day before Thanksgiving
P = load_panel()
Q = P.sym("QQQ")
clock = [None]
really_wait = paper.wait_until
paper.now = lambda: clock[0]
paper.wait_until = lambda t: clock.__setitem__(0, max(clock[0], t))
rows, real_log = [], paper.log
paper.log = lambda **r: rows.append(r)


def day_bars(d):
    return np.stack([np.asarray(getattr(P, f)[d, Q], float) for f in FIELDS], 1)[: int(P.nbars[d])]


class Fake:
    def __init__(self, held=None):
        self.held, self.fail, self.power, self.dark, self.no_volume = dict(held or {}), 0, 1e9, None, False

    def hours(self, start, end):
        return {str(x): int(n) for x, n in zip(P.dates, P.nbars) if start.isoformat() <= x <= end.isoformat()}

    def bars(self, symbol, start, end, feed):
        assert symbol == "QQQ" and end <= clock[0], "asked for bars from the future"
        if self.dark and feed == "iex" and self.dark[0] <= f"{clock[0]:%H:%M}" < self.dark[1]:
            raise paper.Rejected("no data")
        assert feed == "iex" or end <= clock[0] - timedelta(minutes=16), "whole-market data is free only after 15 minutes"
        if self.no_volume and feed == "sip" and end.date() == clock[0].date() and end.hour:
            raise paper.Rejected("no whole-market data")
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
        return qty, 400.0

    def buying_power(self):
        return self.power

    def open_orders(self):
        return 0


def play(d, held=None, start="09:00", fail=0, rule="noise", power=1e9, dark=None, no_volume=False):
    rows.clear()
    clock[0] = datetime.fromisoformat(f"{P.dates[d]}T{start}").replace(tzinfo=paper.NY)
    api = Fake(held)
    api.fail, api.power, api.dark, api.no_volume = fail, power, dark, no_volume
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


def waited(want):
    """The backtest's 9:45 decision, taken at 10:01."""
    late = paper.RELVOL_AT - paper.DRIVE_MINUTES
    return np.r_[np.ones(late), want[:-late]]


def test_relvol_same_trades_as_backtest():
    data, seen = type("D", (), {})(), set()
    first = np.array([day_bars(d)[:15, 4].sum() for d in range(len(P.dates))])
    for d in [P.day("2023-11-24"), *range(len(P.dates) - SESSIONS, len(P.dates))]:
        b = day_bars(d)
        data.n, data.q, data.open, data.relvol = {d: len(b)}, {d: b.T}, {d: b[0, 0]}, {d: first[d] / first[d - 14: d].mean()}
        want = waited(families6.relvol(data, d, *paper.RULES6["relvol"][1]))
        n = shares(d)
        api, fills = play(d, {"QQQ": n}, rule="relvol")
        path = np.r_[1, want[:-1], 1] * n
        assert (n + np.cumsum([f["qty"] for f in fills])).tolist() == path[1:][np.diff(path) != 0].tolist(), P.dates[d]
        assert api.held == {"QQQ": n}
        seen.add(float(want[-1]))
    assert seen == {0.0, 1.0, 2.0}
    print(f"   {SESSIONS + 1} sessions identical")


def pair_path(d, first):
    """Wanted position after each minute's close, from the backtest's own functions."""
    b, side, noise = day_bars(d), 0, np.zeros(int(P.nbars[d]))
    past = paper.prepare([day_bars(x) for x in range(d - paper.LOOKBACK, d)])
    for t in range(29, len(b), 30):
        side = paper.next_side(b[0, 0], b[: t + 1, 3], paper.vwap(b[: t + 1]), past["noise"][t], past["prev"], side)
        noise[t: t + 30] = side
    data = type("D", (), {})()
    data.n, data.q, data.open, data.relvol = {d: len(b)}, {d: b.T}, {d: b[0, 0]}, {d: first[d] / first[d - 14: d].mean()}
    return round6.pair({"noise": [1 + noise], "relvol": [waited(families6.relvol(data, d, *paper.RULES6["relvol"][1]))]})[0]


def test_pair_same_trades_as_backtest():
    seen, first = set(), np.array([day_bars(d)[:15, 4].sum() for d in range(len(P.dates))])
    for d in [P.day("2023-11-24"), *range(len(P.dates) - SESSIONS, len(P.dates))]:
        want, n = pair_path(d, first), shares(d)
        api, fills = play(d, {"QQQ": n}, rule="pair")
        path = (np.r_[1, want[:-1], 1] * n).astype(int)
        assert (n + np.cumsum([f["qty"] for f in fills])).tolist() == path[1:][np.diff(path) != 0].tolist(), P.dates[d]
        assert api.held == {"QQQ": n}
        seen |= set(want)
        # restarted at 12:10 from whatever it held: from the next check on it is where it would have been
        i = next((k for k in range(180, len(want) - 1, 30)), None)
        if i:
            api, late = play(d, {"QQQ": int(n * want[159])}, start="12:10", rule="pair")
            checks = [r for r in rows if r["event"] == "check"]
            assert checks[0]["minute"] == 180 and checks[0]["new"] == want[179] - 1, P.dates[d]
    assert len(seen) >= 4
    print(f"   {SESSIONS + 1} sessions identical, positions {sorted(float(x) for x in seen)}")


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


def test_missing_volume_does_not_stop_the_other_half():
    moved = 0
    for d in range(len(P.dates) - SESSIONS, len(P.dates)):
        play(d, {"QQQ": shares(d)})
        noise = {r["minute"]: r["new"] for r in rows if r["event"] == "check"}
        api, _ = play(d, {"QQQ": shares(d)}, rule="pair", no_volume=True)
        half = {r["minute"]: r["new"] for r in rows if r["event"] == "check"}
        assert half == {m: x / 2 for m, x in noise.items()} and api.held == {"QQQ": shares(d)}, P.dates[d]
        assert any("still unknown" in r.get("error", "") for r in rows)
        moved += any(noise.values())
    assert moved > 5
    api, fills = play(LAST, {"QQQ": shares(LAST)}, rule="relvol", no_volume=True)
    assert not fills and api.held == {"QQQ": shares(LAST)}


def test_opening_volume_catches_up_until_1130():
    """Off at 10:01: the same decision half an hour later, never twice, and none after 11:30."""
    decided = 0
    for d in range(len(P.dates) - SESSIONS, len(P.dates)):
        n = shares(d)
        play(d, {"QQQ": n}, rule="relvol")
        want = next(r["new"] for r in rows if r["event"] == "check")
        for start, minute in (("10:20", 60), ("10:50", 90), ("11:20", 120)):
            api, fills = play(d, {"QQQ": n}, start=start, rule="relvol")
            assert [(r["minute"], r["new"]) for r in rows if r["event"] == "check"] == [(minute, want)], P.dates[d]
            moved = [f["why"] for f in fills if abs(f["qty"]) > n // 20]      # a late start may correct N by a few shares
            assert moved == (["signal", "close"] if want else []) and abs(api.held["QQQ"] - n) <= n // 20, P.dates[d]
        api, fills = play(d, {"QQQ": n}, start="11:40", rule="relvol")
        assert not any(r["event"] == "check" for r in rows) and all(f["why"] == "close" and abs(f["qty"]) <= n // 20 for f in fills)
        decided += want != 0
    assert 3 < decided < SESSIONS
    # restarted while already at 2N on a day that says so: at most a few shares move
    d = next(d for d in range(len(P.dates) - SESSIONS, len(P.dates)) if play(d, {"QQQ": shares(d)}, rule="relvol")[1] and any(r.get("new") == 1 for r in rows))
    _, fills = play(d, {"QQQ": 2 * shares(d)}, start="10:20", rule="relvol")
    assert all(abs(f["qty"]) <= shares(d) // 10 for f in fills if f["why"] != "close"), fills


def test_a_sleeping_computer_is_reported():
    rows.clear()
    clock[0] = datetime(2023, 12, 27, 12, tzinfo=paper.NY)
    nap, paper.time.sleep = paper.time.sleep, lambda s: clock.__setitem__(0, clock[0] + timedelta(seconds=s, minutes=16 if not rows else 0))
    try:
        really_wait(clock[0] + timedelta(minutes=30))
    finally:
        paper.time.sleep = nap
    assert [r["error"] for r in rows] == ["the computer was asleep for 16 minutes; checks in that time were missed"]
    # the same call through the real log: kept in the file only when orders are sent
    old, paper.LOG = paper.LOG, Path(tempfile.mkdtemp()) / "log.jsonl"
    try:
        for paper.SENT in (False, True):
            with contextlib.redirect_stdout(io.StringIO()):
                real_log(**rows[0])
            assert paper.LOG.exists() == paper.SENT
        assert json.loads(paper.LOG.read_text(encoding="utf-8"))["event"] == "error"
    finally:
        paper.LOG, paper.SENT = old, False


def drive_day():
    """A recent session on which the drive wants the double position."""
    minutes, move = paper.RULES["drive"][1]
    return next(d for d in range(LAST, 0, -1) if day_bars(d)[minutes - 1, 3] / day_bars(d)[0, 0] - 1 > move)


def test_price_outage_at_the_close_does_not_block_the_order():
    d = drive_day()
    api, fills = play(d, {"QQQ": shares(d)}, rule="drive", dark=("15:58", "16:30"))
    assert api.held == {"QQQ": shares(d)} and fills[-1]["why"] == "close" and fills[-1]["cost_bp"] is None


def test_drive_order_is_retried_and_limited_to_buying_power():
    d = drive_day()
    n = shares(d)
    rows.clear()
    clock[0] = datetime.fromisoformat(f"{P.dates[d]}T09:00").replace(tzinfo=paper.NY)
    api = Fake({"QQQ": n})
    place, bad = api.order, [2]

    def order(symbol, qty):
        if qty > n and bad[0]:
            bad[0] -= 1
            raise paper.Rejected("busy")
        return place(symbol, qty)

    api.order = order
    paper.session(api, True, "drive")
    assert max(np.cumsum([n] + [r["qty"] for r in rows if r["event"] == "fill"])) == 2 * n
    api, fills = play(d, {"QQQ": n}, rule="drive", power=1.5 * n * day_bars(d)[14, 3])
    assert n < fills[1]["qty"] < 1.5 * n and api.held == {"QQQ": n}


def test_old_prices_are_refused():
    api = Fake({"QQQ": shares(LAST)})
    whole = api.bars
    api.bars = lambda s, a, b, feed: whole(s, a, b, feed)[: 9 if feed == "iex" and f"{clock[0]:%H:%M}" < "10:00" else None]
    rows.clear()
    clock[0] = datetime.fromisoformat(f"{P.dates[LAST]}T09:00").replace(tzinfo=paper.NY)
    paper.session(api, True, "drive")
    assert not [r for r in rows if r["event"] == "check"] and api.held == {"QQQ": shares(LAST)}


def broker(script):
    """Alpaca with a fake connection: script[method] is a list of answers; an exception is raised."""
    api, calls = object.__new__(paper.Alpaca), []

    def call(method, url, body=None):
        calls.append((method, url))
        x = script[method].pop(0) if len(script[method]) > 1 else script[method][0]
        if isinstance(x, Exception):
            raise x
        return x

    api.call = call
    return api, calls


def test_order_states():
    paper.time.sleep, sleep = (lambda s: None), paper.time.sleep
    order = lambda status, q=0: {"id": "1", "status": status, "filled_qty": str(q), "filled_avg_price": "400"}
    api, calls = broker({"POST": [paper.Rejected("422 duplicate")], "GET": [order("filled", 7)]})
    assert api.order("QQQ", -7) == (-7, 400.0) and "client_order_id=dt-QQQ" in calls[1][1]     # lost answer
    api, calls = broker({"POST": [order("new")], "GET": [order("partially_filled", 3)] * 20 + [order("canceled", 3)], "DELETE": [None]})
    assert api.order("QQQ", 7) == (3, 400.0) and sum(m == "DELETE" for m, _ in calls) == 1     # partial fill is reported
    api, calls = broker({"POST": [order("new")], "GET": [order("new")] * 19 + [order("filled", 7)]})
    assert api.order("QQQ", 7) == (7, 400.0) and not any(m == "DELETE" for m, _ in calls)      # filled on the last look
    api, _ = broker({"POST": [order("rejected")], "GET": [order("rejected")]})
    try:
        api.order("QQQ", 7)
    except paper.Rejected:
        paper.time.sleep = sleep
        return
    raise AssertionError("a rejected order passed as filled")


def test_fees():
    assert paper.fees(100, 600.0) == 0.01                 # 100 x 0.000008, rounded up
    assert paper.fees(-100, 600.0) == 1.26                # 60,000 x 0.0000206 + 0.0195 + 0.0008 = 1.2563
    assert paper.fees(-1_000_000, 1.0) == round(20.60 + 9.79 + 8.00, 2)


def test_practice_account_buys_at_the_ask_and_sells_at_the_bid():
    api = object.__new__(paper.DryRun)
    api.call = lambda method, url: {"quote": {"bp": 99.0, "ap": 101.0}}
    assert api.order("QQQ", 10) == (10, 101.0) and api.order("QQQ", -10) == (-10, 99.0)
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
