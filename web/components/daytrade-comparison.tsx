"use client";

import { useState } from "react";
import { withBase } from "@/lib/base-path";
import type { DayIndex, DayStats } from "@/lib/daytrade";
import { num, pct } from "@/lib/format";
import { CostSwitch, DataTable, Section, signTone, Td, Th, VerdictPill } from "./daytrade-ui";

const STICKY = "sticky left-0 z-10 bg-[#0e1013]";

export function DaytradeComparison({
  index,
}: {
  index: Pick<DayIndex, "costs" | "headline_cost_bps" | "dev" | "holdout" | "benchmarks" | "strategies">;
}) {
  const [cost, setCost] = useState(index.headline_cost_bps);
  const key = String(cost);
  const qqq = { dev: index.benchmarks.dev?.QQQ, holdout: index.benchmarks.holdout?.QQQ };

  return (
    <Section
      id="results"
      eyebrow="Comparison"
      title={`Every strategy at ${cost} bp per side`}
      note={`Ordered by Sharpe ratio at ${index.headline_cost_bps} bp. The verdict and the breakeven cost do not change with the switch: the verdict uses fixed costs, and breakeven is the cost per side at which the average development trade earns nothing.`}
      right={<CostSwitch costs={index.costs} value={cost} onChange={setCost} />}
    >
      <DataTable label="Strategy comparison" minWidth="min-w-[1000px]">
        <thead>
          <tr>
            <Th left rowSpan={2} className="sticky left-0 z-10">
              Strategy
            </Th>
            <Th left rowSpan={2}>
              Verdict
            </Th>
            <Th colSpan={3} scope="colgroup" className="border-l border-white/[0.06]">
              Development {index.dev[0].slice(0, 4)}–{index.dev[1].slice(0, 4)}
            </Th>
            <Th colSpan={3} scope="colgroup" className="border-l border-white/[0.06]">
              Holdout {index.holdout[0].slice(0, 4)}–{index.holdout[1].slice(0, 4)}
            </Th>
            <Th rowSpan={2} className="border-l border-white/[0.06]">
              Breakeven
            </Th>
            <Th rowSpan={2}>Trades</Th>
          </tr>
          <tr>
            {["dev", "holdout"].map((period) => (
              <PeriodHeads key={period} />
            ))}
          </tr>
        </thead>
        <tbody>
          {index.strategies.map((row) => (
            <tr key={row.slug} className="border-t border-white/[0.06]">
              <th scope="row" className={`${STICKY} w-[210px] min-w-[150px] px-3 py-2 text-left font-normal`}>
                <a
                  href={withBase(`/daytrade/${row.slug}/`)}
                  className="text-zinc-100 underline decoration-white/20 underline-offset-4 transition hover:text-emerald-200"
                >
                  {row.name}
                </a>
                <span className="block text-[11px] text-zinc-500">{row.family}</span>
              </th>
              <td className="px-3 py-2">
                <VerdictPill verdict={row.verdict} />
              </td>
              <PeriodCells stats={row.periods.dev?.[key]} />
              <PeriodCells stats={row.periods.holdout?.[key]} />
              <Td className="border-l border-white/[0.06] text-zinc-300">
                {row.tests.breakeven_cost_bps == null ? "—" : `${num(row.tests.breakeven_cost_bps, 2)} bp`}
              </Td>
              <Td>{num((row.periods.full ?? row.periods.dev)?.[key]?.trades ?? 0)}</Td>
            </tr>
          ))}
          <tr className="border-t border-white/20">
            <th scope="row" className={`${STICKY} px-3 py-2 text-left font-normal text-zinc-300`}>
              QQQ, buy and hold
              <span className="block text-[11px] text-zinc-500">For reference, no costs</span>
            </th>
            <td className="px-3 py-2 text-zinc-500">—</td>
            <PeriodCells stats={qqq.dev} />
            <PeriodCells stats={qqq.holdout} />
            <Td className="border-l border-white/[0.06] text-zinc-500">—</Td>
            <Td className="text-zinc-500">—</Td>
          </tr>
        </tbody>
      </DataTable>
      <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">
        CAGR is the yearly growth rate and DD the largest drop from a peak. Trades cover every period that has
        been run. A breakeven below zero means the rule lost money even before costs.
      </p>
    </Section>
  );
}

function PeriodHeads() {
  return (
    <>
      <Th className="border-l border-white/[0.06]">CAGR</Th>
      <Th>Sharpe</Th>
      <Th>Max DD</Th>
    </>
  );
}

function PeriodCells({ stats }: { stats?: DayStats }) {
  if (!stats) {
    return (
      <td colSpan={3} className="border-l border-white/[0.06] px-3 py-2 text-center text-zinc-500">
        not run yet
      </td>
    );
  }
  return (
    <>
      <Td className={`border-l border-white/[0.06] ${signTone(stats.cagr)}`}>{pct(stats.cagr)}</Td>
      <Td>{num(stats.sharpe, 2)}</Td>
      <Td>{pct(-stats.max_dd)}</Td>
    </>
  );
}
