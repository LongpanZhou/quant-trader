"""The lab's reruns of the session switches give the published figures. Needs the market data.

    python research/daytrade/test_run_switch.py
"""
import json
from pathlib import Path

import run_switch
from realistic import ORDER

ROWS = {r["slug"]: r for r in json.loads((Path(__file__).resolve().parents[2] / "web/public/data/daytrade/switch.json").read_text(encoding="utf-8"))["rows"]}
PERIODS = {"2017-2023": ("2017-01-01", "2023-12-31"), "2024-2026": ("2024-01-01", "2026-10-23")}


def run(slug, period="2024-2026", cost=0, **params):
    a, b = PERIODS[period]
    return run_switch.main(["--slug", slug, "--start", a, "--end", b, "--cost", str(cost), "--params", json.dumps(params)])


def same(x, y):
    return all(abs(x[m] - y[m]) < 2e-5 for m in ("cagr", "sharpe", "max_dd"))


def test_defaults_are_the_published_results():
    for slug in ORDER:
        for p in PERIODS:
            x, pub = run(slug, p), ROWS[slug]["periods"][p]
            assert same(x["stats"], pub["main"]) and same(x["benchmark"], pub["qqq"]), (slug, p, x["stats"], pub["main"])


def test_account_size():
    for account, name in ((10_000, "10k"), (1_000_000, "1m")):
        assert same(run("pair", account=account)["stats"], ROWS["pair"]["periods"]["2024-2026"][name])


def test_cost_and_delay_change_the_result():
    base = run("pair")["stats"]
    one, two = (run("pair", cost=c)["stats"]["cagr"] for c in (1, 2))
    assert base["cagr"] > one > two and abs((base["cagr"] - one) - (one - two)) < 0.005
    assert run("pair", late=30)["stats"]["cagr"] != base["cagr"]
    assert run("fomc", cost=50)["benchmark"] == run("fomc")["benchmark"]


def test_bad_settings():
    for bad in ({"late": 0.5}, {"late": -1}, {"late": 61}, {"account": 0}, {"ratio": 1}):
        try:
            run("pair", **bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
