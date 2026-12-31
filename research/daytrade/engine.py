"""Day-trade simulator and shared evaluation for the Nasdaq-100 1-minute panel.

A strategy is a function `signals(panel) -> Orders`. It sees only the panel it is given,
so research/daytrade/check.py can rerun it on a truncated panel and prove that no order
depends on later data.

Execution model (deliberately pessimistic where the bars are ambiguous)
* An order decided on the close of bar `signal_bar` fills at the OPEN of the next bar.
  An order whose next bar does not exist (last bar of the session) is dropped.
* Costs: `cost_bps` per side on traded notional, on every fill (headline 2 bp).
* Stops fill at the stop price, or at the bar's open if the bar opens beyond it.
  If one bar touches both the stop and the target, the stop is assumed to fill first.
  Stop and target are live from the entry bar on.
  An order whose fill is already beyond its stop is skipped, as is one whose exit_bar is
  not after its signal_bar.
* A minute without a trade fills at the previous close (rare: under 2% of trades).
* `exit_bar` is a decision bar like `signal_bar`: the exit fills at the next open.
  Everything still open is closed at the last bar's close. Nothing is held overnight.
* `weight` is a fraction of equity at the start of the day. Gross exposure is capped at
  `max_gross` (headline 1.0 = no leverage): an order is cut to the room that is left, and
  skipped if less than 5% of its size fits. Orders on the same bar are served in the
  order the strategy listed them.
* Cash earns nothing. Intraday shorts pay no borrow fee (none is due without an overnight
  position), but locates, halts and the short-sale restriction are not modelled.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
PANEL_DIR = ROOT / "data" / "daytrade" / "panel"
BENCH = ("QQQ", "TQQQ", "SPY")
DEV = ("2016-01-04", "2023-12-29")
HOLDOUT = ("2024-01-02", "2026-10-23")
FULL = (DEV[0], HOLDOUT[1])
COSTS = (0.0, 1.0, 2.0, 5.0, 10.0)
HEADLINE_COST = 2.0
FIELDS = ("open", "high", "low", "close", "volume")


# ------------------------------------------------------------------ data

@dataclass
class Panel:
    """Arrays are (day, symbol, minute). NaN = no data; minutes after an early close are NaN."""
    dates: np.ndarray
    symbols: np.ndarray
    member: np.ndarray      # in the Nasdaq-100 that day (point in time)
    valid: np.ndarray       # tradable: price reconciled, liquid in the previous session
    nbars: np.ndarray       # minutes in the session: 390, or 210 on a half day
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    _daily: dict = field(default_factory=dict)

    @property
    def tradable(self) -> np.ndarray:
        """(day, symbol) stocks a strategy may trade."""
        return self.member & self.valid

    def sym(self, name: str) -> int:
        return int(np.flatnonzero(self.symbols == name)[0])

    def day(self, date: str) -> int:
        """First session on or after `date`."""
        return int(np.searchsorted(self.dates, date))

    def daily(self, what: str) -> np.ndarray:
        """Whole-session (day, symbol) open/high/low/close/volume. Row d is known only
        after day d's close: use row d-1 (or `prev`) to decide anything on day d."""
        if what not in self._daily:
            self._daily[what] = np.vstack([self._day_totals(what, d) for d in range(len(self.dates))])
        return self._daily[what]

    def _day_totals(self, what: str, d: int) -> np.ndarray:
        x = np.asarray(getattr(self, what)[d], dtype=np.float64)[:, : self.nbars[d]]
        if what == "open":
            return x[:, 0]
        if what == "close":
            return x[:, -1]
        fill, f = {"high": (-np.inf, np.max), "low": (np.inf, np.min), "volume": (0.0, np.sum)}[what]
        return np.where(np.isnan(x).all(1), np.nan, f(np.where(np.isnan(x), fill, x), axis=1))

    def slice_to(self, date: str) -> "Panel":
        """Sessions up to and including `date`."""
        k = int(np.searchsorted(self.dates, date, side="right"))
        return Panel(self.dates[:k], self.symbols, self.member[:k], self.valid[:k], self.nbars[:k],
                     *(x.head(k) if isinstance(x, Bars) else x[:k] for x in (getattr(self, f) for f in FIELDS)),
                     {w: x[:k] for w, x in self._daily.items()})

    def truncate(self, date: str, bar: int) -> "Panel":
        """What was known at the close of minute `bar` on `date`: later minutes are NaN."""
        p = self.slice_to(date)
        for f in FIELDS:
            x = getattr(p, f)
            if isinstance(x, Bars):
                x = x.head(len(x), bar)
            else:
                x = np.array(x)
                x[-1, :, bar + 1:] = np.nan
            setattr(p, f, x)
        # The cut day's totals are recomputed from the visible minutes.
        for w in p._daily:
            p._daily[w] = np.vstack([p._daily[w][:-1], p._day_totals(w, len(p.dates) - 1)])
        return p


