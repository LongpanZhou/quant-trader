"""Export one research-detail JSON per published strategy.

Combines the old structured strategy page (decision, papers, provenance cards)
with the new full research record (report, hypothesis, spec, code, metrics).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVISIT = ROOT / "research" / "strategies"
NEW = REVISIT
PARENT_PAPERS_PATH = NEW / "PARENT_PAPERS.json"
PARENT_PAPERS = (
    json.loads(PARENT_PAPERS_PATH.read_text(encoding="utf-8"))
    if PARENT_PAPERS_PATH.exists()
    else {"papers": {}, "strategies": {}}
)
WEB = ROOT / "web"
INDEX = WEB / "public" / "data" / "research" / "rebuild.json"
SCREEN = json.loads((NEW / "SCREEN.json").read_text(encoding="utf-8"))["strategies"]
AUDIT = ROOT / "research" / "archive" / "revisit" / "WHY_UNDERPERFORM.md"
OUT = WEB / "public" / "data" / "research"
META = {s["slug"]: s for s in json.loads((NEW / "META.json").read_text(encoding="utf-8"))["strategies"]}
LIBRARY_STATUS = {
    s["slug"]: s.get("status", "verified-full")
    for s in json.loads((NEW / "LIBRARY.json").read_text(encoding="utf-8"))["strategies"]
}
VERIFIED_OVERRIDES = {
    "ratio-froth": {
        "verdict": "Verified - trend/ratio overlay",
        "reason": "2016-2023: 61.56% CAGR / 36.65% drawdown / 1.45 Sharpe; 2024-2026: "
                  "65.40% / 26.50% / 1.40; 2016-2026: 62.21% / 36.65% / 1.43, at 1 bp.",
    },
    "family-regime-switch": {
        "verdict": "Verified - period-dependent overlay",
        "reason": "Full 2016-2026: 63.59% / 31.22% / 1.57 vs ratio-froth "
                  "62.21% / 36.65% / 1.43. The lead is not current: 2025 "
                  "20.27% vs 78.20%, 2026 to October 23 5.36% vs 23.75%, the "
                  "year to October 23, 2026 19.82% vs 39.81%. A mix of two "
                  "strategies made by hand; a research record, not a live edge.",
    },
    "vol-scaled-crash-stop": {
        "verdict": "Verified - vol crash stop",
        "reason": "2016-2023: 57.65% CAGR / 37.88% drawdown / 1.39 Sharpe; "
                  "2024-2026: 34.89% CAGR; 2016-2026: 51.32% / 37.88% / 1.26, at 1 bp.",
    },
}

BRIEF_CAVEATS = {
    "ratio-froth": (
        "Its settings were picked on data that includes 2024-2026: the 200-day average and the 0.18 limit are one of 35 pairs scored on "
        "2017-2026 and 2021-2026, and the base rule came from the same years. No part of 2017-2026 is an independent test. Only sessions after "
        "October 23, 2026 are."
    ),
    "vol-scaled-crash-stop": (
        "Its stop distance (0.7 of the average daily range, 2.5% to 4%) was picked from a sweep on 2017-2026, so its 2024-2026 result is not an "
        "independent test. Only sessions after October 23, 2026 are."
    ),
    "nasdaq-leveraged-trend": (
        "The 165-day average and the 40% volatility target were picked from a five-year sweep that ends in October 2026, so its 2024-2026 result "
        "is not an independent test. Only sessions after October 23, 2026 are."
    ),
    "vol-term-structure": (
        "It takes its 165-day trend length from a five-year sweep that ends in October 2026, so its 2024-2026 result is only partly independent."
    ),
    "family-intraday-microstructure-day": (
        "It was kept because its full 2016-2026 result passed, and that depends on 2024-2026, so those years are not an independent test. It "
        "trades often: at 5 bp per side it makes 17.2% a year instead of 41%."
    ),
    "family-regime-switch": (
        "The lead over the full window depends on the period: 2025 20.27% vs ratio-froth 78.20%; "
        "2026 to October 23 5.36% vs 23.75%; the year to October 23, 2026 19.82% vs 39.81%; "
        "2024-2026 38.70% vs 65.40% a year. Treat it as a research overlay, not a current edge."
    ),
}

# What the page says when the saved notes describe a plan, a placebo or an older
# version instead of the rule in strategy.py. Checked against the code on 2027-01-01.
BRIEF_OVERRIDES = {
    "overnight-crash-filter": {
        "origin": "The investment rule in Lou, Polk & Skouras's The Day Destroys the Night, Night Extends the Day. Trading QQQ and the position limits are our own choices.",
        "mechanism": "Lou, Polk and Skouras find that years of high overnight returns are followed by low returns during the day. They read it as enthusiastic investors pushing prices up at the open and others selling into it later.",
        "steps": [
                "Each month, compound SPY's overnight returns (close to next open, dividends included).",
                "Average them with a weight of 1/121 on the newest month, which halves a month's weight after about seven years.",
                "On the first session of a quarter, compare the average with its own history: z is how many standard deviations it is above its mean so far.",
                "Hold minus z times the account in QQQ from the next open: long if z is negative, short if positive. Limits: 3 times long (with TQQQ), 2 times short.",
                "Keep the money not in QQQ or TQQQ in T-bills."
        ],
        "caveat": "The main finding reproduces on SPY for the paper's own years, but the rule was short most of the time from 2016 while QQQ rose 19.6% a year. The paper measures return beyond market risk, not total return. 5 bp per side barely changes the result; the borrow fee is charged at 0.5% a year.",
    },
    "intraday-momentum": {
        "origin": "The timing strategy in Baltussen, Da, Lammers & Martens (2021), Hedging demand and market intraday momentum. Using QQQ instead of futures is our own choice.",
        "mechanism": "Option dealers and leveraged funds hedge near the close in the direction of the day's move, which pushes the last half hour the same way.",
        "steps": [
                "At 15:30, measure QQQ's return since the previous session's close.",
                "If it is positive, buy QQQ with the whole account; otherwise short the same amount.",
                "Close the position at the 15:59 open. Hold cash the rest of the time.",
                "Skip days with an early close."
        ],
        "caveat": "Before costs it made 5.8% a year to May 2020 and lost 0.2% a year after. It trades twice a day, so each basis point per side costs about 5 points a year: at 5 bp it loses 20.6% a year. It closes every day, so no borrow fee applies.",
    },
    "letf-rebalance-flow": {
        "origin": "Adapted from the leveraged-ETF strategy in Barbon, Beckmeyer, Buraschi & Moerke. Ranking QQQ against its own past, instead of stocks against each other, is our own choice.",
        "mechanism": "A leveraged fund must buy after a rise and sell after a fall to keep its leverage, and does so near the close. Large forced trades may push prices the same way for the last half hour.",
        "steps": [
                "At 15:30, work out the funds' required trade: leverage x (leverage - 1) x assets x QQQ's return since yesterday's close, added over QLD, TQQQ, PSQ, QID and SQQQ.",
                "Divide it by QQQ's average dollar volume in the last half hour over the past 21 sessions.",
                "Compare the result with the past 252 sessions (at least 60).",
                "Top tenth: buy QQQ with the whole account. Bottom tenth: short the same amount. Otherwise stay in cash.",
                "Close the position at the 15:59 open. Skip days with an early close."
        ],
        "caveat": "This is an application of the paper, not a copy. Even before costs the effect on QQQ is not statistically significant, and it has been negative since 2024. The paper's own version of this trade has a Sharpe ratio of 0.05 after costs.",
    },
    "dual-speed-regime": {
        "steps": [
            "Build 60-minute QQQ bars and two averages of their closes, EMA(10) and EMA(30).",
            "Buy TQQQ when EMA(10) is above EMA(30): 100% when the gap is above 0.30%, otherwise 50%. The rest stays in cash.",
            "Keep the position, nights included, while the trend is up. Sell when EMA(10) falls below EMA(30).",
            "Also sell when TQQQ's 60-minute close is more than 2.5 x ATR(14) below its highest 60-minute close since entry, and do not buy again that day.",
        ],
        "caveat": (
            "Holding overnight was chosen after seeing the 2016-2023 results, so those years are not an independent test: 41.2% a year then, "
            "15.0% a year from 2024 to October 23, 2026. At 5 bp per side the full period falls from 33.9% to 27.3% a year. An earlier version "
            "that sold every afternoon made 5.15% a year. The record was corrected on January 1, 2027: the code used to sell at 9:31 every "
            "morning and buy back at 10:30, which was a mistake."
        ),
    },
    "event-risk-overlay": {
        "mechanism": (
            "Hypothesis: the monthly option-expiry session is weak because dealers' hedges roll off and covered-call "
            "writers trade the same settlement. The rule owns TQQQ around that session and steps aside for the session itself."
        ),
        "steps": [
            "Find the monthly expiry session: the third Friday, or the session before it on an exchange holiday.",
            "Hold TQQQ from four sessions before expiry to one session before, and from one to two sessions after, nights included.",
            "Hold T-bills on the expiry session and on every other session.",
            "Halve the TQQQ position when QQQ's 20-session volatility, measured at the prior close, is above 25% a year.",
        ],
    },
    "family-breadth": {
        "why": "Idea: a rally in which the average stock keeps up with the largest ones is safer to own with leverage than a narrow one.",
        "caveat": (
            "It missed its own development target by 1.1 points a year, and its worst drawdown, in the 2022 bear market, was 63.6%. "
            "Narrow markets can also rise for a long time, and then the rule stays out."
        ),
    },
    "family-crypto-risk-appetite": {
        "why": "Idea: Bitcoin trades around the clock and reacts quickly to changes in risk appetite, so its recent trend may show when leverage is rewarded.",
        "caveat": (
            "2023 alone returned 276% and carries much of the record; 2022 lost 58%. Until 2027-01-01 this page showed 46.5% a year with a 52.0% "
            "drawdown, because the Bitcoin prices were dated one day early and the signal saw the next day's price."
        ),
    },
    "family-yen-carry": {
        "caveat": (
            "It returned less than half of TQQQ's 37.5% a year, and lost 65% in 2022. Until 2027-01-01 this page showed 18.2% a year with a 71.5% "
            "drawdown, because the yen prices were dated one day early and the signal saw the next day's price."
        ),
    },
    "family-sector-rotation": {
        "why": "Idea: investors prefer technology to utilities when they want risk, so the XLK/XLU ratio shows their appetite.",
    },
    "family-rates-volatility": {
        "caveat": (
            "The rule was picked after looking at the same 2016-2023 data, so those years are not an independent test. "
            "From 2024 to October 23, 2026 it returned 30.9% a year with a 41.9% drawdown."
        ),
    },
    "relative-value-tqqq": {
        "caveat": (
            "The rule and its settings were chosen on 2016-2023 data. In the years after that it returned 32.1% a year with a 42.5% "
            "drawdown, to October 23, 2026. Nearby settings give uneven results, and the filter lowers leverage but keeps QQQ, so it still "
            "falls in a bear market."
        ),
    },
    "intraday-seasonality": {
        "steps": [
            "At the 15:58 close, measure QQQ's return since its 09:30 open.",
            "If QQQ is down 1% or more, buy TQQQ at the 15:59 open with the whole account.",
            "Sell at 15:01 in the next session.",
            "Hold T-bills at all other times. There is no stop.",
        ],
    },
    "ml-crash-overlay-winner": {
        "mechanism": (
            "TQQQ falls behind three times QQQ's return when the path is choppy. A model estimates each day whether the next five "
            "sessions will be among the worst quarter for that gap, and the rule picks TQQQ, QQQ or T-bills from the estimate."
        ),
        "steps": [
            "Label: whether TQQQ's gap to three times QQQ over the next five sessions falls in the worst quarter.",
            "Inputs: QQQ returns, volatility, skew, drawdown, range, volume and gaps, plus TQQQ's recent gap to three times QQQ.",
            "Model: logistic regression with an L2 penalty of 10, trained on the last 750 sessions and refitted once a year. The last six training rows are dropped so no label reaches into the test year.",
            "Rank today's probability against the past 252 sessions.",
            "Rank below 15%: TQQQ. From 15% to 70%: QQQ. 70% or higher: T-bills.",
            "Keep a position for at least five sessions, except that a move to T-bills happens at once.",
        ],
    },
    "ml-classifier": {
        "mechanism": (
            "Groups past days into three market states without being told what they mean, then holds the asset that did best after "
            "similar days. The groups are rebuilt each month from past data only."
        ),
    },
    "risk-parity-hrp": {
        "mechanism": (
            "Splits a small risky sleeve between QQQ and TQQQ so both add the same risk, and makes the sleeve larger after a short "
            "jump in volatility and smaller when volatility stays high."
        ),
        "steps": [
            "Weight QQQ and TQQQ by the inverse of their 60-session volatility, with TQQQ between 10% and 50% of the sleeve (usually about 25%).",
            "Put 35% of the account in the sleeve. Add or remove up to 20 points as QQQ's 20-session volatility moves above or below its 120-session volatility.",
            "Cut that adjustment by up to 70% when the 120-session volatility is far above its three-year median.",
            "Cap the sleeve so its forecast volatility is at most 18% a year, and keep it between 3% and 60% of the account.",
            "Halve the sleeve when the strategy is 12% below its peak, and cut it to a fifth at 20% below. Restore it at 14% and 6% below.",
            "Hold T-bills with the rest. Every input uses the prior close.",
        ],
    },
    "vol-scaled-crash-stop": {
        "mechanism": "Owns TQQQ every day, holds less when its daily range is wide, and sells for the day when it falls too far below its open.",
        "steps": [
            "Measure TQQQ's average true range over 14 sessions (ATR) as a share of its price, through the prior close.",
            "Hold TQQQ at 4% divided by ATR, between 40% and 100% of the account. The rest is in T-bills.",
            "Set a stop 0.7 x ATR below the session's open, never closer than 2.5% or wider than 4%.",
            "If a one-minute close is below the stop, move to T-bills at the next minute for the rest of the session and the night.",
            "Buy back at the next session's open.",
        ],
    },
    "family-volume-skew": {
        "caveat": (
            "The record depends on 2020: without that year the development return falls from about 42% to 34% a year. "
            "From 2024 to October 23, 2026 it returned 14.9% a year, with a 46% drawdown in 2024. It trades almost every signal day, so "
            "costs matter: in development it earned 19.3% a year at 10 bp per side."
        ),
    },
}

URL_RE = re.compile(r"<?(https?://[^\s>)]+)>?")


def read(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def first(*paths: Path) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None


def rel(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def clean(text: str) -> str:
    text = re.sub(r"<https?://[^>]+>", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "").replace("*", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ,;:-–—")


def first_url(text: str) -> str | None:
    m = URL_RE.search(text)
    return m.group(1).rstrip(".,;") if m else None


def short_role(text: str) -> str:
    low = text.lower()
    if "reject" in low or "not used" in low:
        return "rejected"
    if "counter" in low:
        return "counter-evidence"
    if "inspired" in low:
        return "inspired"
    if "support" in low:
        return "supports"
    if "own" in low:
        return "own test"
    if "benchmark" in low:
        return "benchmark"
    if "test" in low:
        return "tested only"
    return "source"


def field(text: str, name: str) -> str:
    pattern = rf"\*{name}:\*\s*(.+?)(?=\n\s*-\s*\*|\n\s*###|\n\s*##|\Z)"
    m = re.search(pattern, text, re.S | re.I)
    return clean(m.group(1)) if m else ""


def extract_section(markdown: str, keywords: tuple[str, ...]) -> str:
    lines = markdown.splitlines()
    headings = [(i, line) for i, line in enumerate(lines) if line.startswith("## ")]
    for keyword in keywords:
        for i, line in headings:
            if keyword not in line.lower():
                continue
            end = len(lines)
            for j in range(i + 1, len(lines)):
                if lines[j].startswith("## "):
                    end = j
                    break
            return "\n".join(lines[i:end]).strip()
    return ""


def first_paragraph(markdown: str) -> str:
    text = re.sub(r"```.*?```", "", markdown, flags=re.S)
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block or block.startswith(("#", "|", ">")):
            continue
        if re.match(r"^(?:[-*]|\d+[.)])\s+", block):
            continue
        return clean(block)
    return ""


def section_any(markdown: str, keywords: tuple[str, ...]) -> str:
    """Return the first ##/### section whose heading contains a keyword."""
    parts = re.split(r"(?m)^(#{2,3})\s+(.+)$", markdown or "")
    for i in range(1, len(parts) - 2, 3):
        title = parts[i + 1].lower()
        if any(key in title for key in keywords):
            return parts[i + 2].strip()
    return ""


