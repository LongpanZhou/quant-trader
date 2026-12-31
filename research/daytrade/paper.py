"""Paper trade QQQ held plus one day-trade rule on an Alpaca PAPER account, with QQQ shares only.

    python research/daytrade/paper.py            # practice: real quotes, pretend account, no orders
    python research/daytrade/paper.py --send     # sends orders to the paper account
    python research/daytrade/paper.py --report   # results so far against holding QQQ
    ... --rule drive                             # the opening drive (round5.py) instead of noise area (futures.py)
    ... --rule relvol                            # opening volume (round6.py)
    ... --rule pair                              # half noise area, half opening volume (round7.py)

Each rule needs a paper account of its own, because both trade QQQ. Each has its own log.

Start it before 9:31 New York on each trading day and leave it running: it trades that one session and
exits after the close. Keys: APCA_API_KEY_ID and APCA_API_SECRET_KEY of a paper account used for nothing else.

* N = equity / price shares of QQQ is the position overnight.
* noise: N at 9:31. Every half hour from 10:00 the rule says up, down or nothing: hold 2N, 0 or N shares.
* drive: 0 at 9:31. At 9:45, 2N if QQQ gained more than 0.15% in its first 15 minutes, else stay at 0.
* relvol: N at 9:31. At 9:45, if QQQ's first 15 minutes traded more than their 14-day average: 2N if it rose, 0 if it fell.
  The order goes out at 10:01, not 9:45: the whole market's volume is free only when it is 15 minutes old, and the live feed
  (IEX, 2-3% of the market) is too rough for this rule. The wait costs little (late_orders.py).
* pair: the average of noise and relvol: 0, 0.5N, N, 1.5N or 2N. Worked out from the whole day's bars at every check, so a
  restart cannot confuse the halves.
* Back to N a minute before the bell. The account is never short; at 2N it borrows during the day only.
* Costs: a buy pays the ask and a sell gets the bid. Alpaca's paper account fills orders that way (best quote of all
  exchanges); the practice run uses the IEX quote, which can be wider. The paper account charges no fees, so
  `fees` works them out and the report deducts them. It pays no dividends either, so QQQ is compared without them.
* Failed steps are retried: two minutes for a signal, until the bell for the return to N. If the program itself fails it starts the
  session again. Nothing covers a dead laptop or a lost connection through the close: then check the account by hand.
* A restart during the session reads the position from the account; with no QQQ at all, noise and relvol buy N first.
  drive decides once, at 9:45, and relvol once, at 10:01 or, if that was missed, at 10:30, 11:00 or 11:30 (later the edge fades:
  late_orders.py). Started after that, they leave the position alone until the close.
* Live bars come from IEX, the free real-time feed, with about 2-3% of US volume. The backtest used all exchanges,
  so VWAP, and now and then a signal, can differ.
* On a Mac it keeps the machine from idling to sleep while it runs. Closing the lid still puts it to sleep.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import http.client
import json
import math
import os
import signal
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
from round5 import RULES
from round6 import RULES as RULES6

# Hard-wired to the PAPER endpoint: this program can never place live orders.
TRADE = "https://paper-api.alpaca.markets/v2"
BARS = "https://data.alpaca.markets/v2/stocks/{}/bars"
NY = ZoneInfo("America/New_York")
LOGS = {"noise": ROOT / "data" / "daytrade" / "paper.jsonl", "drive": ROOT / "data" / "daytrade" / "paper-drive.jsonl",
        "relvol": ROOT / "data" / "daytrade" / "paper-relvol.jsonl", "pair": ROOT / "data" / "daytrade" / "paper-pair.jsonl"}
LOG = LOGS["noise"]
SENT = False        # whether this run sends orders; only those runs are kept in the log file
LOOKBACK, BAND, EVERY = (registry.load("noise-area-momentum").PARAMS[k] for k in ("lookback", "band", "every"))
DRIVE_MINUTES, DRIVE_MOVE = RULES["drive"][1]
RELVOL = RULES6["relvol"][1][0]     # about the same 15 minutes
RELVOL_AT = DRIVE_MINUTES + 16      # minute of the session at which their whole-market volume can be read for free
CATCH_UP = 120                      # last minute at which relvol may still take a decision it missed

# US stock charges, checked 2026-12-30. Update when they change.
COMMISSION = 0.0            # $ per share; Alpaca charges none
SEC_FEE = 20.60 / 1e6       # of the amount sold
TAF = 0.000195              # $ per share sold, at most TAF_CAP an order (waived to 2026-12-31, charged here anyway)
TAF_CAP = 9.79
CAT_FEE = 0.000008          # $ per share, both ways


def fees(qty: int, price: float) -> float:
    """Commission and regulatory fees of one order, rounded up to a cent. qty < 0 is a sale."""
    n = abs(qty)
    f = n * (COMMISSION + CAT_FEE)
    if qty < 0:
        f += n * price * SEC_FEE + min(n * TAF, TAF_CAP)
    return math.ceil(f * 100 - 1e-9) / 100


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
    return {"noise": BAND * np.nanmean(move, axis=0), "prev": float(days[-1][-1, 3])}


def relvol_side(bars: np.ndarray, days: list[np.ndarray]) -> int:
    """`bars` starts at the open and holds at least the first DRIVE_MINUTES; `days` are past sessions of the same feed."""
    first = bars[:DRIVE_MINUTES]
    usual = np.mean([d[:DRIVE_MINUTES, 4].sum() for d in days[-LOOKBACK:]])
    return int(np.sign(first[-1, 3] / first[0, 0] - 1)) if first[:, 4].sum() / usual > RELVOL else 0


def noise_side(bars: np.ndarray, past: dict) -> int:
    """The noise rule's side after the last bar, replayed from the open."""
    side = 0
    for t in range(EVERY, len(bars) + 1, EVERY):
        side = next_side(bars[0, 0], bars[:t, 3], vwap(bars[:t]), past["noise"][t - 1], past["prev"], side)
    return side


