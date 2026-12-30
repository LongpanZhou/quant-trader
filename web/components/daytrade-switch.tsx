import { DataTable, RowHead, Section, signTone, Td, Th } from "@/components/daytrade-ui";
import { withBase } from "@/lib/base-path";
import { num, pct } from "@/lib/format";
import type { SwitchIndex } from "@/lib/daytrade";

/** Rules that decide how much QQQ to own during the session, around holding it every night. */
export function DaytradeSwitch({ index }: { index: SwitchIndex }) {
  const { rows } = index;
  const periods = Object.keys(rows[0].periods);
  const held = rows[0].periods;
  return (
    <Section
      id="switch"
      eyebrow="Strategies"
      title={`${rows.filter((r) => r.beats).length} of ${rows.length} day-trade rules beat holding QQQ in both periods`}
      note={`Each one holds QQQ every night and moves between nothing and double during the session. Settings were chosen on 2016–2023; 2024–2026 was run afterwards. Results are for a $${num(index.account)} account and include spread, slippage, SEC and FINRA fees, a spread that widens when prices jump, trading halts, late and lost orders, and the price impact of the order. Dividends and taxes are not in this table.`}
    >
      <DataTable label="Session switches against holding QQQ" minWidth="min-w-[820px]">
        <thead>
          <tr>
            <Th left> </Th>
            {periods.map((p) => [
              <Th key={`${p}c`}>{p} CAGR</Th>,
              <Th key={`${p}s`}>Sharpe</Th>,
              <Th key={`${p}d`}>Max DD</Th>,
            ])}
            <Th>Beats QQQ in both</Th>
          </tr>
        </thead>
        <tbody>
          <tr className="border-t border-white/[0.06]">
            <RowHead>Holding QQQ</RowHead>
            {periods.map((p) => [
              <Td key={`${p}c`}>{pct(held[p].qqq.cagr)}</Td>,
              <Td key={`${p}s`}>{num(held[p].qqq.sharpe, 2)}</Td>,
              <Td key={`${p}d`}>{pct(-held[p].qqq.max_dd)}</Td>,
            ])}
            <Td> </Td>
          </tr>
          {rows.map((row) => (
            <tr key={row.slug} className={`border-t border-white/[0.06] ${row.beats ? "bg-emerald-300/[0.05]" : ""}`}>
              <RowHead>
                <a href={withBase(`/daytrade/switch/${row.slug}/`)} className="underline decoration-white/20 underline-offset-4 hover:decoration-white/60">
                  {row.name}
                </a>
              </RowHead>
              {periods.map((p) => [
                <Td key={`${p}c`} className={signTone(row.periods[p].main.cagr)}>
                  {pct(row.periods[p].main.cagr)}
                </Td>,
                <Td key={`${p}s`}>{num(row.periods[p].main.sharpe, 2)}</Td>,
                <Td key={`${p}d`}>{pct(-row.periods[p].main.max_dd)}</Td>,
              ])}
              <Td>{row.beats ? "yes" : "no"}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
      <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
        &quot;Beats&quot; means a higher return and Sharpe ratio with no deeper drawdown. {num(index.variants_tried)} variants have been
        tried in this project, so some of these leads may be luck. Doubling needs a margin account. Around TQQQ, without
        borrowing, only opening volume beat holding TQQQ in both periods. None has traded live.
      </p>
    </Section>
  );
}
