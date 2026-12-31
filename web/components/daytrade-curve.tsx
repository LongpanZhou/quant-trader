"use client";

import { useMemo } from "react";
import type { SeriesPoint } from "@/lib/types";
import { EquityChart } from "./equity-chart";

/** The shared equity chart, fed from the day-trade arrays (growth of 1, starting at the first open). */
export function DaytradeCurve({
  dates,
  equity,
  qqq,
  holdoutStart,
}: {
  dates: string[];
  equity: number[];
  qqq: number[];
  holdoutStart?: string;
}) {
  const series = useMemo<SeriesPoint[]>(() => {
    let peak = 1;
    let qqqPeak = 1;
    return dates.map((date, i) => {
      peak = Math.max(peak, equity[i]);
      qqqPeak = Math.max(qqqPeak, qqq[i]);
      return {
        date,
        strategy: equity[i] * 100,
        qqq: qqq[i] * 100,
        drawdown: equity[i] / peak - 1,
        qqqDrawdown: qqq[i] / qqqPeak - 1,
      };
    });
  }, [dates, equity, qqq]);
  const marker = useMemo(
    () => (holdoutStart ? { date: holdoutStart, label: "Holdout starts" } : undefined),
    [holdoutStart],
  );
  return (
    <EquityChart
      series={series}
      start={dates[0]}
      end={dates[dates.length - 1]}
      benchmark="QQQ"
      accent="#9ae6a5"
      marker={marker}
    />
  );
}
