"""Reprice the QQQ rules' past trades at the bid and ask that were really quoted when each order would have arrived.

    research/daytrade/quotes.command             # asks for the Alpaca keys, downloads what is missing, prints the result
    python research/daytrade/quotes.py --offline # result from what is already downloaded

Reads market data only and never touches an account. One request per trade, newest first, at most 150 a minute; stop it any time
with Ctrl-C and start it again later. Quotes are Alpaca's consolidated feed (all exchanges), saved in data/daytrade/quotes.csv.
A buy pays the ask and a sale gets the bid, 5 seconds after the minute the rule decided on (2 seconds for the return to the normal
position, a minute before the bell), as in paper.py. SEC and FINRA fees as in multi.py; no other slippage. Size is not checked
against the shares on offer: fills.py covers large orders.
"""
from __future__ import annotations

import argparse
import csv
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

import numpy as np

import families6 as G
import multi
import round5
import round6
from engine import DEV, FULL, HOLDOUT, ROOT, load_panel
from overlay import stats
from paper import NY, Alpaca, Rejected

CACHE = ROOT / "data" / "daytrade" / "quotes.csv"
URL = "https://data.alpaca.markets/v2/stocks/QQQ/quotes"
RULES = ("relvol", "drive", "noise", "semis")


def trades(extra: np.ndarray) -> list[tuple[int, float]]:
    """(minute, change in position) of one session, as paper.py sends them: the last one a minute before the bell."""
    pos = np.r_[0.0, extra[:-1]]
    pos[-1] = 0.0
    x = np.diff(np.r_[0.0, pos])
    return [(int(t), float(x[t])) for t in np.flatnonzero(x)]


def moment(date: str, minute: int, last: int) -> str:
    """When the order arrives, in UTC. `last` is the session's final minute."""
    t = datetime.fromisoformat(date).replace(tzinfo=NY) + timedelta(minutes=570 + minute, seconds=2 if minute == last else 5)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(api, at: str) -> tuple[float, float] | None:
    """First two-sided quote at or after `at`, within 30 seconds."""
    end = (datetime.fromisoformat(at.replace("Z", "+00:00")) + timedelta(seconds=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    q = urllib.parse.urlencode({"start": at, "end": end, "feed": "sip", "limit": 50, "sort": "asc"})
    for x in api.call("GET", f"{URL}?{q}").get("quotes") or []:
        if 0 < x["bp"] <= x["ap"]:
            return x["bp"], x["ap"]
    return None


def load() -> dict[str, tuple[float, float]]:
    if not CACHE.exists():
        return {}
    with CACHE.open(encoding="utf-8") as f:
        return {r[0]: (float(r[1]), float(r[2])) for r in csv.reader(f) if len(r) == 3}


def download(api, wanted: list[str]) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    missing = sorted(set(wanted) - set(load()), reverse=True)
    print(f"{len(missing)} quotes to download, about {len(missing) / 150:.0f} minutes. Ctrl-C stops it safely.", flush=True)
    with CACHE.open("a", newline="", encoding="utf-8") as f:
        for i, at in enumerate(missing, 1):
            began = time.monotonic()
            bid_ask = fetch(api, at)
            csv.writer(f).writerow([at, *(bid_ask or ("nan", "nan"))])
            f.flush()
            if i % 150 == 0:
                print(f"  {i} of {len(missing)}, at {at[:10]}", flush=True)
            time.sleep(max(0.0, 0.4 - (time.monotonic() - began)))


def session_return(orders, quotes, prev: float) -> float:
    """Return added to holding QQQ, on yesterday's close. The orders of a session sum to zero, so cash is the whole result."""
    cash = 0.0
    for x, (bid, ask) in zip((x for _, x in orders), quotes):
        price = ask if x > 0 else bid
        cash -= x * price
        if x < 0:
            cash -= abs(x) * (price * multi.SEC + multi.TAF)
    return cash / prev


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    offline = ap.parse_args().offline
    D, panel = G.Data(FULL[1]), load_panel(FULL[1])
    noise = multi.noise_sides(panel, panel.sym("QQQ"))
    six = round6.exposures(D)
    want = {"relvol": six["relvol"], "semis": six["semis"], "drive": round5.exposures(D, noise)["drive"], "noise": [1 + noise.get(d, np.zeros(390))[: D.n[d]] for d in range(len(D.dates))]}
    days = [d for d in range(len(D.dates)) if D.dates[d] >= "2017"]
    todo = {(r, d): trades(want[r][d] - 1) for r in RULES for d in days}
    key = lambda d, t: moment(str(D.dates[d]), t, D.n[d] - 1)
    if not offline:
        try:
            download(Alpaca(), [key(d, t) for (_, d), o in todo.items() for t, _ in o])
        except KeyboardInterrupt:
            print("\nstopped; what was downloaded is kept")
        except Rejected as e:
            print(f"download stopped: {e}")
    got = load()
    h = np.r_[0, np.diff([b[3, -1] for b in D.q]) / D.prev[1:]]
    for r in RULES:
        model, real, known, spread, versus, odd = round5.added(D, want[r], "QQQ"), np.zeros(len(h)), np.zeros(len(h), bool), [], [], 0
        # Newest first: judge only the days after the last one still to be downloaded, or days without trades would be over-counted.
        gaps = [d for d in days if any(key(d, t) not in got for t, _ in todo[r, d])]
        start = max(gaps) + 1 if gaps else days[0]
        for d in range(start, len(h)):
            orders = todo[r, d]
            quotes = [got.get(key(d, t), (np.nan, np.nan)) for t, _ in orders]
            if np.isnan(quotes).any():
                continue
            assumed = [D.q[d][3, -1] if t == D.n[d] - 1 else D.q[d][0, t] for t, _ in orders]
            if any(abs((a + b) / 2 / p - 1) > 0.02 for (a, b), p in zip(quotes, assumed)):
                odd += 1  # quote and price bar disagree by over 2%: bad data, not a cost
                continue
            known[d], real[d] = True, session_return(orders, quotes, D.prev[d])
            for (t, x), (bid, ask), p in zip(orders, quotes, assumed):
                spread.append((ask - bid) / p * 1e4)
                versus.append(np.sign(x) * ((ask if x > 0 else bid) / p - 1) * 1e4)
        print(f"\nQQQ + {r}: days with every quote {known.sum()} of {len(days)}, {odd} left out for bad data")
        for p, (a, z) in {"2017-2023": ("2017", DEV[1]), "2024-2026": HOLDOUT}.items():
            k = known & (D.dates >= a) & (D.dates <= z)
            if k.sum() < 60:
                print(f"  {p}: only {k.sum()} days, too few to judge")
                continue
            line = lambda x: f"{stats(x[k])['cagr']:6.1%} / {stats(x[k])['sharpe']:.2f} / {stats(x[k])['max_dd']:.1%}"
            print(f"  {p}, same {k.sum()} days:  QQQ {line(h)}   cost model {line(h + model)}   real quotes {line(h + real)}")
        if spread:
            print(f"  quoted spread: median {np.median(spread):.2f} bp, worst 1% {np.quantile(spread, 0.99):.2f} bp"
                  f"; paid against the backtest's price: average {np.mean(versus):.2f} bp a side")


if __name__ == "__main__":
    main()
