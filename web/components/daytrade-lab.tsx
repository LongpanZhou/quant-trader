"use client";

import { useEffect, useState } from "react";
import { STATIC_EXPORT, STATIC_RERUN_NOTE, withBase } from "@/lib/base-path";
import { paramLabel, type DayStats, type LabStrategy } from "@/lib/daytrade";
import { num, pct } from "@/lib/format";
import { DaytradeCurve } from "./daytrade-curve";
import { StatCard } from "./ui";

type Result = {
  ok: true;
  slug: string;
  params: Record<string, number>;
  cost: number;
  dates: string[];
  equity: number[];
  qqq: number[];
  stats: DayStats;
  benchmark: DayStats;
};

const LABEL = "block text-[11px] text-zinc-400";
const INPUT =
  "mt-1 w-full min-w-0 rounded-lg border border-white/10 bg-[#0b0d10] px-3 py-2 text-[12px] text-zinc-200 outline-none transition focus:border-emerald-300/40";

const asText = (params: Record<string, number>) =>
  Object.fromEntries(Object.entries(params).map(([key, value]) => [key, String(value)]));

/** The last calendar year a strategy may be rerun on. */
const lastYear = (end: string) => `${Number(end.slice(0, 4)) - 1}${end.slice(4)}`;

export function DaytradeLab({ strategies }: { strategies: LabStrategy[] }) {
  const [strategy, setStrategy] = useState(strategies[0]);
  const [start, setStart] = useState(lastYear(strategies[0].lastDate));
  const [end, setEnd] = useState(strategies[0].lastDate);
  const [cost, setCost] = useState(String(strategies[0].cost));
  // Kept as text while editing, so an emptied field is not silently read as 0.
  const [values, setValues] = useState(asText(strategies[0].params));
  const [result, setResult] = useState<Result | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pick = (slug: string) => {
    const next = strategies.find((s) => s.slug === slug);
    if (!next) return;
    setStrategy(next);
    setValues(asText(next.params));
    setCost(String(next.cost));
    if (end > next.lastDate || start < next.firstDate) {
      setStart(lastYear(next.lastDate));
      setEnd(next.lastDate);
    }
    setResult(null);
    setError(null);
  };

  useEffect(() => {
    const slug = new URLSearchParams(window.location.search).get("slug");
    if (slug) pick(slug);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const run = async () => {
    // The static (GitHub Pages) build has no /api routes; the button is disabled there.
    if (STATIC_EXPORT) return;
    const empty = Object.entries({ cost, ...values }).find(([, value]) => value.trim() === "");
    if (empty) {
      setError(`Enter a number for ${paramLabel(empty[0])}.`);
      return;
    }
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      const response = await fetch("/api/daytrade-backtest", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          slug: strategy.slug,
          start,
          end,
          costBps: Number(cost),
          params: Object.fromEntries(Object.entries(values).map(([key, value]) => [key, Number(value)])),
        }),
      });
      const payload = (await response.json()) as Result | { ok: false; error?: string };
      if (!payload.ok) throw new Error(payload.error || "Backtest failed");
      setResult(payload);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Backtest failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <section className="mt-8 grid gap-4 lg:grid-cols-[340px_1fr]">
      <form
        className="panel h-fit min-w-0 p-5"
        onSubmit={(event) => {
          event.preventDefault();
          void run();
        }}
      >
        <fieldset disabled={running} className="min-w-0">
          <label className={LABEL}>
            Strategy
            <select value={strategy.slug} onChange={(event) => pick(event.target.value)} className={INPUT}>
              {(["switch", "session"] as const).map((kind) => (
                <optgroup key={kind} label={kind === "switch" ? "Hold QQQ overnight" : "Hold nothing overnight"}>
                  {strategies
                    .filter((s) => s.kind === kind)
                    .map((s) => (
                      <option key={s.slug} value={s.slug}>
                        {s.name}
                      </option>
                    ))}
                </optgroup>
              ))}
            </select>
          </label>
          <p className="mt-2 text-[11px] leading-relaxed text-zinc-500">{strategy.tagline}</p>

          <div className="mt-4 grid grid-cols-2 gap-3">
            <label className={LABEL}>
              Start
              <input
                type="date"
                required
                min={strategy.firstDate}
                max={strategy.lastDate}
                value={start}
                onChange={(event) => setStart(event.target.value)}
                className={INPUT}
              />
            </label>
            <label className={LABEL}>
              End
              <input
                type="date"
                required
                min={strategy.firstDate}
                max={strategy.lastDate}
                value={end}
                onChange={(event) => setEnd(event.target.value)}
                className={INPUT}
              />
            </label>
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-zinc-500">
            Available from {strategy.firstDate} to {strategy.lastDate}.
          </p>

          <label className={`mt-4 ${LABEL}`}>
            {strategy.kind === "switch" ? "Extra cost per side (bp)" : "Cost per side (bp)"}
            <input
              type="number"
              min={0}
              max={100}
              step="any"
              value={cost}
              onChange={(event) => setCost(event.target.value)}
              className={INPUT}
            />
          </label>

          <div className="mt-5 border-t border-white/5 pt-4">
            <h2 className="text-[13px] font-semibold text-zinc-200">
              {strategy.kind === "switch" ? "Account and orders" : "Parameters"}
            </h2>
            <div className="mt-3 grid grid-cols-2 gap-3">
              {Object.keys(strategy.params).map((key) => (
                <label key={key} className={LABEL}>
                  {paramLabel(key)}
                  <input
                    type="number"
                    step="any"
                    value={values[key] ?? ""}
                    onChange={(event) => setValues((v) => ({ ...v, [key]: event.target.value }))}
                    className={INPUT}
                  />
                </label>
              ))}
            </div>
            {strategy.kind === "switch" ? (
              <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">
                Spread, slippage, price impact and fees are already counted. The rule&apos;s own settings are fixed, as they were before its last test.
              </p>
            ) : null}
          </div>

          <button
            type="submit"
            disabled={STATIC_EXPORT || running}
            className={`mt-5 w-full rounded-lg bg-emerald-300 px-4 py-2.5 text-[12px] font-semibold text-[#07110a] transition hover:bg-emerald-200 disabled:opacity-60 ${
              STATIC_EXPORT ? "disabled:cursor-not-allowed" : "disabled:cursor-wait"
            }`}
          >
            {running ? "Running Python backtest…" : "Run backtest"}
          </button>
        </fieldset>
        {STATIC_EXPORT ? (
          <p className="mt-3 text-[10px] leading-relaxed text-amber-200/80">{STATIC_RERUN_NOTE}</p>
        ) : (
          <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">
            {strategy.kind === "switch"
              ? "A run takes about ten seconds. Results are cached."
              : "A run reads 1-minute bars from disk and can take a few minutes the first time. Results are cached."}
          </p>
        )}
        {error ? (
          <div
            role="alert"
            className="mt-3 max-h-40 overflow-auto break-words rounded-lg border border-rose-300/20 bg-rose-300/[0.05] p-3 text-[11px] leading-relaxed text-rose-200"
          >
            {error}
          </div>
        ) : null}
      </form>

      <div className="min-w-0" aria-live="polite">
        {result ? (
          <Results result={result} strategy={strategy} />
        ) : (
          <div className="panel flex min-h-[320px] flex-col items-center justify-center p-8 text-center">
            <div className="text-[14px] font-medium text-zinc-300">
              {running ? "Running the selected strategy…" : "No run yet"}
            </div>
            <p className="mt-2 max-w-sm text-[11px] leading-relaxed text-zinc-500">
              The result uses the same simulator as the published pages, with QQQ bought and held over the same dates.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

function Results({ result, strategy }: { result: Result; strategy: LabStrategy }) {
  const isSwitch = strategy.kind === "switch";
  const { stats, benchmark, dates } = result;
  return (
    <>
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <div className="min-w-0">
          <h2 className="text-[14px] font-medium text-zinc-200">{strategy.name}</h2>
          <p className="mt-1 text-[11px] text-zinc-500">
            {dates[0]} to {dates[dates.length - 1]} · {result.cost} bp {isSwitch ? "extra " : ""}per side
            {Object.entries(result.params).map(([key, value]) => ` · ${paramLabel(key)} ${num(value)}`)}
          </p>
        </div>
        <a
          href={withBase(`/daytrade/${isSwitch ? "switch/" : ""}${result.slug}/`)}
          className="text-[11px] text-zinc-400 underline decoration-white/20 underline-offset-4 transition hover:text-zinc-100"
        >
          Published result
        </a>
      </div>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard
          label="Total return"
          value={pct(stats.total)}
          sub={`QQQ ${pct(benchmark.total)}`}
          tone={stats.total > 0 ? "green" : "red"}
        />
        <StatCard label="Sharpe" value={num(stats.sharpe, 2)} sub={`QQQ ${num(benchmark.sharpe, 2)}`} />
        <StatCard label="Max drawdown" value={pct(-stats.max_dd)} sub={`QQQ ${pct(-benchmark.max_dd)}`} />
        <StatCard
          label={isSwitch ? "Orders" : "Trades"}
          value={num(stats.trades)}
          sub={isSwitch ? `on ${num(stats.days_traded)} of ${num(stats.days)} sessions` : stats.avg_net_bp == null ? "no trades" : `${num(stats.avg_net_bp, 2)} bp net each`}
        />
      </div>
      <div className="panel mt-4 min-w-0 p-5">
        <DaytradeCurve dates={dates} equity={result.equity} qqq={result.qqq} />
      </div>
    </>
  );
}