# ------------------------------------------------------------------ Alpaca

class Rejected(Exception):
    pass


class WrongKeys(Rejected):
    """Alpaca does not know these keys."""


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
                if e.code == 401:
                    raise WrongKeys("Alpaca refused the keys (HTTP 401): check that they are the current paper keys") from None
                if e.code != 429 and e.code < 500:
                    raise Rejected(f"HTTP {e.code}: {e.read()[:300]!r}") from None
            except (OSError, http.client.HTTPException, ValueError):  # no connection, cut off, or not JSON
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

    def buying_power(self) -> float:
        return float(self.call("GET", f"{TRADE}/account")["buying_power"])

    def open_orders(self) -> int:
        return len(self.call("GET", f"{TRADE}/orders?status=open"))

    def order(self, symbol: str, qty: int) -> tuple[int, float]:
        """Market order for `qty` shares (negative = sell). Returns the shares that really traded and their average price."""
        name = f"dt-{symbol}-{time.time_ns()}"
        final = ("filled", "canceled", "expired", "rejected")
        try:
            o = self.call("POST", f"{TRADE}/orders", {
                "symbol": symbol, "qty": str(abs(qty)), "side": "buy" if qty > 0 else "sell", "type": "market",
                "time_in_force": "day", "client_order_id": name})
        except Rejected as e:  # the order may exist although its answer was lost
            try:
                o = self.call("GET", f"{TRADE}/orders:by_client_order_id?client_order_id={name}")
            except Rejected:
                raise e from None
        for cancel in (True, False):
            for _ in range(20):
                if o["status"] in final:
                    break
                time.sleep(1)
                o = self.call("GET", f"{TRADE}/orders/{o['id']}")
            if o["status"] not in final and cancel:
                try:
                    self.call("DELETE", f"{TRADE}/orders/{o['id']}")  # must not fill later and double up
                except Rejected:
                    pass  # it filled in the meantime; the next look says so
        done = int(float(o.get("filled_qty") or 0))
        if not done:
            raise Rejected(f"{symbol} order for {qty} shares not filled: {o['status']}")
        return (done if qty > 0 else -done), float(o["filled_avg_price"])


