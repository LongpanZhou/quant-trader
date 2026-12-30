import { DataTable, RowHead, Section, signTone, Td, Th } from "@/components/daytrade-ui";
import { num, pct } from "@/lib/format";
import type { SwitchRow } from "@/lib/daytrade";

const NAMES: Record<string, string> = {
  held: "just holding it",
  drive: "opening drive",
  vwap: "VWAP trend",
  late: "late strength",
  upvolume: "after heavy selling volume",
  blend: "blend of five rules",
};

/** Rules that decide how much of the index to own during the session, around holding it every night. */
export function DaytradeSwitch({ rows }: { rows: SwitchRow[] }) {
  const periods = Object.keys(rows[0].periods);
  const years = Object.keys(rows[0].yearly);
  const shown = rows.filter((r) => ["held", "drive", "blend"].includes(r.rule));
  return (
    <Section
      id="switch"
      eyebrow="Session switches"
      title="Own the index at night, day-trade the session"
      note="The index is held every night. During the session the rule moves QQQ between nothing and double, and TQQQ between nothing and one times, without borrowing. Settings were chosen on 2016–2023 and fixed before a single run on 2024–2026. Costs per trade: half a one-cent spread, the same again for slippage, and the SEC and FINRA fees on sales."
    >
      <DataTable label="Session switches against holding the index" minWidth="min-w-[760px]">
        <thead>
          <tr>
            <Th left> </Th>
            {periods.map((p) => [
              <Th key={`${p}c`}>{p} CAGR</Th>,
              <Th key={`${p}s`}>Sharpe</Th>,
              <Th key={`${p}d`}>Max DD</Th>,
            ])}
            <Th>Beats it in both</Th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.asset + row.rule} className={`border-t border-white/[0.06] ${row.beats ? "bg-emerald-300/[0.05]" : ""}`}>
              <RowHead>
                {row.asset}, {NAMES[row.rule] ?? row.rule}
              </RowHead>
              {periods.map((p) => [
                <Td key={`${p}c`} className={signTone(row.periods[p].cagr)}>
                  {pct(row.periods[p].cagr)}
                </Td>,
                <Td key={`${p}s`}>{num(row.periods[p].sharpe, 2)}</Td>,
                <Td key={`${p}d`}>{pct(-row.periods[p].max_dd)}</Td>,
              ])}
              <Td>{row.rule === "held" ? "" : row.beats ? "yes" : "no"}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
      <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
        The opening drive owns the index for the rest of the session only when QQQ gained more than 0.15% in its first 15
        minutes, about three days in ten. The blend averages the four rules here with noise-area momentum. Three of the four
        rules failed on 2024–2026. Dealing the opening drive&apos;s signals to random days matched its 2024–2026 Sharpe ratio on
        QQQ 6.5% of the time, and without its ten best days it added nothing in that period. An opening-drive strategy in the
        main library had already done well in 2024–2026, so that period was not completely unseen.
      </p>
      <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Year by year</h3>
      <div className="mt-3">
        <DataTable label="Session switches by year" minWidth="min-w-[760px]">
          <thead>
            <tr>
              <Th left> </Th>
              {years.map((y) => (
                <Th key={y}>{y}</Th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shown.map((row) => (
              <tr key={row.asset + row.rule} className="border-t border-white/[0.06]">
                <RowHead>
                  {row.asset}, {NAMES[row.rule]}
                </RowHead>
                {years.map((y) => (
                  <Td key={y} className={signTone(row.yearly[y])}>
                    {pct(row.yearly[y])}
                  </Td>
                ))}
              </tr>
            ))}
          </tbody>
        </DataTable>
      </div>
    </Section>
  );
}
