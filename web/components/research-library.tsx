"use client";

import { withBase } from "@/lib/base-path";

import { useEffect, useMemo, useState } from "react";
import { pct } from "@/lib/format";
import { versioned } from "@/lib/manifest";
import { useManifest } from "./manifest-provider";

type Strategy = {
  slug: string;
  name: string;
  tagline: string;
  summary: string;
  cagr: number;
  dd: number;
  sharpe: number;
  /** Failed the screening (research/strategies/SCREEN.json); its page stays. */
  archived?: boolean;
};

const GROUPS = ["Under observation", "Archived"] as const;

type LibraryPayload = { generated: string; window: string; strategies: Strategy[] };

type Curve = { id: string; values: (number | null)[]; default_values?: (number | null)[] };

type CompareMetric = {
  id: string;
  cagr: number;
  dd: number;
  sharpe: number;
  ruin?: { date: string; last_positive: string } | null;
};

type ComparePayload = {
  start: string;
  end: string;
  dates: string[];
  series: Curve[];
  metrics?: CompareMetric[];
};

export function ResearchLibrary() {
  const [data, setData] = useState<LibraryPayload | null>(null);
  const [compare, setCompare] = useState<ComparePayload | null>(null);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [group, setGroup] = useState<(typeof GROUPS)[number]>("Under observation");
  const manifest = useManifest();
  const defaultStart = manifest.defaultStart;

  useEffect(() => {
    Promise.all([
      fetch(versioned("/data/research/rebuild.json", manifest)).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<LibraryPayload>;
      }),
      fetch(versioned("/data/compare/all-long.min.json", manifest)).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<ComparePayload>;
      }),
    ])
      .then(([library, curves]) => {
        setData(library);
        setCompare(curves);
        setStart(
          curves.start < defaultStart && curves.end >= defaultStart
            ? defaultStart
            : curves.start,
        );
        setEnd(curves.end);
      })
      .catch((reason) => setError(String(reason)));
  }, [manifest, defaultStart]);

  const range = useMemo(() => {
    if (!compare) return null;
    const lo = start || compare.start;
    const hi = end || compare.end;
    const indices = compare.dates
      .map((date, index) => ({ date, index }))
      .filter((item) => item.date >= lo && item.date <= hi)
      .map((item) => item.index);
    if (indices.length < 2) return null;
    const days = (Date.parse(compare.dates[indices[indices.length - 1]]) - Date.parse(compare.dates[indices[0]])) / 86_400_000;
    return { lo, hi, indices, years: days / 365.25 };
  }, [compare, start, end]);

  const strategies = useMemo(() => {
    if (!data) return [];
    if (!compare || !range) return data.strategies;
    const curves = new Map(compare.series.map((curve) => [curve.id, curve]));
    const metrics = new Map((compare.metrics ?? []).map((metric) => [metric.id, metric]));
    return data.strategies.map((strategy) => {
      const curve = curves.get(strategy.slug);
      if (!curve) return strategy;
      // Same rules as the compare page (all-strategies-chart.tsx): the published
      // curve (default_values) from the default start on, and a strategy wiped out
      // inside the range shows its full-period -100% result.
      const metric = metrics.get(strategy.slug);
      if (metric?.ruin && range.lo <= metric.ruin.date) {
        return { ...strategy, cagr: metric.cagr, dd: metric.dd, sharpe: metric.sharpe };
      }
      const source = range.lo >= defaultStart && curve.default_values ? curve.default_values : curve.values;
      const picked = range.indices.filter((index) => (source[index] ?? 0) > 0);
      const values = picked.map((index) => source[index] as number);
      if (values.length < 2) return strategy;
      // Measured over the curve's own span inside the range (it may start later).
      const years =
        (Date.parse(compare.dates[picked[picked.length - 1]]) - Date.parse(compare.dates[picked[0]])) /
        86_400_000 /
        365.25;
      const first = values[0];
      const last = values[values.length - 1];
      const rets = values.slice(1).map((value, index) => value / values[index] - 1);
      const mean = rets.reduce((sum, value) => sum + value, 0) / rets.length;
      const sd = Math.sqrt(rets.reduce((sum, value) => sum + (value - mean) ** 2, 0) / rets.length);
      let peak = -Infinity;
      let dd = 0;
      for (const value of values) {
        peak = Math.max(peak, value);
        dd = Math.min(dd, value / peak - 1);
      }
      return {
        ...strategy,
        cagr: years > 0 ? (last / first) ** (1 / years) - 1 : 0,
        dd: Math.abs(dd),
        sharpe: sd > 0 ? (mean / sd) * Math.sqrt(252) : 0,
      };
    });
  }, [data, compare, range, defaultStart]);

  if (error) {
    return <div className="panel p-6 text-[12px] text-rose-200">Could not load systems: {error}</div>;
  }

  if (!data || !compare) {
    return <div className="panel h-[320px] animate-pulse bg-white/[0.02]" />;
  }

  const lo = range?.lo ?? compare.start;
  const hi = range?.hi ?? compare.end;
  const shown = strategies.filter((strategy) => Boolean(strategy.archived) === (group === "Archived"));
  const archivedCount = strategies.filter((strategy) => strategy.archived).length;

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {GROUPS.map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={group === option}
            onClick={() => setGroup(option)}
            className={`rounded-full border px-3 py-1.5 text-[11px] transition ${
              group === option
                ? "border-emerald-300/30 bg-emerald-300/[0.08] text-emerald-100"
                : "border-white/10 text-zinc-400 hover:border-white/20 hover:text-zinc-100"
            }`}
          >
            {option}
        </button>
        ))}
      </div>
      <p className="mb-5 max-w-2xl text-[12px] leading-relaxed text-zinc-500">
        {group === "Archived"
          ? "These failed the checks against holding QQQ. Each page says which ones and keeps its full record."
          : "These held up best against QQQ after risk. None is proven: new sessions are the real test."}
      </p>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-[11px] text-zinc-500">
            {shown.length} under this tab, {archivedCount} of {strategies.length} archived · {lo} to {hi} · 1 bp costs
          </div>
          <div className="mt-3 flex flex-wrap items-end gap-2">
            <label className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
              Start
              <input
                type="date"
                min={compare.start}
                max={compare.end}
                value={start || compare.start}
                onChange={(event) => setStart(event.target.value)}
                className="mt-1 block rounded-lg border border-white/10 bg-[#0b0d10] px-2.5 py-1.5 text-[11px] text-zinc-200 outline-none focus:border-emerald-300/40"
              />
            </label>
            <label className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
              End
              <input
                type="date"
                min={compare.start}
                max={compare.end}
                value={end || compare.end}
                onChange={(event) => setEnd(event.target.value)}
                className="mt-1 block rounded-lg border border-white/10 bg-[#0b0d10] px-2.5 py-1.5 text-[11px] text-zinc-200 outline-none focus:border-emerald-300/40"
              />
            </label>
          </div>
        </div>
        <a
          href={withBase("/compare")}
          className="rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
        >
          Compare all long-term systems
        </a>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {shown.map((strategy) => (
          <a
            key={strategy.slug}
            href={withBase(`/strategies/${strategy.slug}`)}
            className="group panel flex flex-col overflow-hidden transition hover:border-white/20"
          >
            <div className="flex flex-1 flex-col p-5">
              <h2 className="text-[1.2rem] font-semibold leading-tight text-zinc-100">
                {strategy.name}
              </h2>
              <p className="mt-2 line-clamp-3 min-h-[42px] text-[12px] leading-relaxed text-zinc-400">
                {strategy.tagline}
              </p>
              <div className="mt-4 grid grid-cols-3 gap-3 border-t border-white/[0.06] pt-3">
                <Metric label="CAGR" value={pct(strategy.cagr)} tone="text-emerald-200" />
                <Metric label="Max DD" value={pct(strategy.dd)} tone="text-rose-200" />
                <Metric label="Sharpe" value={strategy.sharpe.toFixed(2)} />
              </div>
              <div className="mt-4 flex items-center justify-between text-[10px] text-zinc-500">
                <span>
                  {lo} → {hi} · 1 bp
                </span>
                <span className="transition group-hover:text-zinc-200">Open</span>
              </div>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}

function Metric({ label, value, tone = "text-zinc-200" }: { label: string; value: string; tone?: string }) {
  return (
    <div>
      <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">{label}</div>
      <div className={`tabular mt-1 text-[15px] font-medium ${tone}`}>{value}</div>
    </div>
  );
}
