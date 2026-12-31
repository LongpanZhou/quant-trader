import type { Metadata } from "next";
import { DaytradeComparison } from "@/components/daytrade-comparison";
import { DaytradeGrowth } from "@/components/daytrade-growth";
import { DaytradeOverlay } from "@/components/daytrade-overlay";
import { DaytradeSwitch } from "@/components/daytrade-switch";
import { DataTable, RowHead, Section, Td, Th, VerdictPill } from "@/components/daytrade-ui";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { withBase } from "@/lib/base-path";
import { HOLDOUT_NOT_RUN, type DayIndex } from "@/lib/daytrade";
import { loadDayIndex, loadSwitchIndex } from "@/lib/daytrade.server";
import { num, pct } from "@/lib/format";
import { longDate } from "@/lib/manifest";

export const metadata: Metadata = {
  title: "Day trading - quant-trader",
  description: "Day-trading rules around QQQ and Nasdaq-100 stocks, tested on 1-minute bars after realistic costs.",
};

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

/** The headline and its explanation, counted from the published results. */
function headline(index: DayIndex) {
  const rows = index.strategies;
  const total = rows.length;
  if (total === 0) {
    return {
      title: "No strategies published right now.",
      verdicts: "The first round of rules did not beat holding QQQ, so it has been taken down.",
      development: "New rules are being researched.",
    };
  }
  const count = (verdict: string) => rows.filter((row) => row.verdict === verdict).length;
  const pending = count(HOLDOUT_NOT_RUN);
  const survives = count("survives");
  const tested = total - pending;
  const cost = String(index.headline_cost_bps);
  const profitable = (key: string) => rows.filter((row) => (row.periods.dev?.[key]?.total ?? 0) > 0).length;
  const beatQqq = rows.filter(
    (row) => (row.periods.dev?.[cost]?.sharpe ?? 0) > (index.benchmarks.dev?.QQQ.sharpe ?? Infinity),
  ).length;

  const title =
    tested === 0
      ? "No verdicts yet."
      : `${survives === 0 ? "None" : survives} of ${tested} tested ${tested === 1 ? "strategy" : "strategies"} ${survives === 1 ? "survives" : "survive"}.`;
  const verdicts =
    tested === 0
      ? `The ${index.holdout[0].slice(0, 4)}–${index.holdout[1].slice(0, 4)} holdout has not been run, so nothing here has passed the final test.`
      : `${count("marginal")} marginal, ${count("fails")} failed${pending ? `, ${pending} still waiting for the holdout` : ""}.`;
  const development = `In development (${index.dev[0].slice(0, 4)}–${index.dev[1].slice(0, 4)}), ${profitable("0")} of ${total} made money before costs, ${profitable(
    cost,
  )} of ${total} after ${cost} bp per side, and ${beatQqq} of ${total} had a higher Sharpe ratio than holding QQQ.`;
  const beat = rows.filter((row) => row.beats_qqq.holdout).length;
  const holdout = pending
    ? ""
    : ` ${beat === 0 ? "None" : beat} beat holding QQQ in the ${index.holdout[0].slice(0, 4)}–${index.holdout[1].slice(0, 4)} holdout.`;
  return { title, verdicts: verdicts + holdout, development };
}

