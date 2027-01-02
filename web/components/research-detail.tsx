"use client";

import { withBase } from "@/lib/base-path";

import { memo, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { downsampleKeeping, formatSeriesDate, money, pct } from "@/lib/format";
import { versioned } from "@/lib/manifest";
import { useManifest } from "./manifest-provider";
import { Markdown } from "./markdown";
import { useStrategyRange } from "./strategy-range";
import { Pill } from "./ui";

type ProvenanceCard = {
  idea: string;
  source: string;
  url?: string | null;
  source_type?: string;
  role?: string;
  role_detail?: string;
  evidence?: string;
  confidence?: string;
};
type RejectedSource = {
  source: string;
  url?: string | null;
  why_rejected: string;
};
type Paper = { label: string; url: string };

export type Detail = {
  slug: string;
  name: string;
  tagline: string;
  summary: string;
  metrics: { cagr: number | null; dd: number | null; sharpe: number | null };
  window?: string;
  archive?: boolean;
  /** Result of the screening in research/strategies/SCREEN.json. */
  screen?: { archived: boolean; reason: string } | null;
  has_curve?: boolean;
  status?: string;
  assessment: { verdict?: string; reason?: string };
  paths: {
    report?: string | null;
    hypothesis?: string | null;
    spec?: string | null;
    provenance?: string | null;
    code?: string | null;
    code_public?: string | null;
  };
  extracted: { hypothesis: boolean; spec: boolean; provenance: boolean };
  decision: string;
  rules: string[];
  papers: Paper[];
  brief?: {
    origin: string;
    mechanism: string;
    steps: string[];
    why: string;
    falsifiers: string[];
    caveat?: string;
  };
  provenance_cards: ProvenanceCard[];
  rejected_sources: RejectedSource[];
  report_md: string;
  hypothesis_md: string;
  spec_md: string;
  provenance_md: string;
  code: string;
};

type CurvePayload = {
  start: string;
  end: string;
  dates: string[];
  values: (number | null)[];
  tqqq: (number | null)[] | null;
  /** Long-run files only: where the long run was wiped out, if it was. */
  ruin?: { date: string; last_positive: string } | null;
};

type StatBlock = { cagr: number; dd: number; sharpe: number; multiple: number };

/** web/public/data/compare/long/<slug>.json, written by research/longrun/export_web.py. */
type LongRunPayload = CurvePayload & {
  metrics: StatBlock;
  check: {
    window: [string, string];
    real: StatBlock;
    approx: StatBlock;
    daily_corr: number;
    grade: "close" | "rough" | "unreliable";
  } | null;
  late_series: Record<string, string>;
  /** Share of pre-2016 minutes with any QQQ/TQQQ position. */
  pre2016_invested: number | null;
  /** Set when the strategy's equity reaches $0 and the chart stops. */
  ruin?: { date: string; last_positive: string } | null;
};

function host(url?: string | null) {
  if (!url) return "source";
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "source";
  }
}

function roleClasses(role?: string) {
  const value = (role ?? "").toLowerCase();
  if (value.includes("reject") || value.includes("not used") || value.includes("counter"))
    return "border-rose-300/20 bg-rose-300/[0.06] text-rose-200";
  if (value.includes("inspired"))
    return "border-emerald-300/20 bg-emerald-300/[0.06] text-emerald-200";
  if (value.includes("support"))
    return "border-sky-300/20 bg-sky-300/[0.06] text-sky-200";
  if (value.includes("test") || value.includes("benchmark") || value.includes("own"))
    return "border-amber-300/20 bg-amber-300/[0.06] text-amber-200";
  if (value.includes("literature"))
    return "border-violet-300/20 bg-violet-300/[0.06] text-violet-200";
  return "border-white/10 bg-white/[0.03] text-zinc-400";
}

function fmtPct(value: number | null | undefined) {
  return value == null ? "—" : pct(value);
}

