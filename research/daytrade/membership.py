"""Point-in-time Nasdaq-100 membership, from Wikipedia's dated change log.

    python research/daytrade/membership.py          # refetch and rewrite ndx_members.csv

Starts from the current constituent list and walks the change table backwards.
Each row of ndx_members.csv is one membership spell: symbol, first day in the
index, last day in the index (inclusive; empty = still a member). A change dated D
takes effect before the open on D. Symbols are the tickers used by the price
source (SOURCE_ALIAS maps renamed companies to their current ticker).
"""
from __future__ import annotations

import csv
import re
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "ndx_members.csv"
FIRST = date(2016, 1, 4)
WIKI = "https://en.wikipedia.org/w/index.php?title={}&action=raw"

# Same company, later ticker. Without this a rename looks like a missing stock.
SOURCE_ALIAS = {"FB": "META", "PCLN": "BKNG", "CTRP": "TCOM", "SYMC": "GEN", "NLOK": "GEN",
                "QRTEA": "QVCGA", "QVCA": "QVCGA", "FI": "FISV"}


def fetch(title: str) -> str:
    req = urllib.request.Request(WIKI.format(title), headers={"User-Agent": "Mozilla/5.0"})
    text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    text = re.sub(r"<ref[^>]*/>", "", text)
    return re.sub(r"<ref.*?</ref>", "", text, flags=re.S)


def table(text: str, table_id: str) -> list[list[str]]:
    body = text[text.index(f'id="{table_id}"'):]
    body = body[: body.index("\n|}")]
    rows = []
    for block in re.split(r"\n\|-[^\n]*", body)[1:]:
        cells: list[str] = []
        for line in block.strip().split("\n"):
            if line.startswith("|"):
                cells += [c.strip() for c in line[1:].split("||")]
        if cells:
            rows.append(cells)
    return rows


def ticker(cell: str) -> str:
    m = re.search(r"\|([A-Z.]+)\}\}", cell) or re.search(r"([A-Z][A-Z.]*)", cell)
    t = m.group(1) if m else ""
    return SOURCE_ALIAS.get(t, t)


def build() -> tuple[list[tuple[str, str, str]], list[str]]:
    current = {ticker(r[0]) for r in table(fetch("List_of_NASDAQ-100_companies"), "constituents")}
    current.discard("")
    changes = []
    for r in table(fetch("Historical_components_of_the_Nasdaq-100"), "changes"):
        day = datetime.strptime(r[0], "%B %d, %Y").date()
        if day > FIRST:
            changes.append((day, ticker(r[1]) if r[1] else "", ticker(r[3]) if len(r) > 3 and r[3] else ""))
    notes = [f"{len(current)} current members, {len(changes)} dated changes"]
    end_of: dict[str, str] = {s: "" for s in current}
    spells = []
    by_day: dict[date, list] = {}
    for c in changes:
        by_day.setdefault(c[0], []).append(c)
    for day in sorted(by_day, reverse=True):
        for _, added, _r in by_day[day]:
            if not added:
                continue
            if added not in end_of:
                notes.append(f"{day}: {added} added but not a member afterwards")
                continue
            spells.append((added, str(day), end_of.pop(added)))
        for _, _a, removed in by_day[day]:
            if not removed:
                continue
            if removed in end_of:
                notes.append(f"{day}: {removed} removed but still a member afterwards")
                continue
            end_of[removed] = str(day - timedelta(days=1))
    spells += [(s, str(FIRST), e) for s, e in end_of.items()]
    return sorted(spells), notes


def load() -> list[tuple[str, str, str]]:
    with OUT.open(encoding="utf-8") as f:
        return [(r["symbol"], r["first"], r["last"]) for r in csv.DictReader(f)]


if __name__ == "__main__":
    spells, notes = build()
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "first", "last"])
        w.writerows(spells)
    print("\n".join(notes))
    for y in range(2016, 2027):
        d = f"{y}-07-05"
        print(y, sum(1 for s, a, b in spells if a <= d and (not b or b >= d)), end="  ")
    print("\nsymbols", len({s for s, *_ in spells}))
