"""The figures and claims typed by hand into records.py and the page still agree with the published results and the stress checks
(stress/*.json, written by late_orders.py, relvol_noise.py and tqqq.py). Needs no market data.

    python research/daytrade/test_text.py
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
B = json.loads((HERE.parents[1] / "web/public/data/daytrade/switch.json").read_text(encoding="utf-8"))
PAGE = re.sub(r"\s+", " ", (HERE.parents[1] / "web/components/daytrade-switch.tsx").read_text(encoding="utf-8"))
LATE, ERRORS, TQQQ, SESSION, MARKETS = (json.loads((HERE / "stress" / f"{n}.json").read_text(encoding="utf-8")) for n in ("late_orders", "relvol_noise", "tqqq", "session_only", "markets"))
LOG = (HERE / "README.md").read_text(encoding="utf-8")
ROWS = {r["slug"]: r for r in B["rows"]}
OLD, NEW = "2017-2023", "2024-2026"


def says(slug: str, words: str) -> None:
    """The claim being checked is still on the page; if it was reworded, change the check with it."""
    assert words in json.dumps(ROWS[slug], ensure_ascii=False), f"{slug} no longer says: {words}"


def at(slug, period, case="main"):
    return ROWS[slug]["periods"][period][case]


def beats(slug, period, case="main") -> bool:
    return better(at(slug, period, case), at(slug, period, "qqq"))


def better(x, q) -> bool:
    return x["cagr"] > q["cagr"] and x["sharpe"] > q["sharpe"] and x["max_dd"] <= q["max_dd"]


def pct(x: float) -> str:
    return f"{x:.1%}"


def test_beats():
    for slug, r in ROWS.items():
        assert r["beats"] == (beats(slug, OLD) and beats(slug, NEW)), slug


def test_relvol():
    dd, qqq = pct(at("relvol", OLD)["max_dd"]), pct(at("relvol", OLD, "qqq")["max_dd"])
    says("relvol", f"by a hair in 2017-2023 ({dd} against {qqq})")
    says("relvol", "unlucky draws of delayed orders miss it, as does an account of $1 million")
    assert not beats("relvol", OLD, "worst_seed") and at("relvol", OLD, "1m")["max_dd"] > at("relvol", OLD, "qqq")["max_dd"]
    says("relvol", "short-term tax it trailed QQQ in those years")
    assert at("relvol", OLD, "after_tax") < at("relvol", OLD, "qqq_after_tax")
    says("relvol", "without its ten best days it added nothing")
    assert at("relvol", OLD, "without_best_10") <= 0
    says("relvol", "Sharpe is no better than QQQ's")
    assert round(at("relvol", OLD, "flat3")["sharpe"], 2) <= round(at("relvol", OLD, "qqq")["sharpe"], 2)


def test_opening_rules():
    says("drive", "not at a flat 2 bp per side")
    says("semis", "not in 2017-2023 once the spread widens")
    assert not beats("drive", OLD, "flat2") and not beats("drive", OLD) and not beats("semis", OLD)
    says("semis", "correlation about 0.5")
    assert round(ROWS["semis"]["corr"]["drive"], 1) == 0.5


def test_blend():
    says("blend", "no better than QQQ's half of the time")
    assert 0.45 < at("blend", NEW, "chance") < 0.55
    says("blend", "trails QQQ there at 2 bp per side, at $1 million and after tax")
    assert not beats("blend", NEW, "flat2") and not beats("blend", NEW, "1m")
    assert at("blend", NEW, "after_tax") < at("blend", NEW, "qqq_after_tax")


def test_failed_rules():
    qqq = pct(at("vwap", NEW, "qqq")["cagr"])
    for slug in ("vwap", "late"):
        says(slug, f"{pct(at(slug, NEW)['cagr'])} a year in 2024-2026 against QQQ's {qqq}")
    says("upvolume", f"{pct(at('upvolume', OLD)['cagr'])} a year in 2017-2023, then a lower return and Sharpe and a deeper drawdown")
    x, q = at("upvolume", NEW), at("upvolume", NEW, "qqq")
    assert x["cagr"] < q["cagr"] and x["sharpe"] < q["sharpe"] and x["max_dd"] > q["max_dd"]
    says("fomc", "a fraction of a percent, in the wrong direction after 2023")
    assert -0.01 < at("fomc", NEW)["cagr"] - at("fomc", NEW, "qqq")["cagr"] < 0


def test_stress_files_are_from_the_same_data():
    for p in (OLD, NEW):
        for m in ("cagr", "sharpe", "max_dd"):
            assert abs(LATE["qqq"][p][m] - at("relvol", p, "qqq")[m]) < 1e-4, "rerun late_orders.py, relvol_noise.py and tqqq.py"


def test_volume_errors_and_1001():
    says("relvol", f"with readings 10% off, the 2017-2023 drawdown is {pct(ERRORS[OLD]['10%']['max_dd'])}, deeper than QQQ's")
    assert ERRORS[OLD]["10%"]["max_dd"] > at("relvol", OLD, "qqq")["max_dd"]
    a, b = (LATE["at_1001"]["relvol"][p] for p in (OLD, NEW))
    says("relvol", f"{pct(a['cagr'])} a year with a {pct(a['max_dd'])} drawdown, then {pct(b['cagr'])} with {pct(b['max_dd'])}")
    a, b = (LATE["at_1001"]["pair"][p] for p in (OLD, NEW))
    says("pair", f"it made {pct(a['cagr'])} and {pct(b['cagr'])} a year")


def test_late_orders():
    says("pair", "with every order 30 minutes late it still beat QQQ in both periods")
    assert "up to 30 minutes late, opening volume, noise area and their half-and-half mix still beat QQQ in both periods" in PAGE
    for slug in ("relvol", "noise", "pair"):
        for minutes, x in LATE["late"][slug].items():
            assert all(better(x[p], LATE["qqq"][p]) for p in (OLD, NEW)), (slug, minutes)
    worst = LATE["worst_night"]["relvol"]
    assert f"one bad night in March 2020 would have cost opening volume {-worst['added']:.0%} more than holding QQQ" in PAGE
    assert worst["date"].startswith("2020-03")


def test_catching_up():
    x, q = LATE["relvol_decided_late"], LATE["qqq"]
    assert f"decided at 11:30 still does ({pct(x['105'][OLD]['cagr'])} and {pct(x['105'][NEW]['cagr'])} a year), at 12:30 no longer" in LOG
    assert all(better(x[m][p], q[p]) for m in ("45", "75", "105") for p in (OLD, NEW)) and not better(x["165"][OLD], q[OLD])


def test_tqqq():
    for slug in ("relvol", "pair"):
        (a, b), (x, y) = ([TQQQ[s][p] for p in (OLD, NEW)] for s in (slug, "tqqq"))
        for words in (f"{pct(a['cagr'])} against {pct(x['cagr'])} a year, then {pct(b['cagr'])} against {pct(y['cagr'])}",
                      f"worst drops of {pct(a['max_dd'])} and {pct(b['max_dd'])}"):
            says(slug, words)
    assert "only opening volume and its mix with noise area beat holding TQQQ in both periods" in PAGE
    assert {s for s, x in TQQQ.items() if NEW in x and s != "tqqq" and x[OLD]["beats"] and x[NEW]["beats"]} == {"relvol", "pair"}


def test_overnight():
    x = SESSION["2016-2023"]
    for slug in ROWS:
        says(slug, f"TQQQ made {pct(x['session'])} a year from open to close before costs, {pct(x['session_1c'])} after one cent a share per order, "
                   f"and {pct(x['held'])} held day and night")


def test_other_markets():
    lost = sum(x < 0 for x in MARKETS.values())
    assert (lost, len(MARKETS)) == (6, 8) and min(MARKETS["SPY"], MARKETS["SMH"]) > 0
    says("noise", "The same rule on eight other markets")
    says("noise", "Failed on six of eight in 2016-2023")


def test_research_log():
    """The tables and main figures of README.md for the ten rules."""
    three = lambda x: f"{x['cagr']:.1%} / {x['sharpe']:.2f} / {x['max_dd']:.1%}"
    now = LOG[LOG.index("### The realistic assessment"):]
    assert f"| QQQ | {three(at('pair', OLD, 'qqq'))} | {three(at('pair', NEW, 'qqq'))} |" in now
    for slug in ("relvol", "noise", "blend", "drive", "semis"):
        line = next(x for x in now.splitlines() if x.startswith(f"| `{slug}`"))
        assert f"| {three(at(slug, OLD))} | {three(at(slug, NEW))} | {'**yes**' if ROWS[slug]['beats'] else 'no'}" in line, line
    line = next(x for x in LOG.splitlines() if x.startswith("| `pair`: noise area"))
    assert f"| {three(at('pair', OLD))} | {three(at('pair', NEW))} | **yes**" in line, line
    assert f"Its added return has t = {at('pair', OLD, 't_added'):.1f} and {at('pair', NEW, 't_added'):.1f}." in LOG
    for case in ("flat3", "1m", "worst_seed"):
        assert beats("pair", OLD, case) and beats("pair", NEW, case), case
    for p in (OLD, NEW):
        tax = [at("pair", p, "qqq_after_tax"), *(at(s, p, "after_tax") for s in ("relvol", "noise", "blend"))]
        assert all(pct(x) in now for x in tax), (p, [pct(x) for x in tax])
        assert three(TQQQ["tqqq"][p]) in now and three(TQQQ["relvol"][p]) in now and three(TQQQ["pair"][p]) in LOG, p


def test_luck():
    a, b = ([f"{at(s, p, 'luck'):.1%}" for s in ("relvol", "pair", "noise", "blend")] for p in (NEW, OLD))
    assert f"{a[0]} for relvol, {a[1]} for pair, {a[2]} for noise and {a[3]} for blend in 2024-2026" in LOG
    assert f"where rules were tuned, {b[0]}, {b[1]}, {b[2]} and {b[3]}." in LOG and len(ROWS) == 10 and "the best of ten worthless rules" in LOG


def test_number_of_settings():
    import families
    import families6

    def settings(grid):
        return math.prod(len(v) for v in grid[1])

    says("relvol", f"from {settings(families6.GRID['relvol'])} settings")
    says("semis", f"{settings(families6.GRID['semis'])} settings on 2016-2023")
    says("drive", f"among {settings(families.GRID['drive'])} settings on 2016-2023")


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