def brief_paragraphs(markdown: str, limit: int = 2) -> str:
    """Readable prose/bullets from a section, without headings or tables."""
    blocks = re.split(r"\n\s*\n", re.sub(r"```.*?```", "", markdown or "", flags=re.S))
    out: list[str] = []
    for block in blocks:
        block = block.strip()
        if not block or block.startswith(("#", "|", ">")):
            continue
        if re.match(r"^(?:[-*]|\d+[.)])\s+", block):
            out.extend(
                item if item.endswith((".", "!", "?", ":")) else item + "."
                for item in list_items(block, 3)
            )
            break
        text = clean(block)
        if text:
            out.append(text)
        if len(out) >= limit and not text.endswith(":"):
            break
    return re.sub(
        r"\s*(?:The (?:family )?hypothesis is|The (?:economic )?claim is|That is)\s*$",
        "",
        " ".join(out)[:1400],
        flags=re.I,
    ).strip()


def section_first(markdown: str, keywords: tuple[str, ...]) -> str:
    """Return the first section matching the keywords in priority order."""
    for key in keywords:
        body = section_any(markdown, (key,))
        if body:
            return body
    return ""


def list_items(markdown: str, limit: int = 6) -> list[str]:
    """Bullets or numbered items from a section, with wrapped lines joined."""
    text = re.sub(r"```.*?```", "", markdown or "", flags=re.S)
    items: list[str] = []
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if current:
                items.append(current)
                current = None
            continue
        match = re.match(r"^(?:[-*]|\d+[.)])\s+(.*)$", line)
        if match:
            if current:
                items.append(current)
            current = match.group(1)
        elif line.startswith(("#", "|", ">")):
            if current:
                items.append(current)
                current = None
        elif current is not None:
            current += " " + line
    if current:
        items.append(current)
    cleaned = [clean(item) for item in items]
    return [item for item in cleaned if item][:limit]


