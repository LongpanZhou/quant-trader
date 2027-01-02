import fs from "node:fs";
import path from "node:path";

const read = (...parts: string[]) => JSON.parse(fs.readFileSync(path.join(process.cwd(), "public", "data", ...parts), "utf8"));

type Curve = { id: string; values: (number | null)[]; default_values?: (number | null)[] };
type Card = { role?: string; source?: string; url?: string | null };

/** How many library pages link an outside source, and how many mark a part as the project's own test. */
export function provenanceCounts(): { linked: number; own: number } {
  const { strategies } = read("catalog", "strategies.json") as { strategies: { slug: string }[] };
  let linked = 0;
  let own = 0;
  for (const { slug } of strategies) {
    const cards = (read("research", `${slug}.json`) as { provenance_cards?: Card[] }).provenance_cards ?? [];
    if (cards.some((card) => card.url?.startsWith("http"))) linked += 1;
    if (cards.some((card) => card.role === "tested only" || /own test/i.test(`${card.role} ${card.source}`))) own += 1;
  }
  return { linked, own };
}

/** Returns of two strategies over the periods that show whether an old lead still holds. */
export function recentReturns(slugs: [string, string], from: string): { label: string; returns: [number, number] }[] {
  const { dates, series } = read("compare", "all-long.min.json") as { dates: string[]; series: Curve[] };
  const curves = slugs.map((slug) => {
    const curve = series.find((item) => item.id === slug);
    return curve?.default_values ?? curve?.values ?? [];
  });
  const end = dates.length - 1;
  const last = dates[end];
  const year = Number(last.slice(0, 4));
  /** Index of the last session on or before a date. */
  const at = (date: string) => dates.findLastIndex((item) => item <= date);
  const change = (start: number, stop: number) =>
    curves.map((curve) => (curve[stop] ?? NaN) / (curve[start] ?? NaN) - 1) as [number, number];
  const first = dates.findIndex((item) => item >= from);
  const years = (Date.parse(last) - Date.parse(dates[first])) / 86_400_000 / 365.25;
  return [
    { label: `a year since ${from.slice(0, 4)}`, returns: change(first, end).map((x) => (1 + x) ** (1 / years) - 1) as [number, number] },
    { label: `in ${year - 1}`, returns: change(at(`${year - 2}-12-31`), at(`${year - 1}-12-31`)) },
    { label: `in ${year} to ${last}`, returns: change(at(`${year - 1}-12-31`), end) },
    { label: "over the last 12 months", returns: change(at(`${year - 1}${last.slice(4)}`), end) },
  ];
}
