import { DataTable, RowHead, Section, signTone, Td, Th } from "@/components/daytrade-ui";
import { withBase } from "@/lib/base-path";
import { num, pct } from "@/lib/format";
import { longDate } from "@/lib/manifest";
import { rangeStart, SWITCH_RANGES, type SwitchIndex } from "@/lib/daytrade";
import { DaytradeSwitchGrowth } from "./daytrade-switch-growth";

/** Rules that decide how much QQQ to own during the session, around holding it every night. */
export function DaytradeSwitch({ index }: { index: SwitchIndex }) {
  const { rows } = index;
  const periods = Object.keys(rows[0].periods);
  const held = rows[0].periods;
  const finalPeriod = periods[periods.length - 1];
  const { dates, qqq } = rows[0].curve;
  // Daily points for the last year, one in five before that: enough for the chart and a much smaller page.
  // The first point of each range stays, so its totals match the strategy's own page.
  const starts = new Set(SWITCH_RANGES.map((range) => rangeStart(dates, range, index.research_end)));
  const keep = dates.flatMap((_, i) => (i >= dates.length - 270 || i % 5 === 0 || starts.has(i) ? [i] : []));
  const live = rows[0].live;
  return (
    <>
    <Section
      id="switch"
      eyebrow="Strategies"
      title={`${rows.filter((r) => r.beats).length} of ${rows.length} day-trade rules beat holding QQQ in both periods`}
      note={`Each one holds QQQ every night and moves between nothing and double during the session. Settings were chosen on 2016–2023; 2024–2026 was run afterwards. Results are for a $${num(index.account)} account and include spread, slippage, SEC and FINRA fees, a spread that widens when prices jump, trading halts, late and lost orders, and the price impact of the order. Dividends and taxes are not in this table.`}
    >
      <DataTable label="Session switches against holding QQQ" minWidth="min-w-[900px]">
        <thead>
          <tr>
            <Th left> </Th>
            <Th>Beats QQQ</Th>
            {periods.map((p) => [
              <Th key={`${p}c`}>{p} CAGR</Th>,
              <Th key={`${p}s`}>Sharpe</Th>,
              <Th key={`${p}d`}>Max DD</Th>,
            ])}
            <Th>Luck, {finalPeriod}</Th>
          </tr>
        </thead>
        <tbody>
          <tr className="border-t border-white/[0.06]">
            <RowHead>Holding QQQ</RowHead>
            <Td> </Td>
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
              <Td className={row.beats ? "text-emerald-200" : "text-zinc-400"}>{row.beats ? "yes" : "no"}</Td>
              {periods.map((p) => [
                <Td key={`${p}c`} className={signTone(row.periods[p].main.cagr)}>
                  {pct(row.periods[p].main.cagr)}
                </Td>,
                <Td key={`${p}s`}>{num(row.periods[p].main.sharpe, 2)}</Td>,
                <Td key={`${p}d`}>{pct(-row.periods[p].main.max_dd)}</Td>,
              ])}
              <Td>{pct(row.periods[finalPeriod].luck)}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
      <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
        &quot;Beats&quot; means a higher return and Sharpe ratio with no deeper drawdown. &quot;Luck&quot; is the chance that the best of {rows.length} worthless rules would add this much; under 5% is a good sign. {num(index.variants_tried)} variants have been
        tried in this project, so some of these leads may be luck. Doubling needs a margin account. Around TQQQ, without borrowing, only opening volume
        and its mix with noise area beat holding TQQQ in both periods. The mix was put together after its parts were known. None has traded live.
      </p>
    </Section>

    <DaytradeSwitchGrowth
      dates={keep.map((i) => dates[i])}
      qqq={keep.map((i) => qqq[i])}
      strategies={rows.map(({ slug, name, curve }) => ({ slug, name, equity: keep.map((i) => curve.equity[i]) }))}
      researchEnd={index.research_end}
    />

    <Section
      id="new-data"
      eyebrow="New data"
      title={live ? `${live.sessions} sessions since the research ended` : "Since the research ended"}
      note={`The rules were fixed on data up to ${longDate(index.research_end)}. Later sessions are added after each close with the same rules and costs, so the research could not have been fitted to them. Simulated trades, not real fills.`}
    >
      {live ? (
        <DataTable label="Results since the research ended" minWidth="min-w-[820px]">
          <thead>
            <tr>
              <Th left> </Th>
              <Th>Total</Th>
              <Th>Max DD</Th>
              <Th>{longDate(index.asOf)}</Th>
              <Th left>What it did that day (New York time)</Th>
            </tr>
          </thead>
          <tbody>
            <tr className="border-t border-white/[0.06]">
              <RowHead>Holding QQQ</RowHead>
              <Td className={signTone(live.qqq.total)}>{pct(live.qqq.total)}</Td>
              <Td>{pct(-live.qqq.max_dd)}</Td>
              <Td className={signTone(rows[0].last!.qqq)}>{pct(rows[0].last!.qqq, 2)}</Td>
              <Td> </Td>
            </tr>
            {rows.map((row) => (
              <tr key={row.slug} className="border-t border-white/[0.06]">
                <RowHead>{row.name}</RowHead>
                <Td className={signTone(row.live!.strategy.total)}>{pct(row.live!.strategy.total)}</Td>
                <Td>{pct(-row.live!.strategy.max_dd)}</Td>
                <Td className={signTone(row.last!.strategy)}>{pct(row.last!.strategy, 2)}</Td>
                <td className="px-3 py-2 text-[12px] text-zinc-300">{row.last!.did}</td>
              </tr>
            ))}
          </tbody>
        </DataTable>
      ) : (
        <p className="text-[13px] leading-relaxed text-zinc-300">No newer sessions have been added yet.</p>
      )}
    </Section>

    <Section
      id="practice"
      eyebrow="In practice"
      title="Before you trade one"
      note="How the results above were simulated, and what the simulation cannot know."
    >
      <ul className="max-w-4xl list-disc space-y-2 pl-5 text-[13px] leading-relaxed text-zinc-300">
        <li>
          <strong className="font-semibold text-zinc-100">Orders.</strong> A rule decides on a finished minute. The order arrives 10 seconds later, takes at
          most 5% of the traded volume, pays half the spread plus slippage, and moves the price. Nothing fills during a trading halt.
        </li>
        <li>
          <strong className="font-semibold text-zinc-100">Borrowing.</strong> Going to 2x needs a margin account. In the US, FINRA dropped the $25,000
          minimum for frequent day traders on June 4, 2026 (
          <a
            href="https://www.finra.org/sites/default/files/2026-04/Regulatory-Notice-26-10.pdf"
            target="_blank"
            rel="noreferrer"
            className="underline decoration-white/20 underline-offset-4"
          >
            Notice 26-10
          </a>
          ), but brokers may keep the old rule until October 20, 2027 and can set stricter limits. Other countries have their own rules.
        </li>
        <li>
          <strong className="font-semibold text-zinc-100">Being on time.</strong> The position must be back to 1x before the close. Missing that leaves
          double exposure, or none, overnight. An occasional miss changes the average little, but one bad night in March 2020 would have cost opening
          volume 7% more than holding QQQ. During the day speed matters less: with every signal acted on up to 30 minutes late, opening volume,
          noise area and their half-and-half mix still beat QQQ in both periods.
        </li>
        <li>
          <strong className="font-semibold text-zinc-100">Taxes.</strong> Most gains are short-term. Each strategy&apos;s page shows a simple after-tax result.
        </li>
        <li>
          <strong className="font-semibold text-zinc-100">Not known.</strong> The real spread at each past trade, and how often a broker rejects orders.
        </li>
      </ul>
    </Section>
    </>
  );
}