FIELD_LABELS = {
    "source", "sources", "link", "links", "role", "confidence", "consequence",
    "exact claim used", "claim used", "why not used", "evidence", "implication",
    "design choice", "design choices", "shared research harness", "own test",
    "tested and rejected",
}


def source_labels(
    cards: list[dict], papers: list[dict], limit: int = 3,
    roles: tuple[str, ...] = ("inspired", "support", "source"),
    include_papers: bool = True,
) -> list[str]:
    """Citation-like source names from provenance cards or paper links."""
    labels: list[str] = []
    for card in cards:
        source = clean(card.get("source") or "")
        source = re.sub(r"\s*[—–-]\s*https?://\S+", "", source)
        source = re.sub(r"\s*,?\s*https?://\S+", "", source).strip(" .;")
        if not source or source.lower().strip(": ") in FIELD_LABELS:
            continue
        if ".md" in source.lower() or source.lower().startswith("research/"):
            continue
        if "original report" in source.lower() or "report §" in source.lower():
            continue
        role = (card.get("role") or "").lower()
        if not any(key in role for key in roles):
            continue
        if len(source) < 8:
            continue
        if source not in labels:
            labels.append(source)
    for paper in (papers if include_papers else []):
        label = clean(paper.get("label") or "")
        if label and label.lower().strip(": ") not in FIELD_LABELS and len(label) >= 8:
            if label not in labels:
                labels.append(label)
    return labels[:limit]