class DryRun(Alpaca):
    """Real quotes, pretend account: buys at the ask, sells at the bid."""
    cash, shares = 100_000.0, 0

    def quote(self) -> tuple[float, float]:
        q = self.call("GET", BARS.format("QQQ").replace("/bars", "/quotes/latest") + "?feed=iex")["quote"]
        if not 0 < q["bp"] <= q["ap"]:
            raise Rejected(f"no usable quote: bid {q['bp']}, ask {q['ap']}")
        return q["bp"], q["ap"]

    def equity(self):
        return self.cash + (self.shares * self.quote()[0] if self.shares else 0)

    def positions(self):
        return {"QQQ": self.shares} if self.shares else {}

    def buying_power(self):  # four times the account during the day, as a US margin account has
        return max(4 * self.equity() - self.shares * self.quote()[1], 0)

    def open_orders(self):
        return 0

    def order(self, symbol, qty):
        bid, ask = self.quote()
        price = ask if qty > 0 else bid
        self.cash -= qty * price
        self.shares += qty
        return qty, price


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
        nap, before = min(left, 30), now()
        time.sleep(nap)
        lost = (now() - before).total_seconds() - nap
        if lost > 60:
            log(event="error", error=f"the computer was asleep for {lost / 60:.0f} minutes; checks in that time were missed")


def log(**row) -> None:
    row = {"time": now().isoformat(timespec="seconds"), "sent": SENT, **row}
    if row["sent"]:                              # saved first: the window may be gone
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    try:
        print(json.dumps(row), flush=True)
    except OSError:
        pass