// Memoized: the lab pages re-render on every keystroke and slider tick.
export const CurveChart = memo(function CurveChart({
  slug,
  initial,
  eyebrow = "Selected window",
  footnote,
}: {
  slug: string;
  /** Draw this curve instead of fetching the 2016-2026 one; it keeps its own date range. */
  initial?: CurvePayload;
  eyebrow?: string;
  footnote?: ReactNode;
}) {
  const sharedRange = useStrategyRange();
  const shared = initial ? null : sharedRange;
  const [payload, setPayload] = useState<CurvePayload | null>(initial ?? null);
  const [localStart, setLocalStart] = useState("");
  const [localEnd, setLocalEnd] = useState("");
  const [scale, setScale] = useState<"log" | "linear">("log");
  const manifest = useManifest();
  const defaultStart = manifest.defaultStart;
  const preferredStart = (start: string, end: string) =>
    start < defaultStart && end >= defaultStart ? defaultStart : start;

  useEffect(() => {
    if (initial) {
      setPayload(initial);
      setLocalStart(preferredStart(initial.start, initial.end));
      setLocalEnd(initial.end);
      return;
    }
    const controller = new AbortController();
    setPayload(null);
    const get = (url: string) =>
      fetch(url, { signal: controller.signal }).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<CurvePayload>;
      });
    const longUrl = versioned(`/data/compare/long/${encodeURIComponent(slug)}.json`, manifest);
    const publishedUrl = versioned(`/data/compare/curves/${encodeURIComponent(slug)}.json`, manifest);
    const load = async () => {
      const long = await get(longUrl).catch(() => null);
      // Same curve as the compare page: the long run, except for a strategy wiped
      // out before the default window in the long run. The compare page draws that
      // one from its published curve (all-long default_values) when the window
      // starts on or after the default start, so do the same here.
      if (shared?.start && shared.start >= defaultStart && (!long || long.ruin)) {
        const published = await get(publishedUrl).catch(() => null);
        return published ?? long;
      }
      return long ?? (await get(publishedUrl).catch(() => null));
    };
    load()
      .then((data) => {
        if (!data) {
          if (!controller.signal.aborted) setPayload(null);
          return;
        }
        setPayload(data);
        setLocalStart(preferredStart(data.start, data.end));
        setLocalEnd(data.end);
      })
      .catch(() => {
        if (!controller.signal.aborted) setPayload(null);
      });
    return () => controller.abort();
  }, [slug, initial, shared?.start, defaultStart, manifest]);

  const start = shared?.start || localStart || payload?.start || "";
  const end = shared?.end || localEnd || payload?.end || "";
  const min = payload?.start ?? shared?.min ?? "";
  const max = payload?.end ?? shared?.max ?? "";

  const rows = useMemo(() => {
    if (!payload || !start || !end || start >= end) return [];
    const picked: { date: string; value: number; benchmark: number | null }[] = [];
    payload.dates.forEach((date, index) => {
      if (date < start || date > end) return;
      const value = payload.values[index];
      if (value == null) return;
      // Start at the first positive value: a wiped-out account ($0) cannot be rebased.
      if (!picked.length && value <= 0) return;
      picked.push({ date, value, benchmark: payload.tqqq?.[index] ?? null });
    });
    if (!picked.length) return [];
    const base = picked[0].value;
    const benchBase = picked.find((row) => row.benchmark != null)?.benchmark ?? null;
    return picked.map((row) => {
      const strategy = (row.value / base) * 100;
      return {
        date: row.date,
        strategy,
        // What is drawn: a log axis cannot show $0, so a wiped-out account's line
        // ends there while the benchmark and the dates carry on.
        line: strategy > 0 ? strategy : null,
        tqqq:
          benchBase && row.benchmark != null && row.benchmark > 0
            ? (row.benchmark / benchBase) * 100
            : null,
      };
    });
  }, [payload, start, end]);

  const summary = useMemo(() => {
    const values = rows
      .map((row) => row.strategy)
      .filter((value): value is number => value != null);
    if (values.length < 2) return null;
    const first = values[0];
    const last = values[values.length - 1];
    const days =
      (Date.parse(rows[rows.length - 1].date) - Date.parse(rows[0].date)) / 86_400_000;
    const years = days / 365.25;
    const cagr = years > 0 ? (last / first) ** (1 / years) - 1 : 0;
    let peak = values[0];
    let drawdown = 0;
    for (const value of values) {
      peak = Math.max(peak, value);
      drawdown = Math.min(drawdown, value / peak - 1);
    }
    const returns = values
      .slice(1)
      .map((value, index) => (values[index] > 0 ? value / values[index] - 1 : null))
      .filter((value): value is number => value != null);
    const mean = returns.reduce((sum, value) => sum + value, 0) / Math.max(1, returns.length);
    const sd = Math.sqrt(
      returns.reduce((sum, value) => sum + (value - mean) ** 2, 0) / Math.max(1, returns.length),
    );
    return {
      first,
      last,
      cagr: last <= 0 ? -1 : cagr,
      drawdown: Math.abs(drawdown),
      sharpe: sd > 0 ? (mean / sd) * Math.sqrt(252) : 0,
      days,
    };
  }, [rows]);

  const ticks = useMemo(() => {
    if (!rows.length) return [];
    const days =
      (Date.parse(rows[rows.length - 1].date) - Date.parse(rows[0].date)) / 86_400_000;
    if (days > 900) {
      const years = rows.filter(
        (row, index) => index === 0 || row.date.slice(0, 4) !== rows[index - 1].date.slice(0, 4),
      );
      const step = Math.max(1, Math.ceil(years.length / 7));
      return years.filter((_, index) => index % step === 0).map((row) => row.date);
    }
    if (rows.length < 3) return rows.map((row) => row.date);
    const count = Math.min(7, rows.length);
    return Array.from({ length: count }, (_, index) =>
      rows[Math.round((index * (rows.length - 1)) / (count - 1))].date,
    );
  }, [rows]);

  // Draw at most ~1200 points: 27 years of daily rows is ~7000, and Recharts
  // cost grows with every point. The summary above still uses every day.
  const drawn = useMemo(() => {
    const lastLine = rows.reduce((at, row, index) => (row.line != null ? index : at), -1);
    const keep = [...ticks];
    if (lastLine >= 0) keep.push(rows[lastLine].date); // where a wiped-out line ends
    return downsampleKeeping(rows, 1200, keep);
  }, [rows, ticks]);

  const tickFormat = (value: string) => {
    const days = summary?.days ?? 0;
    if (days > 900) return value.slice(0, 4);
    if (days > 140) return value.slice(2, 7);
    return value.slice(5);
  };

  if (!payload) {
    return <div className="panel h-[320px] animate-pulse bg-white/[0.02]" />;
  }

  return (
    <section className="panel p-4 sm:p-6">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="eyebrow">{eyebrow}</div>
          <h2 className="mt-1 text-lg font-semibold text-zinc-100">Growth of $100</h2>
          <p className="mt-1 text-[11px] text-zinc-500">
            {start} to {end} · $100 at start · 1 bp costs · TQQQ benchmark from 2010-02-11
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          {!shared ? (
            <>
              <label className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                Start
                <input
                  type="date"
                  min={min}
                  max={max}
                  value={start}
                  onChange={(event) => setLocalStart(event.target.value)}
                  className="mt-1 block rounded-lg border border-white/10 bg-[#0b0d10] px-2.5 py-1.5 text-[11px] text-zinc-200 outline-none focus:border-emerald-300/40"
                />
              </label>
              <label className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                End
                <input
                  type="date"
                  min={min}
                  max={max}
                  value={end}
                  onChange={(event) => setLocalEnd(event.target.value)}
                  className="mt-1 block rounded-lg border border-white/10 bg-[#0b0d10] px-2.5 py-1.5 text-[11px] text-zinc-200 outline-none focus:border-emerald-300/40"
                />
              </label>
            </>
          ) : null}
          <div className="flex rounded-lg border border-white/10 bg-black/20 p-0.5">
            {(["linear", "log"] as const).map((option) => (
              <button
                key={option}
                onClick={() => setScale(option)}
                className={`rounded-md px-2.5 py-1 text-[10px] uppercase tracking-[0.14em] transition ${
                  scale === option ? "bg-white/10 text-zinc-100" : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                {option}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <RangeMetric label="$100 becomes" value={summary ? money(summary.last, 0) : "—"} tone="text-emerald-200" />
        <RangeMetric label="CAGR" value={summary ? pct(summary.cagr) : "—"} tone="text-zinc-200" />
        <RangeMetric label="Max drawdown" value={summary ? pct(-summary.drawdown) : "—"} tone="text-rose-200" />
        <RangeMetric label="Sharpe" value={summary ? summary.sharpe.toFixed(2) : "—"} tone="text-zinc-200" />
      </div>

      {rows.length < 2 ? (
        <div className="mt-4 flex h-[320px] items-center justify-center rounded-xl border border-dashed border-white/10 text-center text-[12px] text-zinc-500">
          Choose an end date after the start date to draw the curve.
        </div>
      ) : (
        <div className="mt-4 h-[360px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={drawn} margin={{ top: 8, right: 12, bottom: 4, left: -8 }}>
              <CartesianGrid stroke="#22262c" strokeDasharray="4 6" vertical={false} />
              <XAxis
                dataKey="date"
                ticks={ticks}
                interval={0}
                tickFormatter={tickFormat}
                tick={{ fill: "#9aa1ab", fontSize: 12 }}
                axisLine={{ stroke: "#2a3037" }}
                tickLine={false}
              />
              <YAxis
                scale={scale}
                domain={["auto", "auto"]}
                tick={{ fill: "#9aa1ab", fontSize: 12 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(value: number) => (value >= 1 ? `${Math.round(value)}` : `${Number(value.toPrecision(1))}`)}
                width={56}
              />
              <Tooltip
                formatter={(value: number, name: string) => [`$${Number(value).toFixed(1)}`, name]}
                labelFormatter={(value: string) => formatSeriesDate(value)}
                contentStyle={{
                  background: "#0b0d10",
                  border: "1px solid #2a2f36",
                  borderRadius: 12,
                  fontSize: 12,
                }}
              />
              <Line
                type="linear"
                dataKey="tqqq"
                name="TQQQ"
                stroke="#71717a"
                strokeWidth={1.4}
                strokeDasharray="4 4"
                dot={false}
                connectNulls
                isAnimationActive={false}
              />
              <Line
                type="linear"
                dataKey="line"
                name="System"
                stroke="#9ae6a5"
                strokeWidth={2.2}
                dot={false}
                connectNulls
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      <p className="mt-3 text-[10px] leading-relaxed text-zinc-600">
        {footnote ?? (
          <>
            Both lines are rebased to $100 on {start || "the start date"}. Before 2016 the minutes are
            rebuilt from daily bars and TQQQ before 2010 is synthetic, so those years are an
            approximation; the 2016-2026 record and audit verdict above are unchanged.
          </>
        )}
      </p>
    </section>
  );
});

const GRADE_TEXT: Record<string, { label: string; tone: string; note: string }> = {
  close: {
    label: "Close approximation",
    tone: "border-emerald-300/20 bg-emerald-300/[0.05] text-emerald-200",
    note: "Rebuilding the minutes from daily bars barely changed this system's 2016-2026 result.",
  },
  rough: {
    label: "Rough approximation",
    tone: "border-amber-300/20 bg-amber-300/[0.05] text-amber-200",
    note: "Rebuilding the minutes from daily bars changed this system's 2016-2026 result noticeably, so treat the long run as a rough guide.",
  },
  unreliable: {
    label: "Not reliable",
    tone: "border-rose-300/20 bg-rose-300/[0.05] text-rose-200",
    note: "This system depends on real intraday prices: rebuilding the minutes from daily bars changed its 2016-2026 result a lot, so its pre-2016 curve says little about the real rule.",
  },
};

function seriesName(file: string) {
  return file.replace(/\.parquet$/, "").replace(/-1d-yahoo$/, "").replace(/_X$/, "=X");
}

/**
 * The strategy's own code run from 1999 (research/longrun). Before 2016 every
 * minute inside a day is rebuilt from that day's open/high/low/close, so the
 * curve is an approximation. The grade comes from running 2016-2026 the same
 * way and comparing it with the real-minute curve.
 */
export function LongRunSection({ slug }: { slug: string }) {
  const [payload, setPayload] = useState<LongRunPayload | null | undefined>(undefined);
  const manifest = useManifest();

  useEffect(() => {
    const controller = new AbortController();
    fetch(versioned(`/data/compare/long/${encodeURIComponent(slug)}.json`, manifest), {
      signal: controller.signal,
    })
      .then((response) => (response.ok ? (response.json() as Promise<LongRunPayload>) : null))
      .then((data) => setPayload(data))
      .catch(() => {
        if (!controller.signal.aborted) setPayload(null);
      });
    return () => controller.abort();
  }, [slug, manifest]);

  if (payload === undefined) {
    return <div className="panel h-[320px] animate-pulse bg-white/[0.02]" />;
  }
  if (payload === null) return null;

  const check = payload.check;
  const grade = check ? GRADE_TEXT[check.grade] : null;
  const late = Object.entries(payload.late_series ?? {});
  const startYear = payload.start.slice(0, 4);

  return (
    <section className="space-y-3">
      <div className="panel-soft p-5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="eyebrow">Long run · {startYear} to now</div>
          {grade ? (
            <span
              className={`rounded-full border px-2.5 py-0.5 text-[10px] uppercase tracking-[0.12em] ${grade.tone}`}
            >
              {grade.label}
            </span>
          ) : null}
        </div>
        <h2 className="mt-1 text-lg font-semibold text-zinc-100">
          The same code, run from {payload.start} to {payload.end}
        </h2>
        <p className="mt-2 max-w-3xl text-[12px] leading-relaxed text-zinc-400">
          Minute bars only exist from 2016. Before that, each day&apos;s minutes are rebuilt from its
          open, high, low and close, and TQQQ before its 2010 launch is a synthetic 3x Nasdaq-100
          fund built from the index&apos;s daily OHLC, with its fee and borrowing costs. The daily
          prices are real; the path inside each day before 2016 is made up. The synthetic TQQQ
          loses 99.5% by 2010, so a 1999-start run that holds TQQQ through 2000-2002 is a
          hypothetical stress test, not the real fund.
          {late.length ? (
            <>
              {" "}
              This system also reads{" "}
              {late.map(([name, first]) => `${seriesName(name)} (from ${first})`).join(", ")}, so its
              run starts a year after the latest of them.
            </>
          ) : null}
        </p>
        {payload.pre2016_invested != null && payload.pre2016_invested < 0.05 ? (
          <p className="mt-3 max-w-3xl rounded-lg border border-amber-300/20 bg-amber-300/[0.05] px-3 py-2 text-[12px] leading-relaxed text-amber-100/90">
            Before 2016 this system held QQQ or TQQQ only{" "}
            {(payload.pre2016_invested * 100).toFixed(1)}% of the time: its signal rarely fires on
            rebuilt minutes, or it relies on a calendar that starts in 2016. Its pre-2016 curve is
            mostly cash and says little about the rule.
          </p>
        ) : null}
        {payload.ruin ? (
          <p className="mt-3 max-w-3xl rounded-lg border border-rose-300/20 bg-rose-300/[0.05] px-3 py-2 text-[12px] leading-relaxed text-rose-100/90">
            Equity reached $0 on {payload.ruin.date}. The chart stops at{" "}
            {payload.ruin.last_positive}; the -100% metric is the full{" "}
            {payload.start.slice(0, 4)}-{payload.end.slice(0, 4)} result.
            {check?.grade === "unreliable"
              ? " The pre-2016 path is reconstructed from daily OHLC, so this curve is an artifact, not a tradable result."
              : ""}
          </p>
        ) : null}
        {check && grade ? (
          <div className="mt-4 grid gap-3 sm:grid-cols-[1.4fr_1fr]">
            <p className="text-[12px] leading-relaxed text-zinc-400">
              <span className="text-zinc-200">Accuracy check.</span> {grade.note} Over{" "}
              {check.window[0].slice(0, 4)}-{check.window[1].slice(0, 4)}, it returned{" "}
              {pct(check.real.cagr)} a year on real minutes and {pct(check.approx.cagr)} on rebuilt
              ones; their daily returns correlate {check.daily_corr.toFixed(2)}.
            </p>
            <div className="grid grid-cols-2 gap-2">
              <RangeMetric label="2016-26, real minutes" value={pct(check.real.cagr)} tone="text-zinc-200" />
              <RangeMetric label="2016-26, rebuilt" value={pct(check.approx.cagr)} tone="text-zinc-200" />
            </div>
          </div>
        ) : null}
      </div>
    </section>
  );
}

function RangeMetric({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div className="rounded-lg border border-white/[0.06] bg-white/[0.015] px-3 py-2">
      <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">{label}</div>
      <div className={`tabular mt-1 text-[15px] font-medium ${tone}`}>{value}</div>
    </div>
  );
}

export function CodePanel({
  code,
  codeUrl,
  path,
  name,
}: {
  code: string;
  codeUrl?: string | null;
  path?: string | null;
  name: string;
}) {
  const [copied, setCopied] = useState(false);
  const lines = code ? code.split("\n").length : 0;

  const copy = async () => {
    if (!code) return;
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard unavailable */
    }
  };

  if (!code) {
    return (
      <section className="panel p-5">
        <div className="eyebrow">Source code</div>
        <h2 className="mt-1 text-lg font-semibold text-zinc-100">Code not found</h2>
        <p className="mt-2 text-[12px] text-zinc-500">
          No <code>strategy.py</code> was found for this system.
        </p>
      </section>
    );
  }

  return (
    <section className="panel overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.06] px-4 py-4 sm:px-5">
        <div>
          <div className="eyebrow">Source code</div>
          <h2 className="mt-1 text-lg font-semibold text-zinc-100">{name} implementation</h2>
          <p className="mt-1 break-all text-[11px] text-zinc-500">
            {lines} lines · Python · {path}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={copy}
            className="rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
          >
            {copied ? "Copied" : "Copy"}
          </button>
          {codeUrl ? (
            <a
              href={withBase(codeUrl)}
              target="_blank"
              rel="noreferrer"
              className="rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
            >
              Raw .py →
            </a>
          ) : null}
        </div>
      </div>
      <pre className="max-h-[560px] overflow-auto p-4 text-[12.5px] leading-[1.55] text-zinc-300">
        <code>{code}</code>
      </pre>
    </section>
  );
}

function ProvenancePanel({ detail }: { detail: Detail }) {
  const cards = detail.provenance_cards ?? [];
  const rejected = detail.rejected_sources ?? [];
  const linked = cards.filter((item) => Boolean(item.url)).length;
  const internal = cards.length - linked;

  return (
    <section className="panel p-5">
      <div className="eyebrow">Provenance</div>
      <h2 className="mt-1 text-lg font-semibold text-zinc-100">
        Where each part comes from
      </h2>
      <p className="mt-2 max-w-3xl text-[11px] leading-relaxed text-zinc-500">
        Which paper or internal test supports each rule. A paper supporting a component does not
        prove this exact system. “Internal test” means the rule came from the research process,
        not an external paper.
      </p>

      <div className="mt-3 flex flex-wrap gap-2 text-[10px] uppercase tracking-[0.1em]">
        <span className="rounded-full border border-sky-300/20 bg-sky-300/[0.06] px-2 py-0.5 text-sky-200">
          {linked} linked paper{linked === 1 ? "" : "s"}
        </span>
        <span className="rounded-full border border-amber-300/20 bg-amber-300/[0.06] px-2 py-0.5 text-amber-200">
          {internal} internal / own-test
        </span>
      </div>

      {!cards.length ? (
        <div className="mt-4 rounded-xl border border-dashed border-white/10 p-4 text-[11px] leading-relaxed text-zinc-500">
          {detail.provenance_md
            ? "No structured source cards were saved. The original provenance notes are reproduced below; citations without a URL are literature references, not linked papers."
            : "No component-level source mapping was saved by the original research agent. This system is an internal hypothesis; the rules and report are not an external replication."}
        </div>
      ) : null}

      {!cards.length && detail.provenance_md ? (
        <div className="mt-4">
          <Markdown>{detail.provenance_md}</Markdown>
        </div>
      ) : null}

      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        {cards.map((item, index) => (
          <div
            key={`${item.source}-${index}`}
            className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`rounded-full border px-2 py-0.5 text-[9px] uppercase tracking-[0.1em] ${roleClasses(item.role)}`}
              >
                {item.role || "source"}
              </span>
              {item.source_type ? (
                <span className="inline-block max-w-[240px] truncate text-[9px] uppercase tracking-[0.1em] text-zinc-600">
                  {item.source_type}
                </span>
              ) : null}
              {item.confidence ? (
                <span className="text-[9px] uppercase tracking-[0.1em] text-zinc-600">
                  {item.confidence} confidence
                </span>
              ) : null}
            </div>
            <div className="mt-2 text-[13px] font-medium leading-snug text-zinc-200">
              {item.idea}
            </div>
            <div className="mt-1 text-[11px] text-zinc-500">
              {item.url ? (
                <a
                  href={item.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-zinc-300 underline decoration-white/15 underline-offset-2 transition hover:text-emerald-200"
                >
                  {item.source}
                </a>
              ) : (
                item.source
              )}
              {item.url ? <span> · {host(item.url)}</span> : null}
            </div>
            {item.role_detail &&
            item.role_detail.toLowerCase() !== (item.role ?? "").toLowerCase() ? (
              <p className="mt-1 text-[10px] leading-relaxed text-zinc-600">{item.role_detail}</p>
            ) : null}
            {item.evidence ? (
              <p className="mt-2 text-[11px] leading-relaxed text-zinc-500">{item.evidence}</p>
            ) : null}
          </div>
        ))}
      </div>

      {rejected.length ? (
        <div className="mt-5">
          <div className="text-[10px] uppercase tracking-[0.14em] text-rose-200/80">
            Tested and rejected
          </div>
          <div className="mt-2 space-y-2">
            {rejected.map((item, index) => (
              <div
                key={`${item.source}-${index}`}
                className="rounded-lg border border-rose-300/10 bg-rose-300/[0.03] p-3"
              >
                <div className="text-[11px] text-zinc-300">
                  {item.url ? (
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noreferrer"
                      className="underline decoration-white/15 underline-offset-2 hover:text-rose-200"
                    >
                      {item.source}
                    </a>
                  ) : (
                    item.source
                  )}
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-zinc-500">
                  {item.why_rejected}
                </p>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {detail.provenance_md ? (
        <details className="mt-5">
          <summary className="cursor-pointer text-[10px] uppercase tracking-[0.14em] text-zinc-500">
            Full provenance text
          </summary>
          <Markdown className="mt-3">{detail.provenance_md}</Markdown>
        </details>
      ) : null}
    </section>
  );
}

function DecisionPanel({ detail }: { detail: Detail }) {
  const rules = detail.rules ?? [];
  const reason = detail.assessment.reason;
  const verdict = detail.assessment.verdict;

  return (
    <div className="panel p-5">
      <div className="eyebrow">Decision process</div>
      <h2 className="mt-1 text-lg font-semibold text-zinc-100">How it decides</h2>
      <p className="mt-3 text-[13px] leading-relaxed text-zinc-400">
        {detail.decision || detail.summary}
      </p>
      {rules.length ? (
        <ol className="mt-4 space-y-3">
          {rules.map((rule, index) => (
            <li key={`${rule}-${index}`} className="flex gap-3 text-[13px] leading-relaxed text-zinc-300">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-white/10 text-[10px] text-zinc-400">
                {index + 1}
              </span>
              {rule}
            </li>
          ))}
        </ol>
      ) : detail.spec_md ? (
        <details className="mt-4">
          <summary className="cursor-pointer text-[10px] uppercase tracking-[0.14em] text-zinc-500">
            Full rule specification
          </summary>
          <Markdown className="mt-2">{detail.spec_md}</Markdown>
        </details>
      ) : null}
      <div className="mt-5 rounded-xl border border-amber-300/15 bg-amber-300/[0.04] p-4">
        <div className="text-[10px] uppercase tracking-[0.14em] text-amber-200/80">
          Audit assessment
        </div>
        <p className="mt-2 text-[13px] leading-relaxed text-zinc-300">
          {reason || "No separate assessment was recorded for this system."}
        </p>
        {verdict ? (
          <p className="mt-2 text-[10px] uppercase tracking-[0.1em] text-zinc-500">
            Verdict: <span className="text-zinc-300">{verdict}</span>
          </p>
        ) : null}
      </div>
    </div>
  );
}

function BriefCard({
  index,
  label,
  children,
}: {
  index: number;
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
      <div className="flex items-center gap-2">
        <span className="flex h-5 w-5 items-center justify-center rounded-full border border-white/10 text-[10px] text-zinc-400">
          {index}
        </span>
        <div className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">{label}</div>
      </div>
      <div className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">{children}</div>
    </div>
  );
}

function ResearchBrief({ detail }: { detail: Detail }) {
  const brief = detail.brief;
  if (!brief) return null;
  const steps = (brief.steps ?? []).filter(Boolean).slice(0, 6);
  const falsifiers = (brief.falsifiers ?? []).filter(Boolean).slice(0, 6);

  return (
    <section className="panel p-5">
      <div className="eyebrow">Research brief</div>
      <h2 className="mt-1 text-lg font-semibold text-zinc-100">
        The idea, the mechanism and the evidence
      </h2>
      <p className="mt-2 max-w-3xl text-[11px] leading-relaxed text-zinc-500">
        Read this first: where the rule came from, how each part is meant to work, why it might
        survive, and what evidence would prove it wrong.
      </p>
      <div className="mt-5 grid items-start gap-4 md:grid-cols-2">
        <BriefCard index={1} label="Where the idea came from">
          <p>{brief.origin}</p>
        </BriefCard>
        <BriefCard index={2} label="How it works, part by part">
          <p>{brief.mechanism}</p>
          {steps.length ? (
            <ol className="mt-3 space-y-2">
              {steps.map((step, stepIndex) => (
                <li key={`${step}-${stepIndex}`} className="flex gap-2">
                  <span className="mt-0.5 text-[10px] tabular text-zinc-500">
                    {stepIndex + 1}.
                  </span>
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          ) : null}
        </BriefCard>
        <BriefCard index={3} label="Why it could work">
          <p>{brief.why}</p>
        </BriefCard>
        <BriefCard index={4} label="What would falsify it">
          {falsifiers.length ? (
            <ul className="space-y-2">
              {falsifiers.map((item, itemIndex) => (
                <li key={`${item}-${itemIndex}`} className="flex gap-2">
                  <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-zinc-500" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p>No separate falsifiers were saved for this system.</p>
          )}
        </BriefCard>
      </div>
      <p className="mt-4 text-[11px] leading-relaxed text-zinc-500">
        Part-by-part source mapping follows in Provenance. A paper supporting a component does not
        prove this exact rule; where no paper is linked, the idea is an internal hypothesis.
      </p>
    </section>
  );
}

function PaperPanel({ detail }: { detail: Detail }) {
  const papers = detail.papers ?? [];
  return (
    <div className="panel p-5">
      <div className="eyebrow">Research</div>
      <h2 className="mt-1 text-lg font-semibold text-zinc-100">Papers & sources</h2>
      {papers.length ? (
        <div className="mt-4 space-y-3">
          {papers.map((paper) => (
            <a
              key={`${paper.label}-${paper.url}`}
              href={paper.url}
              target="_blank"
              rel="noreferrer"
              className="block rounded-lg border border-white/[0.06] p-3 transition hover:border-white/15 hover:bg-white/[0.02]"
            >
              <div className="text-[12px] font-medium leading-snug text-zinc-200">
                {paper.label}
              </div>
              <div className="mt-1 text-[10px] text-zinc-500">{host(paper.url)}</div>
            </a>
          ))}
        </div>
      ) : (
        <p className="mt-3 text-[12px] leading-relaxed text-zinc-500">
          No external paper is linked. The origin, mechanism and part-by-part sources are shown in
          the Research brief and Provenance sections above; where no source exists, the part is an
          internal test.
        </p>
      )}
      <a
        href="#full-report"
        className="mt-4 inline-flex rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
      >
        Read full report ↓
      </a>
    </div>
  );
}

/**
 * A strategy's 2016-2026 record: metrics, curve, rules, sources, report and code.
 * `embedded` drops the page header so it can sit under a strategy dashboard.
 */
export function ResearchDetail({ detail, embedded = false }: { detail: Detail; embedded?: boolean }) {
  const manifest = useManifest();
  return (
    <div className="space-y-6">
      {embedded ? (
        <div>
          <div className="eyebrow">Same-window record</div>
          <h2 className="display mt-1 text-2xl font-semibold text-zinc-100 sm:text-[1.7rem]">
            2016-2026 results, rules and Python code
          </h2>
          <p className="mt-2 max-w-3xl text-[12px] leading-relaxed text-zinc-500">
            The same rule run on the 2016-2026 window every system shares, so it can be compared
            with the rest of the library.
          </p>
        </div>
      ) : null}
      <div className={`flex flex-wrap items-center justify-between gap-3 ${embedded ? "hidden" : ""}`}>
        <a
          href={withBase("/strategies/")}
          className="inline-flex text-[11px] text-zinc-500 transition hover:text-zinc-200"
        >
          ← Library
        </a>
        <a
          href={withBase("/compare")}
          className={`rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100 ${
            detail.archive ? "hidden" : ""
          }`}
        >
          Compare all long-term systems
        </a>
      </div>

      <section className={`panel-soft p-5 sm:p-6 ${embedded ? "hidden" : ""}`}>
        <div className="flex flex-wrap items-center gap-2">
          {detail.archive || detail.screen?.archived ? <Pill>Archived</Pill> : null}
          {detail.screen && !detail.screen.archived ? <Pill>Under observation</Pill> : null}
          {detail.status ? <Pill>{detail.status === "Strategy" ? "Long-term" : detail.status}</Pill> : null}
          {detail.assessment.verdict ? <Pill>{detail.assessment.verdict}</Pill> : null}
          <span className="text-[11px] text-zinc-500">
            {(detail.papers ?? []).length
              ? `${(detail.papers ?? []).length} linked paper${(detail.papers ?? []).length === 1 ? "" : "s"}`
              : "no linked paper · internal hypothesis"}
          </span>
          <span className="text-[11px] text-zinc-500">
            {detail.window ?? "2016-2026"} · 1 bp
          </span>
        </div>
        <h1 className="display mt-4 text-[2.2rem] font-semibold text-zinc-50 sm:text-[3rem]">
          {detail.name}
        </h1>
        <p className="mt-3 max-w-3xl text-[15px] leading-relaxed text-zinc-300">{detail.tagline}</p>
        <p className="mt-2 max-w-3xl text-[13px] leading-relaxed text-zinc-400">{detail.summary}</p>
      </section>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Full-window CAGR" value={fmtPct(detail.metrics.cagr)} tone="text-emerald-200" />
        <Metric label="Full-window max drawdown" value={fmtPct(detail.metrics.dd)} tone="text-rose-200" />
        <Metric
          label="Full-window Sharpe"
          value={detail.metrics.sharpe == null ? "—" : detail.metrics.sharpe.toFixed(2)}
          tone="text-zinc-200"
        />
        <Metric label="Full window" value={detail.window === "2016-2023" ? "2016-23" : "2016-26"} tone="text-zinc-200" />
      </section>
      <p className="text-[10px] leading-relaxed text-zinc-500">
        These four cards are the published {detail.window ?? "2016-2026"} record. The chart below
        and the library default to the common {manifest.defaultStart} to {manifest.asOf} window.
      </p>

      {detail.brief?.caveat ? (
        <div className="rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4">
          <div className="text-[10px] uppercase tracking-[0.14em] text-amber-200/80">
            Caveat
          </div>
          <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
            {detail.brief.caveat}
          </p>
        </div>
      ) : null}

      {detail.archive ? (
        <div className="panel-soft p-4 text-[12px] leading-relaxed text-zinc-400">
          This is a development-only or below-bar system. It is kept in the
          archive for completeness and is not part of the 2016-2026 above-TQQQ ranking.
        </div>
      ) : null}

      {detail.screen ? (
        <div className="panel-soft p-4 text-[12px] leading-relaxed text-zinc-400">
          <span className="font-medium text-zinc-200">
            {detail.screen.archived ? "Why it is archived." : "Under observation, not proven."}
          </span>{" "}
          {detail.screen.reason}
        </div>
      ) : null}

      {detail.archive ? null : <LongRunSection slug={detail.slug} />}

      {detail.has_curve === false ? null : <CurveChart slug={detail.slug} eyebrow="Selected window" />}

      <ResearchBrief detail={detail} />

      <section className="grid items-start gap-5 lg:grid-cols-[1.05fr_0.95fr]">
        <DecisionPanel detail={detail} />
        <PaperPanel detail={detail} />
      </section>

      <ProvenancePanel detail={detail} />

      {detail.hypothesis_md ? (
        <details className="panel p-5">
          <summary className="cursor-pointer text-[11px] uppercase tracking-[0.14em] text-zinc-500">
            Pre-registered hypothesis {detail.extracted.hypothesis ? "(from report.md)" : ""}
          </summary>
          <Markdown className="mt-3">{detail.hypothesis_md}</Markdown>
        </details>
      ) : null}

      {detail.spec_md ? (
        <details className="panel p-5">
          <summary className="cursor-pointer text-[11px] uppercase tracking-[0.14em] text-zinc-500">
            Specification and execution {detail.extracted.spec ? "(from report.md)" : ""}
          </summary>
          <Markdown className="mt-3">{detail.spec_md}</Markdown>
        </details>
      ) : null}

      <section id="full-report" className="panel p-5">
        <div className="eyebrow">Full report</div>
        <h2 className="mt-1 text-lg font-semibold text-zinc-100">
          Original pre-registration and notes
        </h2>
        <p className="mt-2 max-w-3xl text-[11px] leading-relaxed text-zinc-500">
          The record behind the rules: sources, falsifiers, results and limitations. The
          dated note at the top points to the consolidated audit.
        </p>
        <Markdown>{detail.report_md}</Markdown>
      </section>

      <CodePanel
        code={detail.code}
        codeUrl={detail.paths.code_public}
        path={detail.paths.code}
        name={detail.name}
      />

      <p className="text-[11px] leading-relaxed text-zinc-500">
        Metrics are 2016-2026 daily-close, next-open fills, 2% band and 1 bp costs. Where a
        post-freeze tune changed a system, the page shows the pre-registered freeze; the audit
        assessment above records the published validity verdict.
      </p>
    </div>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div className="panel-soft p-4">
      <div className="text-[10px] uppercase tracking-[0.14em] text-zinc-500">{label}</div>
      <div className={`tabular mt-2 text-[1.45rem] font-semibold leading-none ${tone}`}>{value}</div>
    </div>
  );
}