def provenance_citations(markdown: str, limit: int = 2) -> list[str]:
    """Fallback: read '**Source:** ...' lines from prose provenance files."""
    citations: list[str] = []
    for match in re.finditer(r"\*\*Sources?:\*\*\s*(.+?)(?=\n\s*(?:[-*]|\n)|\Z)", markdown or "", flags=re.S):
        text = clean(match.group(1))
        text = re.sub(r"\s*https?://\S+", "", text).strip(" ,;")
        if text and text not in citations:
            citations.append(text)
        if len(citations) >= limit:
            break
    return citations


CARD_TEXT_REPLACEMENTS = (
    ("research/agents2/dual-speed-regime/report.md (round 2)",
     "the round-2 dual-speed-regime study"),
    ("round-2 report.md and events_final.py",
     "the round-2 event study (204 stop events)"),
    ("report.md and strategy.py", "this project's frozen implementation"),
    ("report.md", "the research record"),
    ("events_final.py", "the event study"),
)


def sanitize_card(card: dict) -> dict:
    """Remove file pointers from card text; keep the substantive claim."""
    out = dict(card)
    for key in ("source", "idea", "role_detail", "evidence"):
        text = str(out.get(key) or "")
        for old, new in CARD_TEXT_REPLACEMENTS:
            text = text.replace(old, new)
        out[key] = text
    return out


