"use client";

import { useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { rangeStart, type SwitchRangeId } from "@/lib/daytrade";
import { formatSeriesDate, num } from "@/lib/format";
import { ChartTooltip } from "./chart-tooltip";
import { RangeButtons } from "./daytrade-switch-explorer";
import { Section } from "./daytrade-ui";
import { LegendDot } from "./ui";

const ACCENT = "#9ae6a5";
const BENCH = "#93c5fd";
const OTHER = "#52525b";

/** Every session switch against QQQ: one is highlighted, the rest stay grey so the lines can be told apart. */
export function DaytradeSwitchGrowth({
  dates,
  qqq,
  strategies,
  researchEnd,
}: {
  dates: string[];
  qqq: number[];
  strategies: { slug: string; name: string; equity: number[] }[];
  researchEnd: string;
}) {
  const [picked, setPicked] = useState(strategies[0].slug);
  const [range, setRange] = useState<SwitchRangeId>("All");
  const pickedName = strategies.find((s) => s.slug === picked)?.name ?? "";

  const data = useMemo(() => {
    const from = Math.max(rangeStart(dates, range, researchEnd), 0);
    const scale = (values: number[], i: number) => (values[i] / (range === "All" ? 1 : values[from])) * 100;
    // Long ranges use one close a week throughout: the page holds daily closes only for the last year.
    const week = (date: string) => Math.floor((Date.parse(date) / 86_400_000 + 3) / 7);
    const daily = range === "1Y" || range === "3M" || range === "New";
    return dates.flatMap((date, i) =>
      i < from || (!daily && i > from && i < dates.length - 1 && week(date) === week(dates[i + 1]))
        ? []
        : [{ date, qqq: scale(qqq, i), ...Object.fromEntries(strategies.map((s) => [s.slug, scale(s.equity, i)])) }],
    );
  }, [dates, qqq, strategies, range, researchEnd]);

  const last = data[data.length - 1] as unknown as Record<string, number>;

  const ticks = useMemo(() => {
    // One label a year on long ranges, one a month on short ones.
    const width = range === "All" || range === "5Y" || range === "3Y" ? 4 : 7;
    const seen = new Set([data[0].date.slice(0, width)]);
    return data.map((row) => row.date).filter((date) => !seen.has(date.slice(0, width)) && seen.add(date.slice(0, width)));
  }, [data, range]);
  const tickLabel = (date: string) =>
    range === "All" || range === "5Y" || range === "3Y"
      ? date.slice(0, 4)
      : new Date(`${date}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" });
  const finalTest = data[0].date < "2024-01-02" ? data.find((row) => row.date >= "2024-01-02")?.date : undefined;

  return (
    <Section
      eyebrow="Growth"
      title="$100 in each strategy and in QQQ"
      note="Pick one strategy to highlight. $100,000 account, all modelled costs. The scale is logarithmic, so equal steps are equal percentages."
      right={
        <div className="flex flex-wrap items-center gap-3">
          <RangeButtons value={range} onChange={setRange} hasNew={dates[dates.length - 1] > researchEnd} />
          <label className="text-[11px] text-zinc-400">
            Highlight
            <select
              value={picked}
              onChange={(event) => setPicked(event.target.value)}
              className="ml-2 max-w-[220px] rounded-lg border border-white/10 bg-[#0b0d10] px-3 py-2 text-[12px] text-zinc-200 outline-none transition focus:border-emerald-300/40"
            >
              {strategies.map((s) => (
                <option key={s.slug} value={s.slug}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        </div>
      }
    >
      <div className="mb-3 flex flex-wrap gap-4 text-[11px] text-zinc-400">
        <LegendDot color={ACCENT} label={pickedName} />
        <LegendDot color={BENCH} label="QQQ (dashed)" />
        <LegendDot color={OTHER} label="Other strategies" />
      </div>
      <div
        className="h-[340px] w-full min-w-0"
        role="img"
        aria-label={`Growth of $100: ${pickedName} ends at $${num(last[picked])}, QQQ at $${num(last.qqq)}.`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 16, right: 12, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="rgba(255,255,255,.05)" vertical={false} />
            <XAxis dataKey="date" ticks={ticks} tickFormatter={tickLabel} tick={{ fill: "#71717a", fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis
              scale="log"
              domain={["auto", "auto"]}
              tickFormatter={(v: number) => `$${num(v)}`}
              tick={{ fill: "#71717a", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              width={62}
            />
            <Tooltip
              content={<ChartTooltip labelFormatter={(value: string) => formatSeriesDate(value)} valueFormatter={(value: number) => `$${num(value, 1)}`} />}
            />
            {finalTest ? (
              <ReferenceLine
                x={finalTest}
                stroke="rgba(255,255,255,.35)"
                strokeDasharray="3 3"
                label={{ value: "Final test starts", position: "insideTopLeft", fill: "#a1a1aa", fontSize: 10 }}
              />
            ) : null}
            {strategies
              .filter((s) => s.slug !== picked)
              .map((s) => (
                <Line key={s.slug} dataKey={s.slug} name={s.name} stroke={OTHER} strokeWidth={1} dot={false} isAnimationActive={false} tooltipType="none" />
              ))}
            <Line dataKey="qqq" name="QQQ" stroke={BENCH} strokeWidth={1.75} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
            <Line dataKey={picked} name={pickedName} stroke={ACCENT} strokeWidth={2.25} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Section>
  );
}
