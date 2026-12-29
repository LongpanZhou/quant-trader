"""Paper trade "QQQ held + noise-area-tqqq at half size" (overlay.py) on an Alpaca PAPER account.

    python research/daytrade/paper.py            # dry run: real prices, no orders
    python research/daytrade/paper.py --send     # sends orders to the paper account
    python research/daytrade/paper.py --report   # results so far against holding QQQ

Start it before 9:31 New York on each trading day and leave it running: it trades that one session and
exits after the close. Keys: APCA_API_KEY_ID and APCA_API_SECRET_KEY of a paper account used for nothing else.

* 9:31: bring QQQ to 100% of equity (whole shares). It stays on overnight.
* Every half hour from 10:00: the noise-area-tqqq rule, at half its size. All TQQQ is closed a minute
  before the bell.
* Restarting during the session is safe: the position is read from the account. TQQQ found before the
  first check of the day is left over from a crash and is closed.
* Live bars come from IEX, the free real-time feed, with about 2-3% of US volume. The backtest used all exchanges,
  so VWAP, and now and then a signal, can differ. Every fill is logged next to the price the backtest assumes.
* On a Mac it keeps the machine from idling to sleep while it runs. Closing the lid still puts it to sleep.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

import registry
from engine import ROOT

# Hard-wired to the PAPER endpoint: this program can never place live orders.
TRADE = "https://paper-api.alpaca.markets/v2"
BARS = "https://data.alpaca.markets/v2/stocks/{}/bars"
NY = ZoneInfo("America/New_York")
LOG = ROOT / "data" / "daytrade" / "paper.jsonl"
SIZE = 0.5
RULE = registry.load("noise-area-tqqq")
LOOKBACK, BAND, EVERY, VOL_TARGET = (RULE.PARAMS[k] for k in ("lookback", "band", "every", "vol_target"))


# ------------------------------------------------------------------ the rule

def next_side(o: float, c: np.ndarray, vwap: float, noise: float, prev: float, side: int) -> int:
    """Side to hold after the check on the last bar of `c`: +1, 0 or -1. Same logic as strategy.py."""
    up, dn, x = max(o, prev) * (1 + noise), min(o, prev) * (1 - noise), c[-1]
    if side and (x < max(up, vwap) if side > 0 else x > min(dn, vwap)):
        side = 0
    if not side:
        side = 1 if x > up and x > vwap else -1 if x < dn and x < vwap else 0
    return side


def vwap(day: np.ndarray) -> float:
    """`day` is (minute, [open, high, low, close, volume])."""
    v = day[:, 4].sum()
    typical = day[:, 1:4].mean(axis=1)
    return float((typical * day[:, 4]).sum() / v) if v > 0 else float(typical[-1])


def prepare(days: list[np.ndarray]) -> dict:
    """What the rule needs from past sessions, oldest first."""
    if len(days) < LOOKBACK:
        raise SystemExit(f"need {LOOKBACK} past sessions, got {len(days)}")
    move = np.full((LOOKBACK, 390), np.nan)
    for i, d in enumerate(days[-LOOKBACK:]):
        move[i, : len(d)] = np.abs(d[:, 3] / d[0, 0] - 1)
    close = np.array([d[-1, 3] for d in days[-15:]])
    vol = float((close[1:] / close[:-1] - 1).std(ddof=1))
    return {"noise": BAND * np.nanmean(move, axis=0), "prev": float(close[-1]),
            "weight": SIZE * min(RULE.MAX_GROSS, VOL_TARGET / vol / RULE.LEVERAGE)}


# ------------------------------------------------------------------ Alpaca

class Rejected(Exception):
    pass


class Alpaca:
    def __init__(self):
        key, secret = os.environ.get("APCA_API_KEY_ID"), os.environ.get("APCA_API_SECRET_KEY")
        if not key or not secret:
            raise SystemExit("set APCA_API_KEY_ID and APCA_API_SECRET_KEY (paper account) in the environment")
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret, "Content-Type": "application/json"}

    def call(self, method: str, url: str, body: dict | None = None):
        data = json.dumps(body).encode() if body else None
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, data=data, headers=self.headers, method=method)
                with urllib.request.urlopen(req, timeout=20) as r:
                    return json.loads(r.read() or b"null")
            except urllib.error.HTTPError as e:
                if e.code != 429 and e.code < 500:
                    raise Rejected(f"HTTP {e.code}: {e.read()[:300]!r}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            time.sleep(2 * (attempt + 1))  # retrying an order is safe: client_order_id is unique
        raise Rejected(f"no answer from {url.split('?')[0]}")

    def hours(self, start, end) -> dict[str, int]:
        """{date: minutes in the session} from the exchange calendar."""
        minutes = lambda t: int(t[:2]) * 60 + int(t[3:5])
        return {x["date"]: minutes(x["close"]) - minutes(x["open"])
                for x in self.call("GET", f"{TRADE}/calendar?start={start}&end={end}")}

    def bars(self, symbol: str, start: datetime, end: datetime, feed: str, timeframe: str = "1Min",
             adjustment: str = "split") -> list[dict]:
        q = {"timeframe": timeframe, "start": start.isoformat(), "end": end.isoformat(), "feed": feed,
             "adjustment": adjustment, "limit": 10000, "sort": "asc"}
        out = []
        while True:
            r = self.call("GET", BARS.format(symbol) + "?" + urllib.parse.urlencode(q))
            out += r.get("bars") or []
            if not r.get("next_page_token"):
                return out
            q["page_token"] = r["next_page_token"]

    def equity(self) -> float:
        return float(self.call("GET", f"{TRADE}/account")["equity"])

    def positions(self) -> dict[str, int]:
        return {p["symbol"]: int(float(p["qty"])) for p in self.call("GET", f"{TRADE}/positions")}

    def order(self, symbol: str, qty: int) -> float:
        """Market order for `qty` shares (negative = sell). Returns the average fill price."""
        o = self.call("POST", f"{TRADE}/orders", {
            "symbol": symbol, "qty": str(abs(qty)), "side": "buy" if qty > 0 else "sell", "type": "market",
            "time_in_force": "day", "client_order_id": f"dt-{symbol}-{time.time_ns()}"})
        for _ in range(30):
            if o["status"] == "filled":
                return float(o["filled_avg_price"])
            if o["status"] in ("canceled", "expired", "rejected"):
                break
            time.sleep(1)
            o = self.call("GET", f"{TRADE}/orders/{o['id']}")
        else:
            self.call("DELETE", f"{TRADE}/orders/{o['id']}")  # must not fill later and double up
        raise Rejected(f"{symbol} order for {qty} shares not filled: {o['status']}")


class DryRun(Alpaca):
    """Real prices, pretend account."""
    cash, held = 100_000.0, None

    def equity(self):
        return self.cash

    def positions(self):
        return dict(self.held or {})

    def order(self, symbol, qty):
        self.held = self.positions()
        self.held[symbol] = self.held.get(symbol, 0) + qty
        self.held = {s: q for s, q in self.held.items() if q}
        return float("nan")


# ------------------------------------------------------------------ one session

def grid(bars: list[dict], day: str, minutes: int) -> np.ndarray:
    """Bars of one session as (minute, 5). A minute without a trade repeats the last close, volume 0."""
    out = np.full((minutes, 5), np.nan)
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        m = t.hour * 60 + t.minute - 570
        if t.date().isoformat() == day and 0 <= m < minutes:
            out[m] = [b[k] for k in "ohlcv"]
    if np.isnan(out[:, 3]).all():
        raise Rejected(f"no prices for {day}")
    last = out[np.flatnonzero(~np.isnan(out[:, 3]))[0], 0]
    for m in range(minutes):
        if np.isnan(out[m, 3]):
            out[m] = [last, last, last, last, 0]
        last = out[m, 3]
    return out


def now() -> datetime:
    return datetime.now(NY)


def wait_until(t: datetime) -> None:
    while (left := (t - now()).total_seconds()) > 0:
        time.sleep(min(left, 30))


def log(**row) -> None:
    row = {"time": now().isoformat(timespec="seconds"), **row}
    print(json.dumps(row), flush=True)
    if row["sent"]:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")


def history(api, today) -> tuple[list[np.ndarray], int]:
    """Past QQQ sessions, and today's length in minutes (0 = closed)."""
    hours = api.hours(today - timedelta(days=LOOKBACK * 7 // 5 + 25), today)
    past = [d for d in hours if d < today.isoformat()][-LOOKBACK - 1:]
    start = datetime.fromisoformat(past[0]).replace(tzinfo=NY)
    by_day: dict[str, list] = {}
    for b in api.bars("QQQ", start, datetime.combine(today, datetime.min.time(), NY), "sip"):
        day = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).date().isoformat()
        by_day.setdefault(day, []).append(b)
    return [grid(by_day.get(d, []), d, hours[d]) for d in past], hours.get(today.isoformat(), 0)


def trade(api, sent: bool, why: str, symbol: str, qty: int, expected: float) -> None:
    price = api.order(symbol, qty)
    log(sent=sent, event="fill", why=why, symbol=symbol, qty=qty, expected=round(expected, 4), price=price,
        slippage_bp=round((price / expected - 1) * np.sign(qty) * 1e4, 2) if sent else None)


def session(api, sent: bool) -> None:
    today = now().date()
    days, minutes = history(api, today)
    if not minutes:
        print("The market is closed today.")
        return
    past = prepare(days)
    opened = datetime.combine(today, datetime.min.time(), NY) + timedelta(minutes=570)
    if now() >= opened + timedelta(minutes=minutes - 1):
        print("Today's session is over.")
        return
    if other := set(api.positions()) - {"QQQ", "TQQQ"}:
        raise SystemExit(f"use a paper account of its own; this one also holds {', '.join(sorted(other))}")

    def today_bars(symbol: str, m: int) -> np.ndarray:
        """The first m minutes of the session."""
        return grid(api.bars(symbol, opened, opened + timedelta(minutes=m - 1), "iex"), today.isoformat(), m)

    def close_tqqq(why: str, m: int) -> None:
        if qty := api.positions().get("TQQQ", 0):
            trade(api, sent, why, "TQQQ", -qty, today_bars("TQQQ", m)[-1, 3])

    wait_until(opened + timedelta(minutes=1, seconds=5))
    if now() < opened + timedelta(minutes=EVERY):
        try:
            close_tqqq("left over", 1)
            price = today_bars("QQQ", 1)[-1, 3]
            if change := int(api.equity() / price) - api.positions().get("QQQ", 0):
                trade(api, sent, "core", "QQQ", change, price)
        except Rejected as e:  # QQQ is put right tomorrow; the rule can still trade today
            log(sent=sent, event="error", minute=1, error=str(e))

    # The rule never decides on the last bar, as in the backtest.
    for m in range(EVERY, minutes, EVERY):
        at = opened + timedelta(minutes=m, seconds=5)  # the bar that ended at minute m has arrived
        if now() > at + timedelta(minutes=2):
            continue  # started late, or the laptop slept through this check
        wait_until(at)
        try:
            bars = today_bars("QQQ", m)
            qty = api.positions().get("TQQQ", 0)
            side = int(np.sign(qty))
            new = next_side(bars[0, 0], bars[:, 3], vwap(bars), past["noise"][m - 1], past["prev"], side)
            log(sent=sent, event="check", minute=m, qqq=bars[-1, 3], side=side, new=new)
            if new != side:
                if qty:
                    close_tqqq("signal", m)
                if new:
                    price = today_bars("TQQQ", m)[-1, 3]
                    trade(api, sent, "signal", "TQQQ", new * int(past["weight"] * api.equity() / price), price)
        except Rejected as e:  # keep going: the next check reads the account again
            log(sent=sent, event="error", minute=m, error=str(e))

    wait_until(opened + timedelta(minutes=minutes - 1, seconds=2))
    for attempt in range(5):
        try:
            close_tqqq("close", minutes - 1)
            break
        except Rejected as e:
            log(sent=sent, event="error", minute=minutes - 1, error=str(e))
    if left := api.positions().get("TQQQ", 0):
        log(sent=sent, event="error", error=f"STILL HOLDING {left} TQQQ OVERNIGHT: close it by hand")
    wait_until(opened + timedelta(minutes=minutes + 1))
    log(sent=sent, event="day", date=today.isoformat(), equity=api.equity(), qqq=today_bars("QQQ", minutes)[-1, 3])


def qqq_with_dividends(api, dates: list[str]) -> np.ndarray:
    """QQQ closes adjusted for dividends: the account receives them, so the benchmark must too."""
    start = datetime.fromisoformat(dates[0]).replace(tzinfo=NY)
    end = min(datetime.fromisoformat(dates[-1]).replace(tzinfo=NY) + timedelta(days=1), now() - timedelta(minutes=16))
    close = {b["t"][:10]: b["c"] for b in api.bars("QQQ", start, end, "sip", "1Day", "all")}
    if gone := [d for d in dates if d not in close]:
        raise SystemExit(f"no QQQ close yet for {', '.join(gone)}: try again later")
    return np.array([close[d] for d in dates])


def report(api) -> None:
    rows = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()] if LOG.exists() else []
    days = [r for r in rows if r["event"] == "day"]
    if len(days) < 2:
        print(f"{len(days)} finished sessions: nothing to compare yet")
        return
    held = qqq_with_dividends(api, [r["date"] for r in days])
    for name, x in (("QQQ + rule", np.array([r["equity"] for r in days])), ("QQQ", held)):
        r = x[1:] / x[:-1] - 1
        print(f"{name:11s} total {x[-1] / x[0] - 1:7.2%}  Sharpe {r.mean() / r.std() * 252**0.5:5.2f}  "
              f"max drawdown {(1 - x / np.maximum.accumulate(x)).max():.2%}")
    slip = [r["slippage_bp"] for r in rows if r["event"] == "fill" and r["symbol"] == "TQQQ"]
    print(f"{len(days)} sessions from {days[0]['date']}, {len(slip)} TQQQ fills, average slippage "
          f"{np.mean(slip) if slip else 0:.2f} bp per side (backtest assumed 2), "
          f"{sum(r['event'] == 'error' for r in rows)} errors")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true", help="send orders to the paper account")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report(Alpaca())
    else:
        api = Alpaca() if a.send else DryRun()
        if sys.platform == "darwin":
            subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])  # ends with this program
        session(api, a.send)
