"""Find and load the strategies in research/daytrade/strategies/<slug>/strategy.py.

Each module defines META (name, tagline, family, hypothesis, rules, sources), PARAMS
(defaults), NEIGHBOURS ({param: [values]}), VARIANTS_TRIED and signals(panel, **params).
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
STRATEGIES = HERE / "strategies"


def slugs() -> list[str]:
    return sorted(p.parent.name for p in STRATEGIES.glob("*/strategy.py"))


def load(slug: str):
    path = STRATEGIES / slug / "strategy.py"
    if not path.is_file() or slug not in slugs():
        raise SystemExit(f"unknown strategy {slug!r}; have {', '.join(slugs())}")
    spec = importlib.util.spec_from_file_location("daytrade_" + slug.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
