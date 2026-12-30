"""Checks iex_volume.py without the network. Run: python research/daytrade/test_iex_volume.py"""
from datetime import datetime, timedelta, timezone

import numpy as np

import iex_volume as X
import relvol_noise

D, h, on = relvol_noise.setup()


def bars(share):
    out = []
    for d, date in enumerate(D.dates):
        t = datetime.fromisoformat(str(date)).replace(hour=9, minute=30, tzinfo=X.NY).astimezone(timezone.utc)
        for k, v in ((-1, 9e9), (0, D.q[d][4, :15].sum() * share), (1, 5e9)):      # neighbours must be ignored
            out.append({"t": (t + timedelta(minutes=15 * k)).strftime("%Y-%m-%dT%H:%M:%SZ"), "v": v})
    return out


def test_a_fixed_share_of_the_volume_gives_the_same_decisions():
    r = X.ratio(bars(0.025), D.dates)
    ok = np.isfinite(D.relvol)
    assert np.allclose(r[ok], D.relvol[ok]) and "0% of days decided differently" in X.compare(D, h, on, r)[-1]


def test_missing_sessions_are_left_out():
    r = X.ratio(bars(0.025)[3 * 1500:], D.dates)
    assert np.isnan(r[:1514]).all() and np.isfinite(r[1514:]).all() and str(D.dates[1514]) in X.compare(D, h, on, r)[0]
    assert "too few" in X.compare(D, h, on, np.full(len(h), np.nan))[0]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