def parent_cards(slug: str) -> list[dict]:
    """Papers recovered from the parent/research subagent sessions."""
    cards = []
    for entry in PARENT_PAPERS.get("strategies", {}).get(slug, []):
        paper = PARENT_PAPERS.get("papers", {}).get(entry.get("paper"))
        if not paper:
            continue
        cards.append({
            "idea": entry.get("idea", ""),
            "source": paper.get("source", ""),
            "url": paper.get("url"),
            "source_type": "parent literature",
            "role": entry.get("role", "supports"),
            "role_detail": entry.get("role_detail", ""),
            "evidence": entry.get("evidence", ""),
            "confidence": paper.get("confidence", ""),
        })
    return cards


def first_prose(markdown: str) -> str:
    """First descriptive paragraph, skipping metadata and blockquotes."""
    text = re.sub(r"```.*?```", "", markdown or "", flags=re.S)
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block or block.startswith(("#", "|", ">")):
            continue
        if re.match(r"^(?:[-*]|\d+[.)])\s+", block):
            continue
        if re.match(r"\*\*(?:Slug|Family|Window|Dev|Full|Status|Primary object|Execution|Date|Files|Original|Design date)\b", block):
            continue
        cleaned = clean(block)
        if cleaned.lower().startswith("see ") or ".md" in cleaned.lower():
            continue
        if len(cleaned) >= 50 and not cleaned.endswith(":"):
            return cleaned
    return ""


def looks_truncated(text: str) -> bool:
    low = (text or "").lower().rstrip(" .,;:")
    return low.endswith((
        " was", " were", " the", " and", " of", " to", " a", " an", " is",
        " with", " that", " for", " in", " on", " by", " its", " plus",
    ))


def build_brief(hypothesis_md: str, report_md: str, spec_md: str,
                provenance_md: str, decision: str, papers: list[dict],
                rules: list[str], cards: list[dict] | None = None,
                tagline: str = "", summary: str = "") -> dict:
    labels = source_labels(cards or [], papers)
    inspired = source_labels(cards or [], papers, roles=("inspired", "source"),
                             include_papers=False)
    supporting = source_labels(cards or [], papers, roles=("support",),
                               include_papers=False)
    if not labels:
        labels = provenance_citations(provenance_md)
    decision_text = decision
    if (looks_truncated(decision_text) or len(decision_text or "") < 60) and len(summary or "") > len(decision_text or ""):
        decision_text = summary

    # Where the idea came from.
    origin = ""
    if "where the idea came from" in (provenance_md or "").lower():
        origin = brief_paragraphs(section_any(provenance_md, ("where the idea came from",)), 2)
    if not origin and (
        "manual overlay" in (provenance_md or "").lower()
        or "constructed manually" in (provenance_md or "").lower()
    ):
        origin = (
            "No paper tests the exact switch. It is a manual composite of "
            "family-close-location and ratio-froth; the linked papers support "
            "the LETF and volatility components."
        )
    if not origin and inspired:
        origin = "The idea is adapted from " + "; ".join(inspired[:3]) + "."
    if not origin and supporting:
        origin = (
            "No paper tests this exact rule. The linked papers support the "
            "components listed in Provenance."
        )
    method = source_labels(cards or [], papers, roles=("method",), include_papers=False)
    if not origin and method:
        origin = (
            "No paper tests this trading rule; it is the project's own idea. "
            "The calculation it uses is published: " + "; ".join(method) + "."
        )
    if not origin and papers:
        origin = (
            "No paper tests this exact rule. The linked papers cover the "
            "validation protocol, not the signal."
        )
    if not origin:
        origin = (
            "No external paper is linked. This is an internal research hypothesis: the rule was "
            "generated and tested inside this project, so its origin is the project's own "
            "hypothesis, not a published paper."
        )

    # How it works: prefer the saved mechanism/signal section when the one-line
    # decision is only a placeholder or benchmark boilerplate.
    low_decision = (decision_text or "").lower()
    placeholder = (
        len(decision_text or "") < 70
        or "full-window holdout" in low_decision
        or low_decision.startswith(("new ", "external "))
        or "stated bar" in low_decision
        or "see report" in low_decision
        or low_decision.startswith(("the original", "the round-2 agent", "signal at the close"))
        or ("cagr" in low_decision and "sharpe" in low_decision)
    )
    mechanism_section = section_first(
        hypothesis_md,
        ("claim", "standalone hypothesis", "hypothesis", "mechanism", "signal",
         "exact rules", "rules", "how it works", "economic hypothesis"),
    )
    mechanism = ""
    if not placeholder:
        mechanism = decision_text
    if not mechanism:
        mechanism = (
            first_paragraph(mechanism_section)
            or " ".join(list_items(mechanism_section, 4))
            or first_prose(hypothesis_md)
        )
    if not mechanism:
        mechanism = decision_text or summary
    if looks_truncated(mechanism) or "see report" in mechanism.lower() or ".md" in mechanism.lower():
        summary_ok = (
            summary
            and "stated bar" not in summary.lower()
            and "benchmark" not in summary.lower()
            and len(summary) > 60
        )
        if summary_ok:
            mechanism = summary

    steps = list(rules)
    if not steps:
        steps_section = section_first(
            hypothesis_md,
            ("exact rules", "position rule", "rules", "signal", "how it works"),
        )
        steps = list_items(steps_section or mechanism_section, 6)

    # Why it could work: a full explanatory tagline first, then the
    # pre-registered claim/thesis, then the mechanism explanation.
    why = ""
    if len(tagline or "") >= 70 and not (tagline or "").lower().startswith(
        ("the original", "python port", "new ", "external ")
    ):
        why = tagline
    if not why:
        why = brief_paragraphs(section_first(
            hypothesis_md,
            ("claim", "thesis", "economic hypothesis", "rationale", "hypothesis",
             "expected effect", "idea"),
        ), 2)
    if not why:
        why = brief_paragraphs(section_first(
            report_md, ("standalone idea", "hypothesis", "claim", "thesis")
        ), 2)
    if not why:
        why = brief_paragraphs(section_first(hypothesis_md, ("mechanism",)), 2)
    if not why:
        why = first_prose(hypothesis_md)
    if not why:
        why = tagline or summary

    caveat = brief_paragraphs(section_first(
        report_md, ("recent performance", "not robust", "caveat", "limitation")
    ), 3)
    if not caveat:
        caveat = brief_paragraphs(section_first(
            provenance_md, ("recent performance", "not robust", "caveat", "limitation")
        ), 3)

    # What would falsify it: explicit falsifier sections first.
    falsifiers = list_items(section_first(
        hypothesis_md,
        ("falsifier", "what would prove", "what would falsify", "kill", "rejected if"),
    ), 6)
    if not falsifiers:
        falsifiers = list_items(section_first(
            report_md,
            ("falsifier", "what would prove", "what would falsify", "kill", "rejected if"),
        ), 6)
    if not falsifiers:
        falsifiers = list_items(section_first(
            hypothesis_md, ("caveat", "limitation", "failure mode")
        ), 4)
    if not falsifiers:
        falsifiers = [
            "A negative 2024-2026 holdout.",
            "Full-window CAGR at or below TQQQ's, or a drawdown at or above TQQQ's.",
            "The edge disappearing at 5-10 bp costs.",
        ]

    return {"origin": origin, "mechanism": mechanism, "steps": steps,
            "why": why, "falsifiers": falsifiers, "caveat": caveat}



