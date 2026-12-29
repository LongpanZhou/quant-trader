"use client";

import { Fragment, useState } from "react";
import { PERIOD_IDS, PERIOD_LABEL, type DayDetail, type DayStats } from "@/lib/daytrade";
import { num, pct } from "@/lib/format";
import { CostSwitch, DataTable, RowHead, Section, signTone, Td, Th } from "./daytrade-ui";

export function DaytradePeriods({
  detail,
  costs,
}: {
  detail: Pick<DayDetail, "headline_cost_bps" | "periods" | "benchmarks">;
  costs: number[];
}) {
  const [cost, setCost] = useState(detail.headline_cost_bps);
  return (
    <Section
      eyebrow="Results"
      title={`Performance at ${cost} bp per side`}
      note={`${detail.periods.holdout ? "" : "The holdout has not been run, so only development results exist. "}Strategy drawdowns are measured minute by minute, buy-and-hold drawdowns on daily closes. QQQ and TQQQ pay no costs and exclude dividends.`}
      right={<CostSwitch costs={costs} value={cost} onChange={setCost} />}
    >
      <DataTable label="Performance by period" minWidth="min-w-[980px]">
        <thead>
          <tr>
            <Th left>Period</Th>
            <Th>CAGR</Th>
            <Th>Total return</Th>
            <Th>Sharpe</Th>
            <Th>Max DD</Th>
            <Th>Trades</Th>
            <Th>Win rate</Th>
            <Th>Net/trade</Th>
            <Th>Profit factor</Th>
            <Th>Hold (min)</Th>
          </tr>
        </thead>
        <tbody>
          {PERIOD_IDS.map((id) => {
            const period = detail.periods[id];
            if (!period) return null;
            return (
              <Fragment key={id}>
                <Row name={PERIOD_LABEL[id]} sub={`${period.start} to ${period.end}`} stats={period.costs[String(cost)]} />
                {Object.entries(detail.benchmarks[id] ?? {}).map(([symbol, stats]) => (
                  <Row key={symbol} name={`${symbol}, buy and hold`} stats={stats} benchmark />
                ))}
              </Fragment>
            );
          })}
        </tbody>
      </DataTable>
    </Section>
  );
}

function Row({ name, sub, stats, benchmark = false }: { name: string; sub?: string; stats: DayStats; benchmark?: boolean }) {
  const muted = benchmark ? "text-zinc-500" : undefined;
  return (
    <tr className={benchmark ? "" : "border-t border-white/[0.1]"}>
      <RowHead className={`whitespace-nowrap ${benchmark ? "pl-6 text-zinc-500" : "font-medium"}`}>
        {name}
        {sub ? <span className="block text-[11px] font-normal text-zinc-500">{sub}</span> : null}
      </RowHead>
      <Td className={muted ?? signTone(stats.cagr)}>{pct(stats.cagr)}</Td>
      <Td className={muted ?? signTone(stats.total)}>{pct(stats.total)}</Td>
      <Td className={muted}>{num(stats.sharpe, 2)}</Td>
      <Td className={muted}>{pct(-stats.max_dd)}</Td>
      <Td className={muted}>{benchmark ? "—" : num(stats.trades)}</Td>
      <Td className={muted}>{pct(stats.win_rate)}</Td>
      <Td className={muted}>{stats.avg_net_bp == null ? "—" : `${num(stats.avg_net_bp, 2)} bp`}</Td>
      <Td className={muted}>{stats.profit_factor == null ? "—" : num(stats.profit_factor, 2)}</Td>
      <Td className={muted}>{stats.avg_hold_min == null ? "—" : num(stats.avg_hold_min)}</Td>
    </tr>
  );
}