class Store:
    """bars.npy, float32 (day, symbol, field, minute), read a day or a stock-day at a time.
    Plain reads: the file is larger than a small machine's memory, so a memory map thrashes."""

    def __init__(self, path: Path, shape: tuple):
        self.shape = shape
        self.stock = shape[2] * shape[3] * 4
        self.day_bytes = shape[1] * self.stock
        self.offset = path.stat().st_size - shape[0] * self.day_bytes  # .npy header
        self.fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        self.cache: dict[int, np.ndarray] = {}

    def __del__(self):
        if hasattr(self, "fd"):
            os.close(self.fd)

    def _read(self, at: int, size: int) -> np.ndarray:
        os.lseek(self.fd, self.offset + at, os.SEEK_SET)
        return np.frombuffer(os.read(self.fd, size), dtype=np.float32)

    def day(self, d: int) -> np.ndarray:
        if d not in self.cache:
            while len(self.cache) >= 24:
                self.cache.pop(next(iter(self.cache)))
            self.cache[d] = self._read(d * self.day_bytes, self.day_bytes).reshape(self.shape[1:])
        return self.cache[d]

    def stock_day(self, d: int, s: int) -> np.ndarray:
        if d in self.cache:
            return self.cache[d][s]
        return self._read(d * self.day_bytes + s * self.stock, self.stock).reshape(self.shape[2:])


class Bars:
    """One field of a Store as a read-only (day, symbol, minute) array, indexed by day
    first: bars[d], bars[d, s, :t], bars[:, s], bars[days, syms, minutes]."""

    def __init__(self, store: Store, field_index: int, days: int, cut_bar: int | None = None):
        self.store, self.field_index = store, field_index
        self.shape = (days, store.shape[1], store.shape[3])
        self.cut_bar = cut_bar          # last day: minutes after this bar are NaN
        self.ndim, self.dtype = 3, np.dtype(np.float32)

    def head(self, days: int, cut_bar: int | None = None) -> "Bars":
        return Bars(self.store, self.field_index, days, cut_bar)

    def __len__(self) -> int:
        return self.shape[0]

    def _cut(self, x: np.ndarray, d: int) -> np.ndarray:
        if self.cut_bar is not None and d == len(self) - 1:
            x = x.copy()
            x[..., self.cut_bar + 1:] = np.nan
        return x

    def stock_day(self, d: int, s: int) -> np.ndarray:
        return self._cut(self.store.stock_day(d, s)[self.field_index], d)

    def _day(self, d: int) -> np.ndarray:
        d = int(d) + (len(self) if d < 0 else 0)
        if not 0 <= d < len(self):
            raise IndexError(f"day {d} out of range (0..{len(self) - 1})")
        return self._cut(self.store.day(d)[:, self.field_index], d)

    def __getitem__(self, key):
        first, *rest = key if isinstance(key, tuple) else (key,)
        rest = tuple(rest)
        if isinstance(first, (int, np.integer)):
            if rest and isinstance(rest[0], (int, np.integer)) and first >= 0 and rest[0] >= 0:
                x = self.stock_day(int(first), int(rest[0]))
                return x[rest[1:]] if rest[1:] else x
            return self._day(first)[rest] if rest else self._day(first)
        days = np.arange(len(self))[first]
        if isinstance(first, slice):
            return np.stack([self[int(d), *rest] for d in days]) if len(days) else np.empty((0, *self.shape[1:]))[(slice(None), *rest)]
        return np.array([self[int(d), *(int(r[i]) if isinstance(r, (np.ndarray, list)) else r for r in rest)]
                         for i, d in enumerate(days)])