def parse_bullets(markdown: str) -> tuple[list[dict], list[dict]]:
    """Parse the rich 'Sources' bullets used by the rebuild provenance files."""
    cards: list[dict] = []
    rejected: list[dict] = []
    parts = re.split(r"^(#{2,3})\s+(.+)$", markdown, flags=re.M)
    for i in range(1, len(parts) - 2, 3):
        heading = clean(parts[i + 1])
        body = parts[i + 2]
        starts = [m.start() for m in re.finditer(r"^-\s+\*\*", body, flags=re.M)]
        for k, start in enumerate(starts):
            end = starts[k + 1] if k + 1 < len(starts) else len(body)
            chunk = body[start:end]
            chunk = re.sub(r"^-\s+\*\*", "", chunk, count=1)
            close = chunk.find("**")
            if close < 0:
                continue
            source = clean(chunk[:close])
            rest = chunk[close + 2:]
            url = first_url(rest)
            claim = field(rest, "Claims? used") or field(rest, "Claim")
            role_full = field(rest, "Role")
            confidence = field(rest, "Confidence")
            why = field(rest, "Why not used")
            if not claim:
                text = re.sub(r"^\s*[,–—-]\s*", "", rest)
                text = re.sub(r"^\*[^*]+\*\s*[–—-]\s*", "", text)
                claim = clean(text.split("<http")[0])
            low = heading.lower()
            role = short_role(role_full) if role_full else ""
            if not role:
                if "not used" in low or "rejected" in low or "counter" in low:
                    role = "rejected"
                elif "own test" in low:
                    role = "own test"
                elif "literature" in low or "source" in low:
                    role = "literature"
                elif "benchmark" in low:
                    role = "benchmark"
            if "not used" in low or "rejected" in low or role.lower().startswith("reject"):
                rejected.append({"source": source, "url": url,
                                 "why_rejected": why or claim})
            else:
                section_low = re.sub(r"^\d+[.)]?\s*", "", low).strip()
                paper_section = any(
                    k in section_low
                    for k in ("literature", "sources", "references", "papers", "benchmark")
                )
                own_section = "own test" in section_low
                generic_prov = section_low in {
                    "provenance", "source mapping", "sources and provenance",
                }

                if own_section or (generic_prov and not url):
                    cards.append({
                        "idea": source,
                        "source": "Own test" if own_section else (role or "report"),
                        "url": None,
                        "source_type": heading,
                        "role": "own test" if own_section else "report",
                        "role_detail": role_full,
                        "evidence": claim or clean(rest),
                        "confidence": confidence,
                    })
                elif paper_section:
                    cards.append({
                        "idea": claim or heading,
                        "source": source,
                        "url": url,
                        "source_type": heading,
                        "role": role or "literature",
                        "role_detail": role_full,
                        "evidence": "",
                        "confidence": confidence,
                    })
                else:
                    cards.append({
                        "idea": claim or heading,
                        "source": source,
                        "url": url,
                        "source_type": heading,
                        "role": role or "source",
                        "role_detail": role_full,
                        "evidence": "",
                        "confidence": confidence,
                    })
    return cards, rejected