export default function DaytradePage() {
  const index = loadDayIndex();
  const { data } = index;
  const switches = loadSwitchIndex();
  const { rows } = switches;
  const winners = rows.filter((row) => row.beats);
  const { title, verdicts, development } = headline(index);
  const missing = Object.entries(data.missing_member_days).sort((a, b) => b[1] - a[1]);
  const headlineCost = index.headline_cost_bps;

  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="catalog" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="fade-up pt-12 sm:pt-16">
          <div className="mb-4 flex flex-wrap gap-2">
            <Pill tone="green">Day trading</Pill>
            <Pill>1-minute bars</Pill>
          </div>
          <h1 className="display max-w-4xl text-[2.6rem] font-semibold text-zinc-50 sm:text-[3.4rem]">
            Can day trading beat holding QQQ?
          </h1>
          <p className="mt-5 max-w-3xl text-[15px] leading-relaxed text-zinc-400">
            {plural(rows.length, "rule")} hold QQQ every night and change how much they own during the session. They are tested minute by minute
            from 2017 with delays, spreads, fees and halts, on data to {longDate(switches.research_end)}. Later sessions are added after each
            close. Rules that lose are listed the same way as rules that win.
          </p>
          <div className="panel mt-6 max-w-3xl p-5">
            <div className="eyebrow">Data through {longDate(switches.asOf)}</div>
            <p className="display mt-2 text-2xl font-semibold text-zinc-50 sm:text-[1.9rem]">
              {winners.length} of {rows.length} beat holding QQQ in both periods.
            </p>
            <p className="mt-3 text-[13px] leading-relaxed text-zinc-300">
              {winners.map((row) => row.name).join(", ")}. With {num(switches.variants_tried)} variants tried, some of this may be luck.
            </p>
            <p className="mt-3 text-[13px] leading-relaxed text-zinc-400">
              Rules on Nasdaq-100 stocks that hold nothing overnight: {title} {verdicts} {development}
            </p>
          </div>
          <div className="mt-5 flex flex-wrap gap-2">
            {index.strategies.length ? (
              <a
                href={withBase("/daytrade/lab/")}
                className="inline-flex items-center justify-center rounded-full bg-emerald-300 px-4 py-2 text-[11px] font-semibold text-[#07110a] transition hover:bg-emerald-200"
              >
                Rerun a strategy →
              </a>
            ) : null}
            <a
              href="#practice"
              className="inline-flex items-center justify-center rounded-full border border-white/10 px-4 py-2 text-[11px] font-semibold text-zinc-300 transition hover:border-white/20 hover:text-zinc-50"
            >
              Before you trade
            </a>
            <a
              href="#data"
              className="inline-flex items-center justify-center rounded-full border border-white/10 px-4 py-2 text-[11px] font-semibold text-zinc-300 transition hover:border-white/20 hover:text-zinc-50"
            >
              Data gaps
            </a>
          </div>
        </section>

        <DaytradeSwitch index={switches} />
        <DaytradeOverlay overlay={index.overlay} />

        {index.strategies.length ? (
          <>
            <DaytradeComparison
              index={{
                costs: index.costs,
                headline_cost_bps: index.headline_cost_bps,
                dev: index.dev,
                holdout: index.holdout,
                benchmarks: index.benchmarks,
                strategies: index.strategies.map((row) => ({ ...row, spark: [] })),
              }}
            />

            <DaytradeGrowth
              index={{
                headline_cost_bps: index.headline_cost_bps,
                main_period: index.main_period,
                dev: index.dev,
                holdout: index.holdout,
                full: index.full,
                spark_dates: index.spark_dates,
                spark_qqq: index.spark_qqq,
                strategies: index.strategies.map(({ slug, name, spark }) => ({ slug, name, spark })),
              }}
            />
          </>
        ) : null}

        <Section
          id="method"
          eyebrow="Method"
          title="How the stock rules are simulated and judged"
          note="For the rules on Nasdaq-100 stocks that hold nothing overnight. Where one-minute bars are ambiguous, the simulator takes the worse outcome."
        >
          <div className="grid gap-4 md:grid-cols-2">
            <Card title="Next-open fills">
              A decision made on the close of one minute fills at the open of the next minute, plus the cost. A signal on
              the last bar of the day is dropped.
            </Card>
            <Card title="Stop first">
              A stop fills at its price, or at the open if the bar opens beyond it. If one bar touches both the stop and
              the target, the stop is assumed to have filled first.
            </Card>
            <Card title="Nothing overnight">
              Positions add up to no more than the account, unless a strategy&apos;s page says it borrows during the day. Whatever is still open is sold or covered at the last
              bar&apos;s close. Cash earns nothing.
            </Card>
            <Card title="Development, then one holdout run">
              Rules are built on {longDate(index.dev[0])} to {longDate(index.dev[1])}. Data from {longDate(index.holdout[0])}{" "}
              to {longDate(index.holdout[1])} is held back and run once per rule, after it is frozen. An earlier round of ten rules used the same holdout, so it
              is a weaker test than fresh data. So far{" "}
              {plural(index.variants_tried, "variant")} {index.variants_tried === 1 ? "has" : "have"} been tried in total.
            </Card>
          </div>
          <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">What the verdicts mean</h3>
          <p className="mt-1 text-[12px] text-zinc-500">The tests were fixed before any strategy was run.</p>
          <dl className="mt-3 grid gap-3 text-[12px] leading-relaxed text-zinc-400">
            <Verdict verdict="survives">
              Makes money at both 2 and 5 bp per side in both periods, has a holdout Sharpe ratio of at least 0.5, and a
              deflated-Sharpe probability of at least 95% on development data (the odds that the result is more than the
              luck of trying several variants).
            </Verdict>
            <Verdict verdict="marginal">Makes money at 2 bp in both periods, but misses at least one of the other tests.</Verdict>
            <Verdict verdict="fails">Anything else.</Verdict>
            <Verdict verdict={HOLDOUT_NOT_RUN}>Only development results exist, so there is no verdict yet.</Verdict>
          </dl>
          <p className="mt-4 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
            Not modelled: finding shares to short, trading halts, the short-sale restriction, taxes, and the effect of
            our own orders on the price.
          </p>
        </Section>

        <Section
          id="data"
          eyebrow="Data"
          title={`${pct(data.member_day_coverage)} of index members are covered`}
          note={`${num(data.sessions)} sessions and ${data.symbols_with_prices} symbols with 1-minute prices from a public Hugging Face dataset (syncster-data). Membership is point in time: a stock can be traded only on days it was in the index. Coverage is the share of member-days with usable prices.`}
        >
          <div className="grid gap-5 lg:grid-cols-2">
            <DataTable label="Coverage by year">
              <thead>
                <tr>
                  <Th left>Year</Th>
                  <Th>Coverage</Th>
                  <Th left className="w-1/2">
                    <span className="sr-only">Coverage bar</span>
                  </Th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(data.coverage_by_year).map(([year, share]) => (
                  <tr key={year} className="border-t border-white/[0.06]">
                    <RowHead>{year}</RowHead>
                    <Td>{pct(share)}</Td>
                    <td className="w-1/2 px-3 py-2" aria-hidden="true">
                      <div className="h-2 rounded-full bg-white/[0.06]">
                        <div className="h-2 rounded-full bg-sky-300/70" style={{ width: pct(share) }} />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
            <div className="min-w-0">
              <h3 className="text-[14px] font-semibold text-zinc-200">
                {plural(missing.length, "member")} with no usable prices
              </h3>
              <p className="mt-2 text-[12px] leading-relaxed text-zinc-400">
                Most of them were later bought, merged or renamed. The sample therefore leans towards companies that are
                still listed (survivorship bias), and the early years are the thinnest. Rules that trade takeover news or
                collapsing stocks are the most exposed. We have not measured the size of the effect, so treat small gains,
                above all in the early years, with suspicion.
              </p>
              <ul className="mt-3 flex flex-wrap gap-1.5">
                {missing.map(([symbol, days]) => (
                  <li
                    key={symbol}
                    className="rounded-md border border-white/[0.07] bg-white/[0.02] px-2 py-1 text-[11px] text-zinc-400"
                  >
                    <span className="font-mono text-zinc-200">{symbol}</span> {num(days)}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-[11px] text-zinc-500">The number is the sessions each one spent in the index.</p>
              <h3 className="mt-5 text-[14px] font-semibold text-zinc-200">Repairs</h3>
              <p className="mt-2 text-[12px] leading-relaxed text-zinc-400">
                The free source adjusts stock splits inconsistently, sometimes within a single day, and contains bad
                prints. Prices and volume are matched to Yahoo&apos;s daily figures, and one-minute spikes that vanish at
                once are clipped. Two independent audits checked the data and the simulator before the holdout run.
              </p>
            </div>
          </div>
        </Section>
      </main>
      <SiteFooter />
    </div>
  );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
      <h3 className="text-[13px] font-semibold text-zinc-200">{title}</h3>
      <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-400">{children}</p>
    </div>
  );
}

function Verdict({ verdict, children }: { verdict: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5 sm:flex-row sm:gap-4">
      <dt className="shrink-0 sm:w-[170px]">
        <VerdictPill verdict={verdict} />
      </dt>
      <dd>{children}</dd>
    </div>
  );
}