def load_panel(end: str = DEV[1]) -> Panel:
    """The panel on disk. The default stops at the end of the development period."""
    m = np.load(PANEL_DIR / "meta.npz")
    n, k = m["member"].shape
    store = Store(PANEL_DIR / "bars.npy", (n, k, len(FIELDS), 390))
    p = Panel(m["dates"], m["symbols"], m["member"], m["valid"], m["nbars"],
              *(Bars(store, i, n) for i in range(len(FIELDS))))
    totals = PANEL_DIR / "daily.npz"
    if not totals.exists() or totals.stat().st_mtime < (PANEL_DIR / "bars.npy").stat().st_mtime:
        tmp = PANEL_DIR / f"daily.{os.getpid()}.npz"
        np.savez(tmp, **{f: p.daily(f) for f in FIELDS})
        tmp.replace(totals)
    z = np.load(totals)
    p._daily = {f: z[f] for f in FIELDS}
    return p.slice_to(end)


# ------------------------------------------------------------------ orders

@dataclass
class Orders:
    """One element per order. stop/target are absolute prices (NaN = none); trail is an
    absolute distance from the best price since entry (NaN = none), updated on closed bars."""
    day: np.ndarray
    sym: np.ndarray
    signal_bar: np.ndarray
    side: np.ndarray            # +1 long, -1 short
    weight: np.ndarray
    stop: np.ndarray | None = None
    target: np.ndarray | None = None
    trail: np.ndarray | None = None
    exit_bar: np.ndarray | None = None  # decision bar; 9999 or omitted = hold to the close

    def __post_init__(self):
        n = len(self.day)
        for f, t in (("day", np.int64), ("sym", np.int64), ("signal_bar", np.int64),
                     ("side", np.int64), ("weight", np.float64)):
            setattr(self, f, np.asarray(getattr(self, f), dtype=t))
        for f in ("stop", "target", "trail"):
            v = getattr(self, f)
            setattr(self, f, np.full(n, np.nan) if v is None else np.asarray(v, dtype=np.float64))
        self.exit_bar = np.full(n, 9999, np.int64) if self.exit_bar is None else np.asarray(self.exit_bar, np.int64)
        assert all(len(getattr(self, f)) == n for f in self.__dataclass_fields__), "order columns differ in length"
        assert np.isin(self.side, (-1, 1)).all() and (self.weight > 0).all(), "side must be +-1 and weight > 0"
        # Stable sort: ties on the same bar keep the strategy's own priority.
        k = np.lexsort((np.arange(n), self.signal_bar, self.day))
        for f in self.__dataclass_fields__:
            setattr(self, f, getattr(self, f)[k])

    def __len__(self) -> int:
        return len(self.day)

    @classmethod
    def from_rows(cls, rows: list[dict]) -> "Orders":
        """Rows with keys day, sym, signal_bar, side, weight and optionally the rest."""
        def col(name, default):
            return np.array([r.get(name, default) for r in rows], dtype=float)
        return cls(col("day", 0), col("sym", 0), col("signal_bar", 0), col("side", 1), col("weight", 1),
                   col("stop", np.nan), col("target", np.nan), col("trail", np.nan), col("exit_bar", 9999))


# ------------------------------------------------------------------ simulation

REASONS = ("close", "stop", "target", "signal")


