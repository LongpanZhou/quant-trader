"""Find and load the strategies in research/daytrade/strategies/<slug>/strategy.py.

Each module defines META (name, tagline, family, hypothesis, rules, sources), PARAMS
(defaults), NEIGHBOURS ({param: [values]}), VARIANTS_TRIED and signals(panel, **params).
Optional MAX_GROSS: the intraday leverage cap, as a multiple of equity (default 1.0, at most 4.0).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
STRATEGIES = HERE / "strategies"

# Switched off: not on the website or in the lab. Comment a line out to bring that strategy back,
# then run export.py. Their variants still count as trials in the deflated Sharpe ratio.
PAUSED = {
    "capitulation-bounce",
    "first-half-hour-reversal",
    "gap-and-go",
    "gap-fade",
    "last-half-hour-momentum",
    "noise-area-momentum",
    "orb-stocks-in-play",
    "relative-reversal",
    "vwap-reversion",
    "vwap-trend-stocks",
}


# Round-2 ideas rejected before they became a strategy folder. They were tried, so they count.
EXTRA_TRIALS = {
    "index rules: fewer noise-area trades, opening-range breakout, last half hour": 15,
    "timing rules: volatility, sell-offs, gaps, macro days, month-end, and 4 control tests": 48,
    "stock rules: overnight/intraday persistence, gaps, periodicity, reversal, lead-lag, 1 baseline": 32,
    "overlay.py: QQQ held plus noise-area-tqqq at half size": 1,
    "futures.py: noise-area-momentum at futures costs, 1x, 2x, on QQQ, on the trend core": 4,
    "multi.py: VWAP, opening range and first-half-hour rules on QQQ, and the rule on TQQQ": 4,
    "round4.py: late day, rebound and month-end rules at itemised costs, noise area on eight markets": 4,
    "round5.py: 85 cells alone and in two shapes around QQQ, five on TQQQ, one blend, 16 neighbours looked at afterwards": 277,
    "round6.py: 59 cells of ten published mechanisms, 3 neighbours looked at afterwards": 62,
    "round7.py: 53 cells of ten readings, two mixes of rules": 55,
    "tqqq.py: stepping aside around TQQQ (noise, relvol, their average) and the chip lead at half size": 4,
}


def all_slugs() -> list[str]:
    return sorted(p.parent.name for p in STRATEGIES.glob("*/strategy.py"))


def slugs() -> list[str]:
    return [s for s in all_slugs() if s not in PAUSED]


def trials() -> int:
    """Every variant tried in the whole programme, published or not."""
    return sum(load(s).VARIANTS_TRIED for s in all_slugs()) + sum(EXTRA_TRIALS.values())


def load(slug: str):
    path = STRATEGIES / slug / "strategy.py"
    if not path.is_file() or slug not in all_slugs():
        raise SystemExit(f"unknown strategy {slug!r}; have {', '.join(slugs())}")
    spec = importlib.util.spec_from_file_location("daytrade_" + slug.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.MAX_GROSS = float(getattr(module, "MAX_GROSS", 1.0))
    if not 0 < module.MAX_GROSS <= 4:
        raise SystemExit(f"{slug}: MAX_GROSS must be above 0 and at most 4")
    return module


def save_stress(name: str, results: dict) -> None:
    """Keep a stress check's figures in stress/<name>.json: the pages quote some, and test_text.py compares them."""
    path = Path(__file__).resolve().parent / "stress" / f"{name}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(results, indent=1, default=lambda v: round(float(v), 5)) + "\n", encoding="utf-8")


class BadInput(ValueError):
    """A setting the person running a backtest can correct; the website answers 400 instead of 500."""
