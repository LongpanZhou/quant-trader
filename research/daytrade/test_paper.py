"""paper.py against the backtest: replays saved sessions through the live loop with a fake broker and clock.
Run: python research/daytrade/test_paper.py"""
import contextlib
import io
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import paper
import registry
from engine import FIELDS, load_panel

SESSIONS = 25  # the last ones of 2023, plus the half day before Thanksgiving
P = load_panel()
S = {x: P.sym(x) for x in ("QQQ", "TQQQ")}
clock = [None]
paper.now = lambda: clock[0]
paper.wait_until = lambda t: clock.__setitem__(0, max(clock[0], t))
rows = []
paper.log = lambda **r: rows.append(r)


def day_bars(symbol, d):
    return np.stack([np.asarray(getattr(P, f)[d, S[symbol]], float) for f in FIELDS], 1)[: int(P.nbars[d])]


class Fake:
    def __init__(self, held=None):
        self.held, self.fail = dict(held or {}), 0

    def hours(self, start, end):
        return {str(x): int(n) for x, n in zip(P.dates, P.nbars) if start.isoformat() <= x <= end.isoformat()}

    def bars(self, symbol, start, end, feed):
        assert end <= clock[0], "asked for bars from the future"
        out = []
        for d in np.flatnonzero((P.dates >= start.date().isoformat()) & (P.dates <= end.date().isoformat())):
            o = datetime.fromisoformat(str(P.dates[d])).replace(tzinfo=paper.NY) + timedelta(minutes=570)
            for m, b in enumerate(day_bars(symbol, d)):
                t = o + timedelta(minutes=m)
                if start <= t <= end:
                    out.append({"t": t.isoformat(), **dict(zip("ohlcv", b))})
        return out

    def equity(self):
        return 100_000.0

    def positions(self):
        return dict(self.held)

    def order(self, symbol, qty):
        if symbol == "TQQQ" and self.fail:
            self.fail -= 1
            raise paper.Rejected("test")
        before = self.held.pop(symbol, 0)
        assert before * (before + qty) >= 0, "order flips the position through zero"
        if before + qty:
            self.held[symbol] = before + qty
        return 1.0


def play(d, held=None, start="09:00", fail=0):
    rows.clear()
    clock[0] = datetime.fromisoformat(f"{P.dates[d]}T{start}").replace(tzinfo=paper.NY)
    api = Fake(held)
    api.fail = fail
    paper.session(api, True)
    return api, [r for r in rows if r["event"] == "fill" and r["symbol"] == "TQQQ"]


def test_same_trades_as_backtest():
    s = registry.load("noise-area-tqqq")
    o = s.signals(P, **s.PARAMS)
    half = P.day("2023-11-24")
    assert P.nbars[half] == 210
    trades = 0
    for d in [half, *range(len(P.dates) - SESSIONS, len(P.dates))]:
        checks = {}
        want, k = [], np.flatnonzero(o.day == d)
        for i in k:
            want.append((int(o.signal_bar[i]) + 1, int(o.side[i])))
            if o.exit_bar[i] < 9999:
                want.append((int(o.exit_bar[i]) + 1, 0))
        api, fills = play(d)
        side = 0
        for r in rows:
            if r["event"] == "check" and r["new"] != r["side"]:
                if r["side"] and r["new"]:
                    checks.setdefault(r["minute"], []).append(0)
                checks.setdefault(r["minute"], []).append(r["new"])
        got = [(m, x) for m, xs in checks.items() for x in xs]
        assert sorted(got) == sorted(want), (P.dates[d], got, want)
        assert set(api.held) == {"QQQ"}, "TQQQ held overnight"
        entries = [f["qty"] for f in fills if f["why"] == "signal"]
        if len(k):
            price = day_bars("TQQQ", d)[int(o.signal_bar[k[0]]), 3]
            assert abs(entries[0]) == int(0.5 * o.weight[k[0]] * 100_000 / price), "size"
        trades += len(k)
    assert trades > 10
    print(f"   {SESSIONS + 1} sessions, {trades} trades identical")


def test_leftover_tqqq_is_closed_before_the_first_check():
    _, fills = play(len(P.dates) - 1, {"TQQQ": 50})
    assert fills[0]["why"] == "left over" and fills[0]["qty"] == -50


def test_failed_opening_order_does_not_stop_the_session():
    api, _ = play(len(P.dates) - 1, {"TQQQ": 50}, fail=1)
    assert rows[-1]["event"] == "day" and "TQQQ" not in api.held


def test_midday_restart_keeps_the_position_until_a_check():
    api, fills = play(len(P.dates) - 1, {"QQQ": 200, "TQQQ": 50}, start="12:10")
    assert all(f["why"] != "left over" for f in fills) and set(api.held) == {"QQQ"}


def test_failed_close_is_retried():
    api, _ = play(len(P.dates) - 1, {"QQQ": 200, "TQQQ": 50}, start="15:45", fail=2)
    assert set(api.held) == {"QQQ"} and sum(r["event"] == "error" for r in rows) == 2


def test_closed_day_and_foreign_positions():
    clock[0] = datetime(2023, 12, 25, 9, tzinfo=paper.NY)
    paper.session(Fake(), True)
    try:
        play(len(P.dates) - 1, {"AAPL": 1})
    except SystemExit:
        return
    raise AssertionError("traded in a shared account")


def test_report_compares_with_dividends_included():
    class Daily:
        def bars(self, symbol, start, end, feed, timeframe, adjustment):
            assert (symbol, timeframe, adjustment) == ("QQQ", "1Day", "all")
            return [{"t": f"2027-01-0{d}T05:00:00Z", "c": c} for d, c in ((4, 100.0), (5, 110.0), (6, 99.0))]

    clock[0] = datetime(2027, 1, 7, 9, tzinfo=paper.NY)
    days = [{"event": "day", "date": f"2027-01-0{d}", "equity": e, "qqq": 1.0} for d, e in ((4, 100), (5, 120), (6, 108))]
    fills = [{"event": "fill", "symbol": "TQQQ", "slippage_bp": x} for x in (1.0, 3.0)]
    out, log = io.StringIO(), paper.LOG
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(out):
        paper.LOG = Path(t) / "paper.jsonl"
        paper.LOG.write_text("\n".join(map(json.dumps, days + fills)))
        paper.report(Daily())
    paper.LOG = log
    rule, qqq, last = out.getvalue().splitlines()
    assert "8.00%" in rule and "10.00%" in rule, rule      # up 20%, down 10%
    assert "-1.00%" in qqq and "10.00%" in qqq, qqq
    assert "average slippage 2.00 bp" in last, last


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