@njit(cache=True)
def _day(o, h, lo, c, nb, sym, sig, side, weight, stop, target, trail, exit_bar, cost, max_gross,
         f_in, f_out, f_ein, f_eout, f_w, f_why, path):
    """One session. Weights and P&L are in units of start-of-day equity."""
    m = len(sym)
    alive = np.zeros(m, np.int64)
    best = np.zeros(m)
    level = stop.copy()
    cash = 0.0
    gross = 0.0
    nxt = 0
    for t in range(nb):
        # Decided exits first: they free room for this bar's entries.
        for i in range(m):
            if alive[i] == 1 and exit_bar[i] + 1 <= t:
                s = sym[i]
                f_out[i] = o[s, t]
                f_eout[i] = t
                f_why[i] = 3
                alive[i] = 2
        for i in range(m):
            if alive[i] == 2 and f_eout[i] == t and f_why[i] == 3:
                r = side[i] * (f_out[i] / f_in[i] - 1.0)
                cash += f_w[i] * (r - cost * f_out[i] / f_in[i])
                gross -= f_w[i]
        while nxt < m and sig[nxt] + 1 <= t:
            i = nxt
            nxt += 1
            if sig[i] + 1 != t or exit_bar[i] <= sig[i]:
                continue
            px = o[sym[i], t]
            if not px > 0:
                continue
            # Already through the stop at the fill: the setup is void.
            if (side[i] == 1 and px <= stop[i]) or (side[i] == -1 and px >= stop[i]):
                continue
            w = min(weight[i], max_gross - gross)
            if w < 0.05 * weight[i] or w <= 0:
                continue
            f_in[i] = px
            f_ein[i] = t
            f_w[i] = w
            gross += w
            cash -= w * cost
            alive[i] = 1
            best[i] = px
            if trail[i] > 0:
                lv = px - side[i] * trail[i]
                if not (level[i] == level[i]) or side[i] * (lv - level[i]) > 0:
                    level[i] = lv
        value = cash
        for i in range(m):
            if alive[i] != 1:
                continue
            s = sym[i]
            why = -1
            px = 0.0
            if side[i] == 1:
                if lo[s, t] <= level[i]:
                    px = min(level[i], o[s, t]); why = 1
                elif h[s, t] >= target[i]:
                    px = max(target[i], o[s, t]); why = 2
            else:
                if h[s, t] >= level[i]:
                    px = max(level[i], o[s, t]); why = 1
                elif lo[s, t] <= target[i]:
                    px = min(target[i], o[s, t]); why = 2
            if why < 0 and t == nb - 1:
                px = c[s, t]; why = 0
            if why >= 0:
                f_out[i] = px
                f_eout[i] = t
                f_why[i] = why
                alive[i] = 2
                pnl = f_w[i] * (side[i] * (px / f_in[i] - 1.0) - cost * px / f_in[i])
                cash += pnl
                value += pnl
                gross -= f_w[i]
                continue
            value += f_w[i] * side[i] * (c[s, t] / f_in[i] - 1.0)
            if trail[i] > 0:
                x = c[s, t]
                if side[i] * (x - best[i]) > 0:
                    best[i] = x
                    lv = x - side[i] * trail[i]
                    if not (level[i] == level[i]) or side[i] * (lv - level[i]) > 0:
                        level[i] = lv
        path[t] = value
    return cash


def load_bars(panel: Panel, orders: Orders) -> dict:
    """{(day, sym): float64 (4, 390) open/high/low/close} for every ordered stock-day. Pass
    it to several simulate() calls on the same orders to read the disk once."""
    out = {}
    for d, s in dict.fromkeys(zip(orders.day.tolist(), orders.sym.tolist())):
        if isinstance(panel.open, Bars):
            x = panel.open._cut(panel.open.store.stock_day(d, s)[:4], d)
        else:
            x = np.stack([getattr(panel, f)[d, s] for f in FIELDS[:4]])
        out[d, s] = x
    return out


def simulate(panel: Panel, orders: Orders, start: str = DEV[0], end: str = DEV[1],
             cost_bps: float = HEADLINE_COST, max_gross: float = 1.0, bars: dict | None = None) -> dict:
    """Daily returns, marked-to-the-minute drawdown and the trade list."""
    a, b = panel.day(start), int(np.searchsorted(panel.dates, end, side="right"))
    bad = ~panel.tradable[orders.day, orders.sym] & ~np.isin(panel.symbols[orders.sym], BENCH)
    if bad.any():
        raise ValueError(f"{int(bad.sum())} orders in stocks that are not tradable members that day")
    if bars is None:
        bars = load_bars(panel, orders)
    n = b - a
    ret = np.zeros(n)
    equity, peak, max_dd = 1.0, 1.0, 0.0
    trades = []
    lo_i = np.searchsorted(orders.day, np.arange(a, b))
    hi_i = np.searchsorted(orders.day, np.arange(a, b), side="right")
    for k in range(n):
        i, j = lo_i[k], hi_i[k]
        if i == j:
            continue
        d = a + k
        nb = int(panel.nbars[d])
        used, local = np.unique(orders.sym[i:j], return_inverse=True)
        ohlc = np.stack([bars[d, u] for u in used.tolist()], axis=1).astype(np.float64)
        m = j - i
        f_in, f_out, f_w = np.full(m, np.nan), np.full(m, np.nan), np.zeros(m)
        f_ein, f_eout, f_why = np.full(m, -1), np.full(m, -1), np.zeros(m, np.int64)
        path = np.zeros(nb)
        r = _day(*ohlc, nb, local.astype(np.int64), orders.signal_bar[i:j], orders.side[i:j], orders.weight[i:j],
                 orders.stop[i:j], orders.target[i:j], orders.trail[i:j], orders.exit_bar[i:j],
                 cost_bps / 1e4, max_gross, f_in, f_out, f_ein, f_eout, f_w, f_why, path)
        curve = equity * (1 + path)
        peaks = np.maximum.accumulate(np.r_[peak, curve])[1:]
        max_dd = max(max_dd, float((1 - curve / peaks).max()))
        peak = float(peaks[-1])
        ret[k] = r
        equity *= 1 + r
        for q in np.flatnonzero(f_ein >= 0):
            g = orders.side[i + q] * (f_out[q] / f_in[q] - 1)
            trades.append((d, orders.sym[i + q], orders.side[i + q], f_ein[q], f_eout[q], f_in[q], f_out[q], f_w[q],
                           g, g - cost_bps / 1e4 * (1 + f_out[q] / f_in[q]), f_why[q]))
    cols = ("day", "sym", "side", "entry_bar", "exit_bar", "entry", "exit", "weight", "gross", "net", "reason")
    t = {c: np.array([x[q] for x in trades]) for q, c in enumerate(cols)}
    return {"dates": panel.dates[a:b], "ret": ret, "equity": np.cumprod(1 + ret), "max_dd": max_dd, "trades": t}