def history(api, today, feed: str = "sip") -> tuple[list[np.ndarray], int]:
    """Past QQQ sessions, and today's length in minutes (0 = closed)."""
    hours = api.hours(today - timedelta(days=LOOKBACK * 7 // 5 + 25), today)
    past = [d for d in hours if d < today.isoformat()][-LOOKBACK:]
    start = datetime.fromisoformat(past[0]).replace(tzinfo=NY)
    by_day: dict[str, list] = {}
    for b in api.bars("QQQ", start, datetime.combine(today, datetime.min.time(), NY), feed):
        day = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).date().isoformat()
        by_day.setdefault(day, []).append(b)
    return [grid(by_day.get(d, []), d, hours[d]) for d in past], hours.get(today.isoformat(), 0)


def session(api, sent: bool, rule: str = "noise") -> None:
    today = now().date()
    days, minutes = history(api, today)
    if not minutes:
        print("The market is closed today.")
        return
    past = prepare(days)
    opened = datetime.combine(today, datetime.min.time(), NY) + timedelta(minutes=570)
    if now() >= opened + timedelta(minutes=minutes, seconds=-20):
        print("Today's session is over.")
        return
    if other := set(api.positions()) - {"QQQ"}:
        raise SystemExit(f"use a paper account of its own; this one also holds {', '.join(sorted(other))}")

    if api.open_orders():
        raise SystemExit("this account has unfinished orders; cancel them first")

    def today_bars(m: int) -> np.ndarray:
        """The first m minutes of the session. Refuses prices that stopped more than a minute ago."""
        raw = api.bars("QQQ", opened, opened + timedelta(minutes=m - 1), "iex")
        last = datetime.fromisoformat(raw[-1]["t"].replace("Z", "+00:00")) if raw else opened - timedelta(minutes=9)
        if last < opened + timedelta(minutes=m - 2 if m > 1 else 0):
            raise Rejected(f"no price yet for minute {m - 1}")
        return grid(raw, today.isoformat(), m)

    def held() -> int:
        return api.positions().get("QQQ", 0)

    def position():
        """For messages only."""
        try:
            return held()
        except Rejected:
            return "an unknown number of"

    def move_to(target: int, why: str, expected) -> int:
        """Trade towards `target` shares; returns the target, lowered if there is not enough buying power.
        `expected` is the price the backtest decides on, or a function that looks it up after the order."""
        before = held()
        qty = target - before
        if qty > 0 and target > n:
            room = int(api.buying_power() / (guide * 1.01))
            if room < qty:
                log(sent=sent, event="error", error=f"buying power for {room} of {qty} shares")
                qty, target = room, before + room
        if not qty:
            return target
        done, price = api.order("QQQ", qty)
        for _ in range(10):  # the position can lag the fill; deciding on an old one would trade twice
            if held() == before + done:
                break
            time.sleep(1)
        if callable(expected):
            try:
                expected = expected()
            except Rejected:
                expected = None
        fee = fees(done, price)
        log(sent=sent, event="fill", why=why, qty=done, expected=expected and round(expected, 4), price=price, fee=fee,
            cost_bp=expected and round(((price / expected - 1) * np.sign(done) + fee / abs(done * price)) * 1e4, 2))
        return target

    def keep_trying(step, deadline: datetime, minute: int) -> bool:
        """Repeat `step` every few seconds until it returns True or time is up."""
        while True:
            try:
                if step():
                    return True
            except Rejected as e:
                log(sent=sent, event="error", minute=minute, error=str(e))
            if now() + timedelta(seconds=5) >= deadline:
                return False
            wait_until(now() + timedelta(seconds=5))

    def reach(target: int, why: str, expected, deadline: datetime, minute: int) -> bool:
        def step():
            return held() == move_to(target, why, expected)
        return keep_trying(step, deadline, minute)

    wait_until(opened + timedelta(minutes=1, seconds=5))
    m = min(max(1, int((now() - opened).total_seconds() // 60)), minutes)
    bell = opened + timedelta(minutes=minutes)
    start = {}

    def look() -> bool:
        start.update(price=today_bars(m)[-1, 3], equity=api.equity(), held=held())
        return True

    if not keep_trying(look, min(now() + timedelta(minutes=5), bell - timedelta(seconds=20)), m):
        raise Rejected("no prices or no account")  # main() starts the session again
    price = guide = start["price"]
    n = int(start["equity"] / price)  # the normal position; stays fixed for the session
    first = {"noise": EVERY, "pair": EVERY, "relvol": RELVOL_AT, "drive": DRIVE_MINUTES}[rule]
    if m < first or (rule != "drive" and not start["held"]):
        target, why = (n, "core") if rule != "drive" else (0, "signal")
        reach(target, why, price, min(now() + timedelta(minutes=5), bell - timedelta(seconds=20)), m)

    # The rule never decides on the last bar, as in the backtest.
    side = int(np.clip(round(start["held"] / n) - 1, -1, 1)) if m >= first else 0
    checks = {"noise": range(EVERY, minutes, EVERY), "pair": sorted([RELVOL_AT, *range(EVERY, minutes, EVERY)]),
              "relvol": [RELVOL_AT, *range(2 * EVERY, CATCH_UP + 1, EVERY)]}
    opening = {}                                 # the opening-volume side, once it is known
    for m in checks.get(rule, [first]):
        at = opened + timedelta(minutes=m, seconds=5)  # the bar that ended at minute m has arrived
        if now() > at + timedelta(minutes=2):
            continue  # started late, or the laptop slept through this check
        wait_until(at)
        seen = {}

        def decide() -> bool:
            bars = today_bars(m)
            if rule == "noise":
                new = next_side(bars[0, 0], bars[:, 3], vwap(bars), past["noise"][m - 1], past["prev"], side)
            elif rule == "drive":
                new = 1 if bars[-1, 3] / bars[0, 0] - 1 > DRIVE_MOVE else -1
            else:
                if m >= RELVOL_AT and not opening:
                    try:
                        raw = api.bars("QQQ", opened, opened + timedelta(minutes=DRIVE_MINUTES - 1), "sip")
                        if len(raw) < DRIVE_MINUTES:
                            raise Rejected(f"only {len(raw)} of the first {DRIVE_MINUTES} minutes from the whole-market feed")
                        opening["side"] = relvol_side(grid(raw, today.isoformat(), DRIVE_MINUTES), days)
                    except Rejected as e:
                        if m == RELVOL_AT or rule == "relvol":
                            raise           # tried again for two minutes
                        log(sent=sent, event="error", minute=m, error=f"opening volume still unknown, that half stays at 1x: {e}")
                new = opening["side"] if rule == "relvol" else (noise_side(bars, past) + opening.get("side", 0)) / 2
            log(sent=sent, event="check", minute=m, qqq=bars[-1, 3], side=side, new=new)
            seen.update(new=new, price=bars[-1, 3])
            return True

        if keep_trying(decide, at + timedelta(minutes=2), m):
            side, guide = seen["new"], seen["price"]
            if not reach(int(n * (1 + side)), "signal", guide, at + timedelta(minutes=2), m):
                log(sent=sent, event="error", minute=m, error=f"holding {position()} instead of {int(n * (1 + side))}")
            elif rule == "relvol":
                break                            # decided for the day

    wait_until(opened + timedelta(minutes=minutes - 1, seconds=2))
    # Order first, look up the comparison price afterwards. Nothing is sent in the last seconds: Alpaca would keep a market order
    # that arrives after the bell for the next morning.
    if not reach(n, "close", lambda: today_bars(minutes - 1)[-1, 3], bell - timedelta(seconds=5), minutes - 1):
        log(sent=sent, event="error", error=f"HOLDING {position()} QQQ OVERNIGHT INSTEAD OF {n}: fix it by hand")
    wait_until(opened + timedelta(minutes=minutes + 1))

    def finish() -> bool:
        log(sent=sent, event="day", date=today.isoformat(), equity=round(api.equity(), 2), qqq=today_bars(minutes)[-1, 3])
        return True

    keep_trying(finish, bell + timedelta(minutes=10), minutes)


def qqq_closes(api, dates: list[str]) -> np.ndarray:
    """Without dividends: the paper account does not receive them."""
    start = datetime.fromisoformat(dates[0]).replace(tzinfo=NY)
    end = min(datetime.fromisoformat(dates[-1]).replace(tzinfo=NY) + timedelta(days=1), now() - timedelta(minutes=16))
    close = {b["t"][:10]: b["c"] for b in api.bars("QQQ", start, end, "sip", "1Day")}
    if gone := [d for d in dates if d not in close]:
        raise SystemExit(f"no QQQ close yet for {', '.join(gone)}: try again later")
    return np.array([close[d] for d in dates])


def report(api) -> None:
    rows = [json.loads(x) for x in LOG.read_text(encoding="utf-8").splitlines()] if LOG.exists() else []
    days = [r for r in rows if r["event"] == "day"]
    if len(days) < 2:
        print(f"{len(days)} finished sessions: nothing to compare yet")
        return
    paid, net = 0.0, []
    for r in rows:  # the paper account charges no fees, so take them off here
        if r["event"] == "fill":
            paid += r["fee"]
        elif r["event"] == "day":
            net.append(r["equity"] - paid)
    for name, x in (("QQQ + rule", np.array(net)), ("QQQ", qqq_closes(api, [r["date"] for r in days]))):
        r = x[1:] / x[:-1] - 1
        print(f"{name:11s} total {x[-1] / x[0] - 1:7.2%}  Sharpe {r.mean() / r.std() * 252**0.5:5.2f}  "
              f"max drawdown {(1 - x / np.maximum.accumulate(x)).max():.2%}")
    cost = [r["cost_bp"] for r in rows if r["event"] == "fill" and r["why"] != "core" and r["cost_bp"] is not None]
    print(f"{len(days)} sessions from {days[0]['date']}, {len(cost)} rule fills, average cost "
          f"{np.mean(cost) if cost else 0:.2f} bp per side with spread and fees (backtest assumed 1), "
          f"${paid:.2f} fees, {sum(r['event'] == 'error' for r in rows)} errors")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--send", action="store_true", help="send orders to the paper account")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--rule", choices=LOGS, default="noise")
    a = ap.parse_args()
    LOG, SENT = LOGS[a.rule], a.send
    if a.report:
        report(Alpaca())
    else:
        api = Alpaca() if a.send else DryRun()
        if sys.platform == "darwin":
            subprocess.Popen(["caffeinate", "-i", "-s", "-w", str(os.getpid())])  # ends with this program
        if a.send:  # one program per account
            name = hashlib.sha256(os.environ["APCA_API_KEY_ID"].encode()).hexdigest()[:12]
            LOG.parent.mkdir(parents=True, exist_ok=True)
            lock = (LOG.parent / f"paper-{name}.lock").open("w")
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit("paper.py is already running with these keys") from None
        def told_to_stop(number, _):
            raise SystemExit(f"stopped by {signal.Signals(number).name}" + (": the window was closed" if number == signal.SIGHUP else ""))

        for number in (signal.SIGHUP, signal.SIGTERM):
            signal.signal(number, told_to_stop)
        log(sent=a.send, event="start", rule=a.rule)
        try:
            api.hours(now().date(), now().date())
        except WrongKeys as e:  # only here: once a position is open, keep trying
            log(sent=a.send, event="stopped", error=str(e))
            raise SystemExit(str(e)) from None
        except Rejected:
            pass                # no connection yet: session() tries again
        while True:
            try:
                session(api, a.send, a.rule)
                log(sent=a.send, event="end")
                break
            except (KeyboardInterrupt, SystemExit) as e:  # so the log says why it stopped
                log(sent=a.send, event="stopped", error=str(e) or type(e).__name__, **({"note": "no more orders will be sent, not even the return to "
                    "the normal position at the close: start it again before then, or check the paper account"} if a.send else {}))
                raise
            except Exception as e:  # a position may be open: carry on from the account's state
                log(sent=a.send, event="error", error=f"{type(e).__name__}: {e}; starting the session again")
                time.sleep(10)
