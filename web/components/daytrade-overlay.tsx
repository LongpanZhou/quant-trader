import { DataTable, RowHead, Section, signTone, Td, Th } from "@/components/daytrade-ui";
import { num, pct } from "@/lib/format";
import { longDate } from "@/lib/manifest";
import type { Overlay } from "@/lib/daytrade";

const NAMES: Record<string, string> = {
  QQQ: "Holding QQQ",
  "QQQ + noise": "QQQ + day-trade rule",
  TQQQ: "Holding TQQQ",
  "TQQQ + noise": "TQQQ + day-trade rule",
  core: "Nasdaq leveraged trend",
  "core + noise": "Leveraged trend + day-trade rule",
};
const RULES: Record<string, string> = {
  noise: "Noise-area momentum",
  vwap: "VWAP trend",
  orb: "5-minute opening range",
  gao: "First half hour into the last",
};

/** The one rule that helped, added to three holdings, next to the rules that did not. */
export function DaytradeOverlay({ overlay }: { overlay: Overlay }) {
  const periods = Object.keys(overlay.rows[0].periods);
  const years = Object.keys(overlay.rows[0].yearly);
  return (
    <Section
      id="overlay"
      eyebrow="Combinations"
      title="A holding, plus a day-trade rule on top"
      note={`Noise-area momentum on QQQ: buy when it leaves its usual range for the time of day upwards, sell short when downwards, flat by the close. ${longDate(overlay.start)} to ${longDate(overlay.end)}. Costs per trade: half a one-cent spread, the same again for slippage, and the SEC and FINRA fees on sales.`}
    >
      <DataTable label="Holdings with and without the day-trade rule" minWidth="min-w-[760px]">
        <thead>
          <tr>
            <Th left> </Th>
            {periods.map((p) => [
              <Th key={`${p}c`}>{p} CAGR</Th>,
              <Th key={`${p}s`}>Sharpe</Th>,
              <Th key={`${p}d`}>Max DD</Th>,
            ])}
            <Th>Beats in both</Th>
          </tr>
        </thead>
        <tbody>
          {overlay.rows.map((row) => (
            <tr key={row.name} className={`border-t border-white/[0.06] ${row.beats.length ? "bg-emerald-300/[0.05]" : ""}`}>
              <RowHead>{NAMES[row.name] ?? row.name}</RowHead>
              {periods.map((p) => [
                <Td key={`${p}c`} className={signTone(row.periods[p].cagr)}>
                  {pct(row.periods[p].cagr)}
                </Td>,
                <Td key={`${p}s`}>{num(row.periods[p].sharpe, 2)}</Td>,
                <Td key={`${p}d`}>{pct(-row.periods[p].max_dd)}</Td>,
              ])}
              <Td>{row.beats.join(", ") || "—"}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
      <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
        &quot;Beats&quot; means a higher return and Sharpe ratio with no deeper drawdown, in both periods. This is a lead, not
        proof: the later period had already been used to test this rule, and without its ten best days the rule made nothing in
        2024–2026. This older table uses a
        simpler cost model than the day-trading page. It borrows during the day, and TQQQ with the rule at full size is at or beyond what brokers usually lend.
      </p>
      <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Year by year</h3>
      <div className="mt-3">
        <DataTable label="Returns by year" minWidth="min-w-[760px]">
          <thead>
            <tr>
              <Th left> </Th>
              {years.map((y) => (
                <Th key={y}>{y}</Th>
              ))}
            </tr>
          </thead>
          <tbody>
            {overlay.rows.map((row) => (
              <tr key={row.name} className="border-t border-white/[0.06]">
                <RowHead>{NAMES[row.name] ?? row.name}</RowHead>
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
      <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Rules tried for the day-trade part, 2016–2023</h3>
      <div className="mt-3">
        <DataTable label="Day-trade rules alone" minWidth="min-w-[640px]">
          <thead>
            <tr>
              <Th left>Rule on QQQ, alone</Th>
              <Th>CAGR</Th>
              <Th>Sharpe</Th>
              <Th>Max DD</Th>
              <Th>CAGR, double costs</Th>
              <Th>Fills a day</Th>
              <Th>Used</Th>
            </tr>
          </thead>
          <tbody>
            {overlay.rules.map((r) => (
              <tr key={r.rule} className="border-t border-white/[0.06]">
                <RowHead>{RULES[r.rule] ?? r.rule}</RowHead>
                <Td className={signTone(r.cagr)}>{pct(r.cagr)}</Td>
                <Td>{num(r.sharpe, 2)}</Td>
                <Td>{pct(-r.max_dd)}</Td>
                <Td className={signTone(r.double_cost_cagr)}>{pct(r.double_cost_cagr)}</Td>
                <Td>{num(r.sides_a_day, 1)}</Td>
                <Td>{r.passed ? "yes" : "no"}</Td>
              </tr>
            ))}
          </tbody>
        </DataTable>
      </div>
      <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
        A later round looked for a second, different rule. Following big moves into the close, buying after a 3% fall, and
        trading against the month&apos;s move at month end all passed on 2016–2023, then were run once on 2024–2026. The first two
        lost money. The month-end rule raised QQQ&apos;s return and Sharpe ratio but deepened its drawdown, so it also missed. The
        noise-area rule on eight other markets failed on 2016–2023.
      </p>
    </Section>
  );
}
