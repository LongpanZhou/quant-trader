"""Does the daily simulator reproduce the published real-minute curves in the US? Run before any foreign data is opened."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import daily_sim as S

ROOT = Path(__file__).resolve().parents[2]


def us() -> tuple[pd.DataFrame, pd.Series]:
    p = pd.read_parquet(ROOT / "data" / "intraday-hf" / "QQQ-1d-yahoo.parquet")
    p.index = pd.to_datetime(p["date"])
    k = p.adjclose / p.close
    px = pd.DataFrame({"o": p.open * k, "h": p.high * k, "l": p.low * k, "c": p.adjclose})
    irx = pd.read_parquet(ROOT / "data" / "external" / "IRX.parquet")
    return px, pd.Series(irx.close.to_numpy(float) / 100, index=pd.to_datetime(irx.date))


def main() -> None:
    px, rate = us()
    d = S.market(px, rate)
    v = pd.read_parquet(ROOT / "data" / "external" / "VIX.parquet")
    vix = pd.Series(v.close.to_numpy(float), index=pd.to_datetime(v.date))
    a = json.loads((ROOT / "web/public/data/compare/all.json").read_text(encoding="utf-8"))
    idx = pd.to_datetime(a["dates"])
    real = {s["id"]: pd.Series(s["values"], index=idx, dtype=float).pct_change() for s in a["series"]} 
    real["hold"], real["hold 3x"] = real["qqq"], real["tqqq"]
    for name, rule in S.RULES.items():
        if name not in real:
            continue
        for label, r in ((name, rule), *([(name + " (volatility for VIX)", S.regime_switch)] if "switch" in name else [])):
            args = S.regime_switch(d, vix) if "regime" in name and "for VIX" not in label else r(d)
            x = S.simulate(d, *args, bps=1.0)
            y = real[name].iloc[1:]
            x = x.reindex(y.index)
            c = d.cash.reindex(y.index)
            print(f"{label:46s} Sharpe here {S.sharpe(x - c):5.2f}  published {S.sharpe(y - c):5.2f}  daily correlation {np.corrcoef(x, y)[0, 1]:.3f}")


if __name__ == "__main__":
    main()