def parse_citations(markdown: str) -> list[dict]:
    """Parse plain-bullet and numbered citation lists that the rich parser misses."""
    text = re.sub(r"```.*?```", "", markdown or "", flags=re.S)
    items: list[str] = []
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        match = re.match(r"^(?:[-*]|\d+[.)])\s+(.*)$", line)
        if match:
            if current:
                items.append(current)
            current = match.group(1)
        elif not line:
            if current:
                items.append(current)
                current = None
        elif line.startswith(("#", "|", ">")):
            if current:
                items.append(current)
                current = None
        elif current is not None:
            current += " " + line
    if current:
        items.append(current)

    cards: list[dict] = []
    for item in items:
        cleaned = clean(item)
        low = cleaned.lower()
        if low.startswith(("own test", "tested and rejected", "no external")):
            continue
        url = first_url(item)
        if not url and not re.search(r"\b(?:19|20)\d{2}\b", cleaned):
            continue
        role_match = re.search(r"Role:?\s*(.+?)(?:\s+Confidence:|\Z)", cleaned, re.I)
        role_text = clean(role_match.group(1)) if role_match else ""
        source = re.sub(r"<?https?://\S+>?", "", cleaned)
        source = re.sub(r"Role:.*$", "", source, flags=re.I)
        source = re.sub(r"Confidence:.*$", "", source, flags=re.I)
        source = source.split(" — ")[0].split(" – ")[0].strip(" .,;:")
        if len(source) < 8:
            continue
        idea = role_text
        if not idea:
            parts = re.split(r"\s+[—–]\s+", cleaned, maxsplit=1)
            idea = clean(parts[1]) if len(parts) > 1 else "Cited source for this strategy."
        role = "inspired" if "inspir" in role_text.lower() else "source"
        cards.append({
            "idea": idea[:500],
            "source": source[:300],
            "url": url,
            "source_type": "provenance list",
            "role": role,
            "role_detail": role_text[:500],
            "confidence": "",
            "evidence": "",
        })
    return cards


def parse_tables(markdown: str) -> list[dict]:
    """Parse provenance tables such as | Rule / claim | Source | Role | Evidence |."""
    cards: list[dict] = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        if not lines[i].strip().startswith("|"):
            i += 1
            continue
        block = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            block.append(lines[i].strip())
            i += 1
        if len(block) < 3:
            continue
        headers = [clean(c) for c in block[0].strip("|").split("|")]
        lower = [h.lower() for h in headers]
        if not any("source" in h for h in lower):
            continue
        if not any(any(k in h for k in ("rule", "claim", "item", "assumption")) for h in lower):
            continue

        def col(*keys: str) -> str | None:
            for h, l in zip(headers, lower):
                if any(k in l for k in keys):
                    return h
            return None

        source_col = col("source")
        idea_col = col("idea", "rule", "claim", "item", "assumption")
        role_col = col("role", "support")
        evidence_col = col("evidence", "notes", "detail")
        url_col = col("url", "link")
        conf_col = col("confidence")
        rows = []
        for line in block[2:]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) == len(headers):
                rows.append(dict(zip(headers, cells)))
        for row in rows:
            raw_source = row.get(source_col, "") if source_col else ""
            raw_evidence = row.get(evidence_col, "") if evidence_col else ""
            source = clean(raw_source)
            evidence = clean(raw_evidence)
            role_full = clean(row.get(role_col, "")) if role_col else ""
            explicit_url = first_url(row.get(url_col, "")) if url_col else None
            cards.append({
                "idea": clean(row.get(idea_col, "")) if idea_col else source,
                "source": source,
                "url": explicit_url or first_url(raw_source + " " + raw_evidence),
                "source_type": "provenance table",
                "role": short_role(role_full) if role_full else "source",
                "role_detail": role_full,
                "evidence": evidence,
                "confidence": clean(row.get(conf_col, "")) if conf_col else "",
            })
    return cards


def parse_rules(markdown: str) -> list[str]:
    """Top-level bullets of the rules section, each with its wrapped lines."""
    return [
        text for text in list_items(markdown, 50)
        if len(text) >= 12
        and not text.lower().startswith(("claim", "role", "confidence", "why not"))
    ][:12]


def parse_assessments() -> dict[str, dict[str, str]]:
    text = read(AUDIT)
    if not text:
        return {}
    section = text.split("## 2. Research validity")[1].split("### Cross-cutting")[0]
    out: dict[str, dict[str, str]] = {}
    for line in section.splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        m = re.search(r"`([^`]+)`", cells[1])
        if not m:
            continue
        out[m.group(1)] = {
            "verdict": cells[2].replace("*", "").strip(),
            "reason": "|".join(cells[3:]).strip(),
        }
    return out


