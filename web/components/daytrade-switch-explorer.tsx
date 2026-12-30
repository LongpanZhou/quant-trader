"use client";

import { useMemo, useState } from "react";
import { rangeStart, SWITCH_RANGES, type SwitchCurve, type SwitchRangeId } from "@/lib/daytrade";
import { num, pct } from "@/lib/format";
import { longDate } from "@/lib/manifest";
import type { SeriesPoint } from "@/lib/types";
import { DataTable, RowHead, Section, signTone, Td, Th } from "./daytrade-ui";
import { DrawdownChart } from "./drawdown-chart";
import { EquityChart } from "./equity-chart";
import { MonthlyHeatmap } from "./monthly-heatmap";

const NOTES: Record<SwitchRangeId, string> = {
  All: "From 2017, after a year of warm-up. About as long as the main strategies' charts.",
  "5Y": "The last five years.",
  "3Y": "The last three years.",
  "1Y": "The last year. Too short to judge a strategy.",
  "3M": "The last three months. Useful for seeing what the rule is doing, not for judging it.",
  New: "Sessions after the research ended. The rules never saw them, so this is the fairest test.",
};

export function RangeButtons({
  value,
  onChange,
  hasNew,
}: {
  value: SwitchRangeId;
  onChange: (range: SwitchRangeId) => void;
  hasNew: boolean;
}) {
  return (
    <div role="group" aria-label="Date range" className="flex rounded-lg border border-white/10 bg-black/20 p-0.5">
      {SWITCH_RANGES.filter((id) => id !== "New" || hasNew).map((id) => (
        <button
          key={id}
          type="button"
          aria-pressed={value === id}
          onClick={() => onChange(id)}
          className={`rounded-md px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] transition ${
            value === id ? "bg-white/10 text-zinc-100" : "text-zinc-400 hover:text-zinc-200"
          }`}
        >
          {id}
        </button>
      ))}
    </div>
  );
}

function measure(values: number[]) {
  const daily = values.slice(1).map((v, i) => v / values[i] - 1);
  const mean = daily.reduce((a, b) => a + b, 0) / daily.length;
  const sd = Math.sqrt(daily.reduce((a, b) => a + (b - mean) ** 2, 0) / daily.length);
  let peak = values[0];
  let worst = 0;
  for (const v of values) {
    peak = Math.max(peak, v);
    worst = Math.min(worst, v / peak - 1);
  }
  const total = values[values.length - 1] / values[0] - 1;
  return {
    total,
    // A yearly rate or a Sharpe ratio from less than a year of days would mislead.
    cagr: daily.length >= 250 ? (1 + total) ** (252 / daily.length) - 1 : null,
    sharpe: daily.length >= 250 && sd > 0 ? (mean / sd) * Math.sqrt(252) : null,
    worst,
  };
}

/** Growth, drawdown and monthly returns of one strategy over a chosen range. */
export function DaytradeSwitchExplorer({ curve, researchEnd }: { curve: SwitchCurve; researchEnd: string }) {
  const [range, setRange] = useState<SwitchRangeId>("All");
  const hasNew = curve.dates[curve.dates.length - 1] > researchEnd;

  const { series, stats } = useMemo(() => {
    const from = rangeStart(curve.dates, range, researchEnd);
    const own = from < 0 ? [1, ...curve.equity] : curve.equity.slice(from);
    const qqq = from < 0 ? [1, ...curve.qqq] : curve.qqq.slice(from);
    const dates = from < 0 ? ["2016-12-30", ...curve.dates] : curve.dates.slice(from);
    let peak = own[0];
    let qqqPeak = qqq[0];
    const points: SeriesPoint[] = dates.map((date, i) => {
      peak = Math.max(peak, own[i]);
      qqqPeak = Math.max(qqqPeak, qqq[i]);
      return {
        date,
        strategy: (own[i] / own[0]) * 100,
        qqq: (qqq[i] / qqq[0]) * 100,
        drawdown: own[i] / peak - 1,
        qqqDrawdown: qqq[i] / qqqPeak - 1,
      };
    });
    return { series: points, stats: [measure(own), measure(qqq)] };
  }, [curve, range, researchEnd]);

  const marker = useMemo(() => {
    const first = series[0].date;
    if (first < "2024-01-02") return { date: "2024-01-02", label: "Final test starts" };
    return first < researchEnd && hasNew ? { date: curve.dates.find((d) => d > researchEnd)!, label: "New data starts" } : undefined;
  }, [series, researchEnd, hasNew, curve.dates]);

  return (
    <Section
      eyebrow="Growth"
      title="Growth of $100 against QQQ"
      note={`${NOTES[range]} Account of $100,000, all modelled costs, no taxes or dividends.`}
      right={<RangeButtons value={range} onChange={setRange} hasNew={hasNew} />}
    >
      <p className="mb-2 text-[12px] text-zinc-400">
        {longDate(series[0].date)} to {longDate(series[series.length - 1].date)}
      </p>
      <DataTable label="Results in the chosen range" minWidth="min-w-0">
        <thead>
          <tr>
            <Th left> </Th>
            <Th>Total</Th>
            <Th>CAGR</Th>
            <Th>Sharpe</Th>
            <Th>Max DD</Th>
          </tr>
        </thead>
        <tbody>
          {["Strategy", "QQQ"].map((label, i) => (
            <tr key={label} className="border-t border-white/[0.06]">
              <RowHead>{label}</RowHead>
              <Td className={signTone(stats[i].total)}>{pct(stats[i].total)}</Td>
              <Td>{stats[i].cagr == null ? "—" : pct(stats[i].cagr)}</Td>
              <Td>{stats[i].sharpe == null ? "—" : num(stats[i].sharpe, 2)}</Td>
              <Td>{pct(stats[i].worst)}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
      <div className="mt-6">
        <EquityChart
          key={range}
          series={series}
          start={series[0].date}
          end={series[series.length - 1].date}
          benchmark="QQQ"
          accent="#9ae6a5"
          marker={marker}
        />
      </div>
      <div className="mt-8">
        <DrawdownChart series={series} strategyMax={stats[0].worst} qqqMax={stats[1].worst} benchmark="QQQ" />
      </div>
      {series.length > 250 ? (
        <div className="mt-8">
          <MonthlyHeatmap series={range === "All" ? series.slice(1) : series} />
        </div>
      ) : null}
    </Section>
  );
}
