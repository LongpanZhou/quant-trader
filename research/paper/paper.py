"""Paper trade any strategy in research/strategies/ on live prices.

Every folder with a strategy.py is a strategy. Each one gets its own
fake-money account (data/paper/<slug>/), starting with $100,000. No orders are
sent anywhere: fills are simulated at the live Yahoo price.

    python research/paper/paper.py list              # strategies and their status
    python research/paper/paper.py check             # compute every target now, no trading
    python research/paper/paper.py run               # trade all strategies during market hours
    python research/paper/paper.py run --only ratio-froth,family-regime-switch
    python research/paper/paper.py status            # accounts, equity, positions
    python research/paper/paper.py reset --only ratio-froth   # wipe accounts

How a cycle works (once a minute while the market is open):
  1. extend data/live/ with the minutes that just closed (live_data.py)
  2. compute each strategy's weights with the exact code that produced its
     published curve (compute.py), on data through the last completed minute
  3. trade each account toward the last row's weights at the live price, with
     the research backtester's rules: 2% rebalance band, 1 bp slippage,
     long-only fractions of equity, the rest in cash

The research backtest fills row i at bar i+1's open. Here the fill is the live
price a few seconds after bar i closes, so it is the same rule with a few
seconds of delay.

To hook up a new strategy: create research/strategies/<slug>/strategy.py with
build_weights(ts, opens, closes) -> (n, 3) QQQ/TQQQ/BIL weights (add
PAPER_MODE = "daily" if it takes the daily panel). It is picked up on the next
start; `calibrate.py <slug>` records its mode in registry.json first.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import traceback
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAPER_DIR = ROOT / "data" / "paper"
REGISTRY = HERE / "registry.json"
NY = ZoneInfo("America/New_York")
SYMBOLS = ("QQQ", "TQQQ", "BIL")
START_EQUITY = 100_000.0
BAND = 0.02
SLIPPAGE_BPS = 1.0
WORKERS = max(1, min(6, (os.cpu_count() or 2) - 1))

sys.path.insert(0, str(HERE))


def log(msg: str) -> None:
    line = f"{datetime.now(NY):%Y-%m-%d %H:%M:%S} ET  {msg}"
    print(line, flush=True)
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    with open(PAPER_DIR / "paper.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


# --------------------------------------------------------------------------- #
# Strategy registry
# --------------------------------------------------------------------------- #

def registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else {}


def select(only: str | None, exclude: str | None) -> list[str]:
    import compute

    slugs = compute.discover()
    if only:
        wanted = [s.strip() for s in only.split(",") if s.strip()]
        missing = [s for s in wanted if s not in slugs]
        if missing:
            raise SystemExit(f"no strategy.py for: {', '.join(missing)}")
        slugs = wanted
    if exclude:
        drop = {s.strip() for s in exclude.split(",")}
        slugs = [s for s in slugs if s not in drop]
    reg = registry()
    new = [s for s in slugs if s not in reg]
    if new:
        log(f"calibrating {len(new)} new strategy(ies): {', '.join(new)}")
        subprocess.run([sys.executable, str(HERE / "calibrate.py"), *new], cwd=ROOT, check=False)
        reg = registry()
    usable = [s for s in slugs if reg.get(s, {}).get("mode")]
    for s in slugs:
        if s not in usable:
            log(f"SKIP {s}: build_weights could not be run ({reg.get(s, {}).get('tried')})")
    return usable


# --------------------------------------------------------------------------- #
# Worker processes: compute targets on live data
# --------------------------------------------------------------------------- #

_DATA_VERSION = None


def _init_worker() -> None:
    warnings.filterwarnings("ignore")
    import live_data

    live_data.use_live_data()
    # Import the shared helpers up front so compute can move their end-date constants.
    import compute  # noqa: F401
    for name in ("external", "minute_marks", "cross_asset", "ext_harness", "ext_alt", "ext_sector", "ext_style"):
        try:
            __import__(name)
        except Exception:  # noqa: BLE001 - a helper only some strategies use
            pass


def _clear_shared_caches() -> None:
    """New data arrived: drop module-level caches in the shared research helpers
    (minute_marks keys one on object ids, which a new cycle can reuse). bt's own
    caches are keyed by file mtimes and stay valid."""
    import live_data

    research = str(live_data.ROOT / "research")
    for name, m in list(sys.modules.items()):
        if name in ("bt", "__main__") or name.startswith("paper_"):
            continue
        if not (getattr(m, "__file__", None) or "").startswith(research):
            continue
        for attr, value in vars(m).items():
            if "CACHE" in attr.upper() and isinstance(value, dict):
                value.clear()


def _target(job: tuple[str, str, str, str | None]) -> dict:
    """Weights for the newest completed bar. While trading, the published panel
    continues past it with the padded forming session (see live_data.publish), so
    the row to trade is the one just before `tip` (the forming minute); with the
    market closed it is the last row."""
    global _DATA_VERSION
    slug, mode, end, tip = job
    t0 = time.time()
    try:
        import compute
        import live_data

        version = (live_data.LIVE / "intraday-hf" / "QQQ-1m.parquet").stat().st_mtime_ns
        if version != _DATA_VERSION:
            _clear_shared_caches()
            _DATA_VERSION = version

        mod = compute.load(slug, end)  # fresh module each cycle: no state carried over
        minute, daily = compute.panels(end, need_daily=(mode == "daily"))
        w = compute.weights(slug, mod, mode, end, minute, daily)
        ts = minute[0]
        row = int(ts.searchsorted(compute.pd.Timestamp(tip))) - 1 if tip else len(ts) - 1
        return {"slug": slug, "ok": True, "weights": [float(x) for x in w[row]],
                "as_of": str(minute[0][row]), "seconds": round(time.time() - t0, 2)}
    except Exception as exc:  # noqa: BLE001 - one broken strategy must not stop the rest
        return {"slug": slug, "ok": False, "seconds": round(time.time() - t0, 2),
                "error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-1500:]}


# --------------------------------------------------------------------------- #
# Paper account (same arithmetic as bt.simulate_python)
# --------------------------------------------------------------------------- #

class Account:
    def __init__(self, slug: str):
        self.slug = slug
        self.dir = PAPER_DIR / slug
        self.path = self.dir / "account.json"
        if self.path.exists():
            self.s = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.s = {"slug": slug, "created": datetime.now(NY).isoformat(timespec="seconds"),
                      "start_equity": START_EQUITY, "cash": START_EQUITY,
                      "shares": {s: 0.0 for s in SYMBOLS}, "fills": 0,
                      "events_applied": [], "target": None, "equity": START_EQUITY,
                      "marked_at": None}

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.s, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def equity(self, px: dict[str, float]) -> float:
        return self.s["cash"] + sum(self.s["shares"][s] * px[s] for s in SYMBOLS)

    def apply_events(self, events: dict) -> list[str]:
        """Credit dividends and apply splits with an ex-date after the account opened."""
        created = self.s["created"][:10]
        today = f"{datetime.now(NY):%Y-%m-%d}"
        notes = []
        for sym in SYMBOLS:
            for d in events.get(sym, {}).get("dividends", []):
                key = f"div:{sym}:{d['date']}"
                if created < d["date"] <= today and key not in self.s["events_applied"]:
                    cash = self.s["shares"][sym] * d["amount"]
                    self.s["cash"] += cash
                    self.s["events_applied"].append(key)
                    notes.append(f"{sym} dividend {d['amount']:.4f}/sh -> ${cash:,.2f}")
            for sp in events.get(sym, {}).get("splits", []):
                key = f"split:{sym}:{sp['date']}"
                if created < sp["date"] <= today and key not in self.s["events_applied"]:
                    self.s["shares"][sym] *= sp["ratio"]
                    self.s["events_applied"].append(key)
                    notes.append(f"{sym} split x{sp['ratio']:g}")
        return notes

    def rebalance(self, target: list[float], px: dict[str, float]) -> list[dict]:
        """Move toward `target` weights: exits/sells first, then buys (bt.simulate_python)."""
        slip = SLIPPAGE_BPS / 10_000.0
        sh = self.s["shares"]
        book = self.s["cash"] + sum(sh[s] * px[s] for s in SYMBOLS)
        if not book > 0:
            return []
        fills = []
        for k, s in enumerate(SYMBOLS):
            if sh[s] <= 0:
                continue
            if target[k] == 0:
                qty = sh[s]
            else:
                excess = sh[s] * px[s] - target[k] * book
                if excess <= BAND * book:
                    continue
                qty = excess / px[s]
            qty = min(qty, sh[s])
            if qty <= 0:
                continue
            price = px[s] * (1.0 - slip)
            self.s["cash"] += qty * price
            sh[s] -= qty
            if sh[s] < 1e-10:
                sh[s] = 0.0
            fills.append({"side": "sell", "symbol": s, "qty": qty, "price": price})
        for k, s in enumerate(SYMBOLS):
            if target[k] <= 0:
                continue
            current = sh[s] * px[s]
            shortfall = target[k] * book - current
            if sh[s] > 0 and shortfall <= BAND * book:
                continue
            if shortfall <= 0:
                continue
            price = px[s] * (1.0 + slip)
            qty = min(shortfall / price, self.s["cash"] / price)
            if qty <= 1e-12:
                continue
            self.s["cash"] -= qty * price
            sh[s] += qty
            fills.append({"side": "buy", "symbol": s, "qty": qty, "price": price})
        self.s["fills"] += len(fills)
        if fills:
            self.dir.mkdir(parents=True, exist_ok=True)
            path = self.dir / "trades.csv"
            new = not path.exists()
            with open(path, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["time_et", "side", "symbol", "qty", "price", "notional", "target_qqq",
                                "target_tqqq", "target_bil"])
                stamp = datetime.now(NY).isoformat(timespec="seconds")
                for x in fills:
                    w.writerow([stamp, x["side"], x["symbol"], f"{x['qty']:.6f}", f"{x['price']:.4f}",
                                f"{x['qty'] * x['price']:.2f}", *[f"{t:.4f}" for t in target]])
        return fills

    def mark(self, px: dict[str, float]) -> float:
        eq = self.equity(px)
        self.s["equity"] = eq
        self.s["marked_at"] = datetime.now(NY).isoformat(timespec="seconds")
        self.dir.mkdir(parents=True, exist_ok=True)
        path = self.dir / "equity.csv"
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["time_et", "equity", "cash", "qqq_shares", "tqqq_shares", "bil_shares"])
            w.writerow([self.s["marked_at"], f"{eq:.2f}", f"{self.s['cash']:.2f}",
                        *[f"{self.s['shares'][s]:.6f}" for s in SYMBOLS]])
        return eq


# --------------------------------------------------------------------------- #
# The loop
# --------------------------------------------------------------------------- #

def session_open(now: datetime) -> bool:
    """Regular US hours on a weekday. Holidays and half days are caught by quote freshness."""
    if now.weekday() >= 5:
        return False
    minutes = now.hour * 60 + now.minute
    return 9 * 60 + 30 <= minutes < 16 * 60


def next_open(now: datetime) -> datetime:
    day = now
    while True:
        candidate = day.replace(hour=9, minute=30, second=8, microsecond=0)
        if candidate > now and candidate.weekday() < 5:
            return candidate
        day = (day + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


class Runner:
    def __init__(self, slugs: list[str], dry: bool = False):
        import live_data

        self.dry = dry  # dry: compute targets only, never touch the accounts

        self.ld = live_data
        self.slugs = slugs
        self.modes = {s: registry()[s]["mode"] for s in slugs}
        self.pool = mp.Pool(max(1, min(WORKERS, len(slugs))), initializer=_init_worker)
        self.daily_refreshed = 0.0
        self.events: dict = {}

    def refresh(self) -> None:
        self.ld.refresh_minutes()
        if time.time() - self.daily_refreshed > 1800:
            self.ld.refresh_daily()
            self.events = self.ld.refresh_events()
            self.daily_refreshed = time.time()

    def targets(self, trade: bool) -> tuple[list[dict], dict[str, float], bool]:
        """Refresh the live data and compute every strategy's target for the newest
        completed minute. Returns (results, live prices, trade); trade turns False
        when the quotes are stale. Also used by the IBKR trader (research/ibkr)."""
        self.refresh()
        quotes = self.ld.quotes()
        px = {s: quotes[s]["price"] for s in SYMBOLS}
        now = datetime.now(NY)
        fresh = all(now.timestamp() - quotes[s]["time"] < 180 for s in ("QQQ", "TQQQ"))
        if trade and not fresh:
            log("quotes are not updating (holiday, half-day close or data delay): no trades this cycle")
            trade = False
        # While trading, the published panel ends with the forming bar at the live price.
        tip = {"ts": self.ld.tip_time(), "prices": px} if trade else None
        self.ld.publish(tip)
        end = self.ld.last_session_end()
        tip_ts = str(tip["ts"]) if tip else None
        results = self.pool.map(_target, [(s, self.modes[s], end, tip_ts) for s in self.slugs])
        return results, px, trade

    def cycle(self, trade: bool) -> list[dict]:
        t0 = time.time()
        results, px, trade = self.targets(trade)
        rows = []
        if self.dry:
            for r in results:
                if not r["ok"]:
                    log(f"ERROR {r['slug']}: {r['error']}")
            log(f"check: {sum(r['ok'] for r in results)}/{len(results)} targets computed, "
                f"QQQ {px['QQQ']:.2f} TQQQ {px['TQQQ']:.2f}, {time.time() - t0:.1f}s")
            return [{**r, "equity": None, "fills_now": 0} for r in results]
        for r in results:
            acct = Account(r["slug"])
            for note in acct.apply_events(self.events):
                log(f"{r['slug']}: {note}")
            fills = []
            if r["ok"]:
                acct.s["target"] = r["weights"]
                acct.s["target_as_of"] = r["as_of"]
                if trade:
                    fills = acct.rebalance(r["weights"], px)
            else:
                log(f"ERROR {r['slug']}: {r['error']}")
            eq = acct.mark(px) if trade or acct.s["marked_at"] is None else acct.equity(px)
            acct.s["equity"] = eq
            acct.save()
            for x in fills:
                log(f"{r['slug']}: {x['side']} {x['qty']:.4f} {x['symbol']} @ {x['price']:.2f}")
            rows.append({**r, "equity": eq, "fills_now": len(fills)})
        self.write_summary(rows, px, trade)
        ok = sum(1 for r in rows if r["ok"])
        log(f"cycle: {ok}/{len(rows)} strategies, {sum(r['fills_now'] for r in rows)} fills, "
            f"data to {rows[0].get('as_of', '?') if rows else '?'}, "
            f"QQQ {px['QQQ']:.2f} TQQQ {px['TQQQ']:.2f}, {time.time() - t0:.1f}s"
            f"{'' if trade else ' (no trading)'}")
        return rows

    def write_summary(self, rows: list[dict], px: dict, traded: bool) -> None:
        out = {"updated": datetime.now(NY).isoformat(timespec="seconds"), "prices": px,
               "traded": traded, "strategies": []}
        for r in rows:
            a = Account(r["slug"]).s
            out["strategies"].append({
                "slug": r["slug"], "ok": r["ok"], "error": r.get("error"),
                "target": r.get("weights"), "as_of": r.get("as_of"),
                "equity": a["equity"], "return": a["equity"] / a["start_equity"] - 1,
                "shares": a["shares"], "cash": a["cash"], "fills": a["fills"],
                "since": a["created"],
            })
        (PAPER_DIR / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    def run(self) -> None:
        log(f"paper trading {len(self.slugs)} strategies with {WORKERS} workers; Ctrl+C to stop")
        self.cycle(trade=False)  # warm up and show the current targets
        while True:
            now = datetime.now(NY)
            if session_open(now):
                try:
                    self.cycle(trade=True)
                except Exception as exc:  # noqa: BLE001 - keep the loop alive through data errors
                    log(f"cycle failed, retrying next minute: {type(exc).__name__}: {exc}")
                now = datetime.now(NY)
                # Yahoo publishes a finished minute a few seconds after it closes.
                nxt = (now + timedelta(minutes=1)).replace(second=8, microsecond=0)
            else:
                nxt = next_open(now)
                log(f"market closed; next cycle {nxt:%a %Y-%m-%d %H:%M:%S} ET")
            while datetime.now(NY) < nxt:
                time.sleep(min(30.0, max(0.5, (nxt - datetime.now(NY)).total_seconds())))


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #

def cmd_list(args) -> None:
    import compute

    reg = registry()
    print(f"{'strategy':40s} {'mode':7s} {'matches published curve':24s} account")
    for s in compute.discover():
        r = reg.get(s, {})
        acct = PAPER_DIR / s / "account.json"
        eq = json.loads(acct.read_text())["equity"] if acct.exists() else None
        print(f"{s:40s} {str(r.get('mode')):7s} {r.get('match', 'not calibrated'):24s} "
              f"{'' if eq is None else f'${eq:,.0f}'}")


def cmd_check(args) -> None:
    slugs = select(args.only, args.exclude)
    runner = Runner(slugs, dry=True)
    rows = runner.cycle(trade=False)
    print(f"\n{'strategy':40s} {'QQQ':>6s} {'TQQQ':>6s} {'BIL':>6s} {'secs':>6s}  status")
    for r in sorted(rows, key=lambda x: x["slug"]):
        if r["ok"]:
            w = r["weights"]
            print(f"{r['slug']:40s} {w[0]:6.1%} {w[1]:6.1%} {w[2]:6.1%} {r['seconds']:6.1f}  ok")
        else:
            print(f"{r['slug']:40s} {'':20s} {r['seconds']:6.1f}  ERROR {r['error'][:80]}")
    print(f"\n{sum(r['ok'] for r in rows)}/{len(rows)} strategies produced a target "
          f"(data through {rows[0].get('as_of') if rows else '?'})")


def cmd_run(args) -> None:
    Runner(select(args.only, args.exclude)).run()


def cmd_status(args) -> None:
    path = PAPER_DIR / "summary.json"
    if not path.exists():
        raise SystemExit("no paper accounts yet: run `paper.py run` or `paper.py check` first")
    s = json.loads(path.read_text(encoding="utf-8"))
    print(f"updated {s['updated']}  QQQ {s['prices']['QQQ']:.2f}  TQQQ {s['prices']['TQQQ']:.2f}  "
          f"BIL {s['prices']['BIL']:.2f}")
    print(f"{'strategy':40s} {'equity':>12s} {'return':>8s} {'fills':>6s}  holding (target)")
    for x in sorted(s["strategies"], key=lambda x: -x["return"]):
        held = ", ".join(f"{k} {v * s['prices'][k] / x['equity']:.0%}" for k, v in x["shares"].items() if v > 0)
        tgt = "" if not x["target"] else " / ".join(f"{t:.0%}" for t in x["target"])
        print(f"{x['slug']:40s} ${x['equity']:>11,.0f} {x['return']:>8.2%} {x['fills']:>6d}  "
              f"{held or 'cash'}  ({tgt})" + ("" if x["ok"] else f"  ERROR {x['error'][:60]}"))


def cmd_reset(args) -> None:
    if not args.only and not args.all:
        raise SystemExit("say which accounts: --only a,b or --all")
    import compute

    slugs = compute.discover() if args.all else [s.strip() for s in args.only.split(",")]
    for s in slugs:
        d = PAPER_DIR / s
        if d.exists():
            shutil.rmtree(d)
            print(f"reset {s}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("list", "check", "run", "status", "reset"):
        p = sub.add_parser(name)
        p.add_argument("--only", help="comma-separated strategy slugs (default: all)")
        p.add_argument("--exclude", help="comma-separated strategy slugs to leave out")
        if name == "reset":
            p.add_argument("--all", action="store_true")
    args = ap.parse_args()
    {"list": cmd_list, "check": cmd_check, "run": cmd_run, "status": cmd_status, "reset": cmd_reset}[args.cmd](args)


if __name__ == "__main__":
    main()