def main() -> None:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    assessments = parse_assessments()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "code").mkdir(parents=True, exist_ok=True)
    total = 0
    missing = []

    for row in index["strategies"]:
        slug = row["slug"]
        base = REVISIT / slug

        report_path = first(base / "report.md")
        hyp_path = first(base / "HYPOTHESIS.md", base / "hypothesis.md")
        spec_path = first(base / "SPEC.md", base / "spec.md")
        prov_path = first(base / "PROVENANCE.md", base / "provenance.md")
        code_path = first(base / "strategy.py")

        for name, path in (("report", report_path), ("hypothesis", hyp_path),
                           ("spec", spec_path), ("provenance", prov_path),
                           ("code", code_path)):
            if path is None:
                missing.append(f"{slug}:{name}")

        report_md = read(report_path)
        hypothesis_md = read(hyp_path)
        spec_md = read(spec_path)
        provenance_md = read(prov_path)
        extracted = {"hypothesis": False, "spec": False, "provenance": False}

        if not hypothesis_md:
            hypothesis_md = extract_section(report_md, ("hypothesis", "idea"))
            extracted["hypothesis"] = bool(hypothesis_md)
        if not spec_md:
            spec_md = extract_section(report_md, ("spec", "rules", "signal", "universe",
                                                  "what the strategy does", "what it trades",
                                                  "what the strategy is", "mechanism",
                                                  "exact rules"))
            if not spec_md and slug in META:
                spec_md = extract_section(hypothesis_md, ("exact rules", "rules", "mechanism",
                                                           "exact primary rule", "primary rule"))
            extracted["spec"] = bool(spec_md)
        if not provenance_md:
            provenance_md = extract_section(
                report_md,
                ("provenance", "sources", "evidence", "papers", "literature",
                 "relationship", "differs", "existing work"),
            )
            if not provenance_md and slug in META:
                cagr = row.get("cagr")
                drawdown = row.get("dd")
                sharpe = row.get("sharpe")
                if all(isinstance(value, (int, float)) for value in (cagr, drawdown, sharpe)):
                    evidence = (
                        f"Full 2016-2026: {cagr:.1%} CAGR / {drawdown:.1%} max drawdown / "
                        f"{sharpe:.2f} Sharpe at 1 bp."
                    )
                else:
                    evidence = "Full 2016-2026 metrics are shown on this page."
                provenance_md = (
                    "## Own test\n\n"
                    "- **quant-trader research program** - Internal hypothesis tested on the "
                    "2016-2023 development window and a one-shot 2024-2026 holdout. "
                    + evidence
                )
            extracted["provenance"] = bool(provenance_md)

        cards, rejected = parse_bullets(provenance_md)
        seen = {(c["source"], c["idea"]) for c in cards}
        for card in parse_tables(provenance_md):
            key = (card["source"], card["idea"])
            if key not in seen:
                seen.add(key)
                cards.append(card)
        if not cards:
            for card in parse_citations(provenance_md):
                key = (card["source"], card["idea"])
                if key not in seen:
                    seen.add(key)
                    cards.append(card)
        for card in parent_cards(slug):
            key = (card["source"], card["idea"])
            if key in seen:
                continue
            if card.get("url") and any(c.get("url") == card["url"] for c in cards):
                continue
            seen.add(key)
            cards.append(card)
        cards = [sanitize_card(card) for card in cards]
        rejected = [sanitize_card(card) for card in rejected]

        papers = []
        paper_seen = set()
        for card in cards:
            if card.get("url") and card.get("source"):
                key = (card["source"], card["url"])
                if key not in paper_seen:
                    paper_seen.add(key)
                    papers.append({"label": card["source"], "url": card["url"]})

        rules = parse_rules(spec_md)
        if slug in META:
            decision = META[slug]["summary"]
        else:
            decision = (
                first_paragraph(extract_section(report_md, ("idea", "hypothesis")))
                or row.get("summary", "")
            )
        if looks_truncated(decision) or len(decision) < 60:
            decision = row.get("summary", "") or decision
        if (
            not decision.rstrip().endswith((".", "!", "?"))
            and len(row.get("summary", "")) > len(decision)
            and "stated bar" not in row.get("summary", "").lower()
        ):
            decision = row.get("summary", "")
        if "stated bar" in decision.lower():
            alt = " ".join(list_items(section_first(
                hypothesis_md, ("position rule", "exact rules", "rules")
            ), 3)) or first_prose(hypothesis_md)
            if alt:
                decision = alt
        assessment = (
            VERIFIED_OVERRIDES.get(slug)
            or ({"verdict": META[slug]["verdict"], "reason": META[slug]["reason"]}
                if slug in META else assessments.get(slug, {}))
        )

        code = read(code_path)
        code_public = f"/data/research/code/{slug}.py"
        (OUT / "code" / f"{slug}.py").write_text(code, encoding="utf-8")

        brief = build_brief(hypothesis_md, report_md, spec_md, provenance_md,
                            decision, papers, rules, cards,
                            row.get("tagline", ""), row.get("summary", ""))
        if slug in BRIEF_CAVEATS:
            brief["caveat"] = BRIEF_CAVEATS[slug]
        brief.update(BRIEF_OVERRIDES.get(slug, {}))
        rules = BRIEF_OVERRIDES.get(slug, {}).get("steps", rules)
        detail = {
            "slug": slug,
            "name": row["name"],
            "tagline": row.get("tagline", ""),
            "summary": row.get("summary", ""),
            "metrics": {
                "cagr": row.get("cagr"),
                "dd": row.get("dd"),
                "sharpe": row.get("sharpe"),
            },
            "status": LIBRARY_STATUS.get(slug, "verified-full"),
            "assessment": assessment,
            "screen": SCREEN.get(slug),
            "paths": {
                "report": rel(report_path),
                "hypothesis": rel(hyp_path),
                "spec": rel(spec_path),
                "provenance": rel(prov_path),
                "code": rel(code_path),
                "code_public": code_public,
            },
            "extracted": extracted,
            "decision": decision,
            "rules": rules,
            "papers": papers[:12],
            "brief": brief,
            "provenance_cards": cards,
            "rejected_sources": rejected,
            "report_md": report_md,
            "hypothesis_md": hypothesis_md,
            "spec_md": spec_md,
            "provenance_md": provenance_md,
            "code": code,
        }
        out_path = OUT / f"{slug}.json"
        text = json.dumps(detail, indent=1, ensure_ascii=False)
        out_path.write_text(text, encoding="utf-8")
        total += len(text.encode("utf-8"))

    print(f"wrote {len(index['strategies'])} detail files, {total/1024/1024:.2f} MB")
    if missing:
        print("missing standalone sections:", ", ".join(missing))


if __name__ == "__main__":
    main()
