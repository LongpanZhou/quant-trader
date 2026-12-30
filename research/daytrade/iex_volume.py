"""How would the opening-volume rule have traded on the free live feed?

    python research/daytrade/iex_volume.py     # needs the Alpaca keys and the research panel; under a minute, market data only

The backtest compares the whole market's volume; live, the free feed shows IEX only (2-3%). This downloads IEX's 15-minute bars for as far
back as Alpaca has them, takes the rule's volume decision from them, and trades it at the same prices and costs as the backtest.
"""
from datetime import datetime

import numpy as np
import pandas as pd

import relvol_noise
from overlay import stats
from paper import NY, Alpaca


def ratio(bars: list[dict], dates: np.ndarray) -> np.ndarray:
    """IEX volume of the first 15 minutes over its average on the 14 sessions before. NaN where a session is missing."""
    first = {}
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if (t.hour, t.minute) == (9, 30):
            first[f"{t:%Y-%m-%d}"] = float(b["v"])
    v = pd.Series(first, dtype=float).reindex(dates)
    return (v / v.rolling(14).mean().shift(1)).to_numpy()


def compare(D, h, on, iex: np.ndarray) -> list[str]:
    have = np.isfinite(iex) & (np.arange(len(h)) >= 253)
    if have.sum() < 60:
        return [f"only {have.sum()} sessions with IEX volume: too few"]
    first = str(D.dates[have][0])
    out = [f"IEX volume from {first}, {have.sum()} sessions. CAGR / Sharpe / drawdown"]
    for name, k in {f"{first[:7]} to 2023-12": have & (D.dates < "2024"), "2024-2026": have & (D.dates >= "2024")}.items():
        if k.sum() < 60:
            continue
        show = lambda label, use: "  {:22s} {cagr:6.1%} / {sharpe:.2f} / {max_dd:.1%}".format(label, **stats((h + np.where(use, on, 0))[k]))
        gap = np.log(iex[k] / D.relvol[k])
        out += [name, show("QQQ held", np.zeros(len(h), bool)), show("whole market's volume", D.relvol > 1), show("IEX volume", iex > 1),
                f"  error of the IEX reading {gap.std():.0%}; {((iex > 1) != (D.relvol > 1))[k].mean():.0%} of days decided differently"]
    return out


def main() -> None:
    api = Alpaca()
    D, h, on = relvol_noise.setup()
    start, end = (datetime.fromisoformat(str(d)).replace(tzinfo=NY) for d in (D.dates[0], D.dates[-1]))
    bars = api.bars("QQQ", start, end.replace(hour=17), "iex", "15Min")
    print("\n".join(compare(D, h, on, ratio(bars, D.dates))))


if __name__ == "__main__":
    main()
