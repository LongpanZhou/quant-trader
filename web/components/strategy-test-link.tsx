"use client";

import { withBase } from "@/lib/base-path";

import { useState } from "react";
import { useManifest } from "./manifest-provider";
import { useStrategyRange } from "./strategy-range";

export function StrategyTestLink({ slug }: { slug: string }) {
  const shared = useStrategyRange();
  const manifest = useManifest();
  const [localStart, setLocalStart] = useState(manifest.defaultStart);
  const [localEnd, setLocalEnd] = useState(manifest.asOf);
  const start = shared?.start ?? localStart;
  const end = shared?.end ?? localEnd;
  const setStart = shared?.setStart ?? setLocalStart;
  const setEnd = shared?.setEnd ?? setLocalEnd;
  const min = shared?.min ?? manifest.defaultStart;
  const max = shared?.max ?? manifest.asOf;
  const valid = start < end;
  const href = `/lab?slug=${encodeURIComponent(slug)}&start=${start}&end=${end}`;

  return (
    <div className="panel-soft flex flex-col gap-3 p-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="eyebrow">Custom window</div>
        <p className="mt-1 max-w-xl text-[11px] leading-relaxed text-zinc-500">
          Pick any start and end date. The chart below starts at <span className="text-zinc-300">$100</span>{" "}
          on your start date and recomputes CAGR, drawdown and Sharpe for that exact window. Open the
          lab to rerun the Python strategy.
        </p>
      </div>
      <div className="flex flex-wrap items-end gap-2">
        <label className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
          Start
          <input
            type="date"
            min={min}
            max={max}
            value={start}
            onChange={(event) => setStart(event.target.value)}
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
            onChange={(event) => setEnd(event.target.value)}
            className="mt-1 block rounded-lg border border-white/10 bg-[#0b0d10] px-2.5 py-1.5 text-[11px] text-zinc-200 outline-none focus:border-emerald-300/40"
          />
        </label>
        <a
          href={valid ? withBase(href) : undefined}
          aria-disabled={!valid}
          className={`rounded-lg px-3 py-2 text-[11px] font-semibold transition ${
            valid
              ? "bg-emerald-300 text-[#07110a] hover:bg-emerald-200"
              : "cursor-not-allowed bg-white/5 text-zinc-600"
          }`}
        >
          Run in lab →
        </a>
      </div>
      {!valid ? (
        <p className="text-[10px] text-rose-200/80 sm:ml-auto">End date must be after the start date.</p>
      ) : null}
    </div>
  );
}
