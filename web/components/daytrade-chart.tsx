import type { SwitchIndex } from "@/lib/daytrade";
import { dayArchived } from "@/lib/daytrade-screen";
import { AllStrategiesChart, type CompareCopy, type ComparePayload } from "./all-strategies-chart";

const COLORS = ["#6ee7b7", "#93c5fd", "#fbbf24", "#c4b5fd", "#f87171", "#fb923c", "#22d3ee", "#f472b6", "#a3e635", "#fda4af"];
const BEATS = "beats QQQ in both periods";
const MISSES = "not in both periods";
/** The close before the first tested session, when every curve is worth $100. */
const BASE = "2016-12-30";

/** The comparison chart of the long-term page, on the day-trading systems. */
export function DaytradeChart({ index }: { index: SwitchIndex }) {
  const { rows } = index;
  const { dates, qqq } = rows[0].curve;
  const end = dates[dates.length - 1];
  const hundred = (values: number[]) => [100, ...values.map((value) => Math.round(value * 1e4) / 100)];
  const empty = { cagr: 0, dd: 0, sharpe: 0 }; // the chart works these out for the chosen range
  const payload: ComparePayload = {
    generated: index.asOf,
    start: BASE,
    end,
    window: "",
    dates: [BASE, ...dates],
    series: [
      ...rows.map((row, i) => ({ id: row.slug, name: row.name, color: COLORS[i % COLORS.length], values: hundred(row.curve.equity) })),
      { id: "qqq", name: "QQQ buy & hold", color: "#a1a1aa", values: hundred(qqq) },
    ],
    metrics: [
      ...rows.map((row) => ({
        id: row.slug,
        name: row.name,
        ...empty,
        benchmark: false,
        archived: dayArchived(row.slug),
        family: row.beats ? BEATS : MISSES,
      })),
      { id: "qqq", name: "QQQ buy & hold", ...empty, benchmark: true },
    ],
  };
  const copy: CompareCopy = {
    kind: "Day-trading systems",
    pages: "/daytrade/switch",
    title: "Growth of $100  -  normalized  -  realistic costs",
    costs: "after costs",
    mapNote: "Up and to the left is better.",
    tableNote: `$${index.account.toLocaleString("en-US")} account, after spread, slippage, fees and late orders. Dividends and taxes are left out.`,
    group: "Result",
    allGroups: "All results",
    frame: { dd: 0.45, cagr: 0.4 },
  };
  return <AllStrategiesChart payload={payload} copy={copy} />;
}