# ------------------------------------------------------------------ statistics

def stats(res: dict) -> dict:
    """Summary of a simulation. Returns are fractions; trade figures are in basis points."""
    r, t = res["ret"], res["trades"]
    years = len(r) / 252
    total = float(res["equity"][-1])
    vol = float(r.std(ddof=1)) if len(r) > 1 else 0.0
    k = len(t["day"])
    out = {"cagr": total ** (1 / years) - 1 if total > 0 else -1.0, "total": total - 1, "max_dd": res["max_dd"],
           "sharpe": float(r.mean() / vol * 252**0.5) if vol > 0 else 0.0, "vol": vol * 252**0.5,
           "tstat": float(r.mean() / vol * len(r) ** 0.5) if vol > 0 else 0.0,
           "days": len(r), "days_traded": int(len(np.unique(t["day"]))) if k else 0, "trades": k,
           "win_day": float((r[r != 0] > 0).mean()) if (r != 0).any() else 0.0}
    if k:
        net, w = t["net"], t["weight"]
        pnl = net * w
        loss = -pnl[pnl < 0].sum()
        out |= {"win_rate": float((net > 0).mean()), "avg_gross_bp": float(t["gross"].mean() * 1e4),
                "avg_net_bp": float(net.mean() * 1e4),
                "profit_factor": float(pnl[pnl > 0].sum() / loss) if loss > 0 else None,
                "avg_hold_min": float((t["exit_bar"] - t["entry_bar"]).mean()),
                "turnover_per_day": float(2 * w.sum() / len(r)),
                "long_share": float((t["side"] > 0).mean())}
    return {a: round(b, 6) if isinstance(b, float) else b for a, b in out.items()}


def buy_hold(panel: Panel, symbol: str, start: str, end: str) -> dict:
    """Close-to-close hold of a benchmark. Prices are split-adjusted, dividends excluded."""
    a, b = panel.day(start), int(np.searchsorted(panel.dates, end, side="right"))
    c = panel.daily("close")[a:b, panel.sym(symbol)]
    first = panel.daily("open")[a, panel.sym(symbol)]
    ret = c / np.r_[first, c[:-1]] - 1
    eq = np.cumprod(1 + ret)
    return {"dates": panel.dates[a:b], "ret": ret, "equity": eq,
            "max_dd": float((1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:]).max()),
            "trades": {"day": np.array([])}}


def block_bootstrap_p(ret: np.ndarray, block: int = 10, n: int = 5000, seed: int = 7) -> float:
    """One-sided p-value for mean daily return <= 0 (circular block bootstrap)."""
    rng = np.random.default_rng(seed)
    x = ret - ret.mean()
    T = len(x)
    k = -(-T // block)
    hits = 0
    for _ in range(n):
        idx = (rng.integers(0, T, k)[:, None] + np.arange(block)).ravel()[:T] % T
        hits += x[idx].mean() >= ret.mean()
    return (hits + 1) / (n + 1)
