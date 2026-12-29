"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DayIndex } from "@/lib/daytrade";
import { formatSeriesDate, num } from "@/lib/format";
import { ChartTooltip } from "./chart-tooltip";
import { Section } from "./daytrade-ui";
import { LegendDot } from "./ui";

const ACCENT = "#9ae6a5";
const BENCH = "#93c5fd";
const OTHER = "#52525b";

/**
 * All strategies against QQQ. One strategy is highlighted and the rest stay grey, so the
 * chart still reads with ten or more lines and does not depend on telling hues apart.
 */
export function DaytradeGrowth({
  index,
}: {
  index: Pick<DayIndex, "headline_cost_bps" | "main_period" | "dev" | "holdout" | "full" | "spark_dates" | "spark_qqq"> & {
    strategies: { slug: string; name: string; spark: number[] }[];
  };
}) {
  const { strategies } = index;
  const [picked, setPicked] = useState(strategies[0]?.slug ?? "");
  const pickedName = strategies.find((s) => s.slug === picked)?.name ?? "";
  const start = index[index.main_period][0];

  const data = useMemo(() => {
    const rows = index.spark_dates.map((date, i) => ({
      date,
      qqq: index.spark_qqq[i] * 100,
      ...Object.fromEntries(strategies.map((s) => [s.slug, s.spark[i] * 100])),
    }));
    // The samples start a few sessions in; every curve starts at 100 on the first open.
    if (rows.length && rows[0].date > start) {
      rows.unshift({ date: start, qqq: 100, ...Object.fromEntries(strategies.map((s) => [s.slug, 100])) });
    }
    return rows;
  }, [index, strategies, start]);

  const ticks = useMemo(() => {
    const seen = new Set<string>();
    return data.map((row) => row.date).filter((date) => !seen.has(date.slice(0, 4)) && seen.add(date.slice(0, 4)));
  }, [data]);
  // Round steps ($0, $100, $200 ...) so the $100 starting line falls on a tick.
  const yTicks = useMemo(() => {
    const max = Math.max(...data.flatMap((row) => Object.values(row).filter((v): v is number => typeof v === "number")));
    const step = [20, 50, 100, 200, 500, 1000, 2000].find((size) => max / size <= 6) ?? max / 5;
    return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step);
  }, [data]);
  const holdout = index.main_period === "full" ? data.find((row) => row.date >= index.holdout[0])?.date : undefined;

  return (
    <Section
      eyebrow="Growth"
      title={`$100 in each strategy and in QQQ, at ${index.headline_cost_bps} bp per side`}
      note="Pick one strategy to highlight. QQQ is held around the clock; the strategies hold nothing overnight, so they miss the overnight gains as well as the overnight risk."
      right={
        <label className="text-[11px] text-zinc-500">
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
      }
    >
      <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1">
        <LegendDot color={ACCENT} label={`${pickedName} (solid)`} />
        <LegendDot color={BENCH} label="QQQ (dashed)" />
        {strategies.length > 1 ? <LegendDot color={OTHER} label="Other strategies (thin)" /> : null}
      </div>
      <div
        className="h-[340px] w-full min-w-0"
        role="img"
        aria-label={`Growth of $100: ${pickedName} ends at $${num(data[data.length - 1]?.[picked as "qqq"] ?? 0)}, QQQ at $${num(
          data[data.length - 1]?.qqq ?? 0,
        )}.`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 8, bottom: 4, left: -12 }}>
            <CartesianGrid stroke="#22262c" strokeDasharray="4 6" vertical={false} />
            <XAxis
              dataKey="date"
              ticks={ticks}
              tickFormatter={(value: string) => value.slice(0, 4)}
              tick={{ fill: "#8b929c", fontSize: 11 }}
              axisLine={{ stroke: "#2a3037" }}
              tickLine={false}
            />
            <YAxis
              domain={[0, yTicks[yTicks.length - 1]]}
              ticks={yTicks}
              tick={{ fill: "#8b929c", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(value: number) => `$${Math.round(value)}`}
              width={60}
            />
            <Tooltip
              content={
                <ChartTooltip labelFormatter={formatSeriesDate} valueFormatter={(value) => `$${value.toFixed(1)}`} />
              }
            />
            <ReferenceLine y={100} stroke="#3a4048" />
            {holdout ? (
              <ReferenceLine
                x={holdout}
                stroke="#a1a1aa"
                strokeDasharray="3 3"
                label={{ value: "Holdout", position: "insideTopLeft", fill: "#d4d4d8", fontSize: 11 }}
              />
            ) : null}
            {strategies
              .filter((s) => s.slug !== picked)
              .map((s) => (
                <Line
                  key={s.slug}
                  dataKey={s.slug}
                  type="linear"
                  stroke={OTHER}
                  strokeWidth={1.2}
                  dot={false}
                  activeDot={false}
                  tooltipType="none"
                  isAnimationActive={false}
                />
              ))}
            <Line
              dataKey="qqq"
              name="QQQ"
              type="linear"
              stroke={BENCH}
              strokeWidth={1.8}
              strokeDasharray="6 4"
              dot={false}
              isAnimationActive={false}
            />
            <Line
              key={`picked-${picked}`}
              dataKey={picked}
              name={pickedName}
              type="linear"
              stroke={ACCENT}
              strokeWidth={2.2}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Section>
  );
}
