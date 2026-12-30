"use client";

import { memo, useMemo, useState } from "react";
import {
  Area,
  Brush,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SeriesPoint } from "@/lib/types";
import { downsample, formatSeriesDate, xTickLabel, xTicks } from "@/lib/format";
import { ChartTooltip } from "./chart-tooltip";
import { LegendDot } from "./ui";

// Memoized: the lab pages re-render on every keystroke and slider tick.
export const EquityChart = memo(function EquityChart({
  series,
  start,
  end,
  benchmark,
  accent,
  timeframe = "1d",
  marker,
}: {
  series: SeriesPoint[];
  start: string;
  end: string;
  benchmark: string;
  accent: string;
  timeframe?: string;
  /** A labelled vertical line at the first point on or after `date`. */
  marker?: { date: string; label: string };
}) {
  const [scale, setScale] = useState<"linear" | "log">("log");
  const sampled = useMemo(() => downsample(series, 1500), [series]);
  // A log axis cannot draw $0 (a strategy that lost everything): leave those points out.
  const data = useMemo(
    () =>
      scale === "log"
        ? sampled.map((point) => ({
            ...point,
            strategy: (point.strategy > 0 ? point.strategy : null) as number,
            qqq: point.qqq != null && point.qqq > 0 ? point.qqq : null,
          }))
        : sampled,
    [sampled, scale],
  );
  const ticks = useMemo(() => xTicks(data, timeframe, 12), [data, timeframe]);
  const [minValue, maxValue] = useMemo(() => {
    const values = sampled
      .flatMap((point) => [point.strategy, point.qqq ?? null])
      .filter((value): value is number => value != null && value > 0);
    return values.length ? [Math.min(...values), Math.max(...values)] : [100, 100];
  }, [sampled]);
  const yTicks = useMemo(() => {
    if (scale !== "log") return undefined;
    // 1-2-5 steps across the whole range: long runs (from 1999) span $1 to $100,000+.
    const candidates: number[] = [];
    for (let exp = -4; exp <= 9; exp += 1) {
      for (const m of [1, 2, 5]) candidates.push(m * 10 ** exp);
    }
    const filtered = candidates.filter((value) => value >= minValue * 0.85 && value <= maxValue * 1.15);
    if (filtered.length < 3 && maxValue > minValue) {
      // A short range spans less than a doubling: even steps instead.
      const size = [0.5, 1, 2, 5, 10, 20, 50].find((s) => (maxValue - minValue) / s <= 6) ?? 100;
      const first = Math.ceil(minValue / size);
      return Array.from({ length: Math.floor(maxValue / size) - first + 1 }, (_, i) => (first + i) * size);
    }
    if (filtered.length <= 7) return filtered;
    const step = Math.ceil(filtered.length / 7);
    return filtered.filter((_, index) => index % step === 0);
  }, [scale, minValue, maxValue]);

  const markerDate = marker && data.find((point) => point.date >= marker.date)?.date;

  const tickFormatter = (value: string) => xTickLabel(value, timeframe, data);

  return (
    <div className="min-w-0">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="eyebrow">Equity curve</div>
          <div className="mt-1 flex items-baseline gap-2">
            <h3 className="text-lg font-semibold text-zinc-100">Growth of $100</h3>
            <span className="text-[11px] text-zinc-500">after costs</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <LegendDot color={accent} label="Strategy" />
            <LegendDot color="#71717a" label={benchmark} />
          </div>
          <div className="flex rounded-lg border border-white/10 bg-black/20 p-0.5">
            {(["linear", "log"] as const).map((option) => (
              <button
                key={option}
                onClick={() => setScale(option)}
                className={`rounded-md px-2.5 py-1 text-[10px] uppercase tracking-[0.14em] transition ${
                  scale === option
                    ? "bg-white/10 text-zinc-100"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                {option}
              </button>
            ))}
          </div>
        </div>
      </div>
      <div className="h-[360px] w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 4, left: -12 }}>
            <defs>
              <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={accent} stopOpacity={0.22} />
                <stop offset="100%" stopColor={accent} stopOpacity={0.01} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#22262c" strokeDasharray="4 6" vertical={false} />
            <XAxis
              dataKey="date"
              ticks={ticks}
              interval="preserveStart"
              tickFormatter={tickFormatter}
              tick={{ fill: "#6f7680", fontSize: 10 }}
              axisLine={{ stroke: "#2a3037" }}
              tickLine={false}
            />
            <YAxis
              scale={scale}
              domain={["auto", "auto"]}
              ticks={yTicks}
              tick={{ fill: "#6f7680", fontSize: 10 }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(value: number) => (value >= 1 ? `${Math.round(value * 10) / 10}` : `${Number(value.toPrecision(1))}`)}
              width={56}
            />
            <Tooltip
              content={
                <ChartTooltip
                  labelFormatter={(value) => formatSeriesDate(value)}
                  valueFormatter={(value) => `$${value.toFixed(1)}`}
                />
              }
            />
            <ReferenceLine y={100} stroke="#2a3037" strokeDasharray="4 4" />
            {marker && markerDate ? (
              <ReferenceLine
                x={markerDate}
                stroke="#a1a1aa"
                strokeDasharray="3 3"
                label={{ value: marker.label, position: "insideTopRight", fill: "#d4d4d8", fontSize: 11 }}
              />
            ) : null}
            <Area
              type="linear"
              dataKey="strategy"
              name="Strategy"
              stroke={accent}
              strokeWidth={2}
              fill="url(#equityFill)"
              dot={false}
              isAnimationActive={false}
              activeDot={{ r: 3, fill: accent, stroke: "#08090b", strokeWidth: 2 }}
            />
            <Line
              type="linear"
              dataKey="qqq"
              name={benchmark}
              stroke="#71717a"
              strokeWidth={1.4}
              dot={false}
              connectNulls
              isAnimationActive={false}
              activeDot={{ r: 2.5, fill: "#a1a1aa", stroke: "#08090b", strokeWidth: 2 }}
            />
            <Brush
              dataKey="date"
              height={26}
              stroke="#3f3f46"
              fill="#0b0d10"
              travellerWidth={8}
              tickFormatter={(value: string) => value.slice(0, 4)}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 flex items-center justify-between text-[10px] text-zinc-600">
        <span>{timeframe === "1d" ? start : formatSeriesDate(start)}</span>
        <span>{timeframe === "1d" ? end : formatSeriesDate(end)}</span>
      </div>
    </div>
  );
});



