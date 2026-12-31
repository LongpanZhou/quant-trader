"""The whole of live.py on made-up prices, so it needs no market data and runs on GitHub. Run: python research/daytrade/test_live_anywhere.py"""
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import live
from dates import is_half_day

FOLDER, NEW = Path(tempfile.mkdtemp()), 12
rng = np.random.default_rng(0)
days = [d for d in pd.bdate_range("2025-07-01", "2026-11-10") if d.date() not in {pd.Timestamp(x).date() for x in ("2025-12-25", "2026-01-01")}]


def made_up(price: float) -> pd.DataFrame:
    out = []
    for d in days:
        n = 210 if is_half_day(d.date()) else 390
        close = price * np.exp(np.cumsum(rng.normal(0, 0.0006, n)))
        first = np.r_[price * (1 + rng.normal(0, 0.003)), close[:-1]]
        out.append(pd.DataFrame({"ts": pd.date_range(f"{d.date()} 09:30", periods=n, freq="min", tz="America/New_York").tz_convert("UTC"), "open": first,
                                 "high": np.maximum(first, close) * 1.0002, "low": np.minimum(first, close) * 0.9998, "close": close,
                                 "volume": rng.lognormal(11, 0.6) * rng.lognormal(0, 0.3, n)}))
        price = close[-1]
    return pd.concat(out)


for symbol, price in (("QQQ", 500.0), ("SMH", 250.0)):
    made_up(price).to_parquet(FOLDER / f"{symbol}-1m.parquet")
D = live.Data(FOLDER)
base = json.loads(live.BASE.read_text(encoding="utf-8"))
END = base["rows"][0]["curve"]["dates"][-1]


def test_update_from_start_to_finish():
    known = [d for d in range(len(D.dates)) if D.dates[d] <= END][-live.CHECK:]
    x, _ = live.added(D, known)
    assert set(x) == {r["slug"] for r in base["rows"]}, "a published rule has no daily update"
    live.CHECK_FILE = FOLDER / "check.json"
    live.CHECK_FILE.write_text(json.dumps({"dates": D.dates[known].tolist(), "qqq": live.held(D)[known].tolist(), "added": {r: v.tolist() for r, v in x.items()}}))
    live.check(D)
    live.SITE = FOLDER / "switch.json"
    live.write(live.extend(base, D))
    site = json.loads(live.SITE.read_text(encoding="utf-8"))
    n = sum(d > END for d in D.dates)
    assert n == NEW and site["asOf"] == "2026-11-10" and site["research_end"] == END
    for row, old in zip(site["rows"], base["rows"]):
        k = len(old["curve"]["dates"])
        assert row["periods"] == old["periods"] and row["curve"]["equity"][:k] == old["curve"]["equity"]
        assert row["live"]["sessions"] == n and len(row["curve"]["equity"]) == k + n and row["last"]["did"]
        grown = row["curve"]["equity"][-1] / old["curve"]["equity"][-1] - 1
        assert abs(grown - row["live"]["strategy"]["total"]) < 1e-4
    assert any(row["live"]["traded_days"] for row in site["rows"])


def test_a_second_run_gives_the_same_file():
    a = live.SITE.read_bytes()
    live.write(live.extend(base, live.Data(FOLDER)))
    assert live.SITE.read_bytes() == a


def test_committed_site_file_holds_the_committed_record():
    site = json.loads((live.ROOT / "web" / "public" / "data" / "daytrade" / "switch.json").read_text(encoding="utf-8"))
    for row, old in zip(site["rows"], base["rows"], strict=True):
        assert row["slug"] == old["slug"] and row["periods"] == old["periods"] and row["caveat"] == old["caveat"]
        k = len(old["curve"]["dates"])
        assert row["curve"]["equity"][:k] == old["curve"]["equity"]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
