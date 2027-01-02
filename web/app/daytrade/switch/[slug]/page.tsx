import type { Metadata } from "next";
import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { DaytradeSwitchExplorer } from "@/components/daytrade-switch-explorer";
import { DataTable, RowHead, Section, signTone, Td, Th } from "@/components/daytrade-ui";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill, StatCard } from "@/components/ui";
import { withBase } from "@/lib/base-path";
import type { SwitchPeriod } from "@/lib/daytrade";
import { dayScreen } from "@/lib/daytrade-screen";
import { loadSwitchIndex } from "@/lib/daytrade.server";
import { num, pct } from "@/lib/format";
import { longDate } from "@/lib/manifest";

export const dynamicParams = false;

export function generateStaticParams() {
  return loadSwitchIndex().rows.map(({ slug }) => ({ slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const row = loadSwitchIndex().rows.find((r) => r.slug === slug);
  return row ? { title: `${row.name} - day trading - quant-trader`, description: row.tagline } : { title: "System not found" };
}

const TESTS: { key: "qqq" | "main" | "10k" | "1m" | "same_exposure" | "flat2" | "flat3" | "strict2x" | "worst_seed"; label: string }[] = [
  { key: "qqq", label: "Holding QQQ" },
  { key: "main", label: "System, $100,000 account" },
  { key: "10k", label: "System, $10,000 account" },
  { key: "1m", label: "System, $1 million account" },
  { key: "strict2x", label: "System, broker lends only up to 2x" },
  { key: "worst_seed", label: "System, worst of 10 draws of delayed and lost orders" },
  { key: "flat2", label: "System, flat 2 bp per side" },
  { key: "flat3", label: "System, flat 3 bp per side" },
  { key: "same_exposure", label: "Holding the same average amount of QQQ, no timing" },
];

const CHECKS: { label: string; value: (p: SwitchPeriod) => string }[] = [
  { label: "After tax: system, 37% a year", value: (p) => pct(p.after_tax) },
  { label: "After tax: QQQ, sold once at 20%", value: (p) => pct(p.qqq_after_tax) },
  { label: "Added return without its ten best days, sum", value: (p) => pct(p.without_best_10) },
  { label: "Chance that the Sharpe is no better than QQQ's", value: (p) => pct(p.chance) },
  { label: "Chance that the best of all rules shown looks this good by luck", value: (p) => pct(p.luck) },
  { label: "t-statistic of the added return", value: (p) => num(p.t_added, 2) },
  { label: "Average amount held during the session", value: (p) => `${num(p.exposure, 2)}x` },
];

function Step({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  return (
    <div className="border-t border-white/[0.06] py-4 first:border-t-0 first:pt-0 last:pb-0">
      <h3 className="text-[14px] font-semibold text-zinc-100">
        {n}. {title}
      </h3>
      <div className="mt-2 max-w-4xl text-[13px] leading-relaxed text-zinc-300">{children}</div>
    </div>
  );
}

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const index = loadSwitchIndex();
  const row = index.rows.find((r) => r.slug === slug);
  if (!row) notFound();
  const periods = Object.entries(row.periods);
  const [name, latest] = periods[periods.length - 1];
  const papers = row.sources.filter((s) => s.url).length;

  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="strategy" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="pt-10 sm:pt-12">
          <a href={withBase("/daytrade/")} className="text-[12px] text-zinc-400 transition hover:text-zinc-100">
            ← Day trading
          </a>
          <div className="mt-4 flex flex-wrap gap-2">
            <Pill tone={row.beats ? "green" : "red"}>{row.beats ? "Beat QQQ in both periods" : "Did not beat QQQ"}</Pill>
            <Pill>{dayScreen(row.slug)?.archived ? "Archived" : "Under observation"}</Pill>
            <Pill>Session switch</Pill>
            <Pill>
              {papers} linked {papers === 1 ? "paper" : "papers"}
            </Pill>
          </div>
          <h1 className="display mt-4 max-w-4xl text-[2.2rem] font-semibold text-zinc-50 sm:text-[3rem]">{row.name}</h1>
          <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-zinc-400">{row.tagline}</p>
          <a
            href={withBase(`/daytrade/lab/?slug=${row.slug}`)}
            className="mt-4 inline-block text-[12px] text-zinc-400 underline decoration-white/20 underline-offset-4 transition hover:text-zinc-100"
          >
            Rerun with other dates and costs →
          </a>
        </section>

        <section className="mt-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <StatCard
            label="CAGR"
            value={pct(latest.main.cagr)}
            sub={`${name}, QQQ ${pct(latest.qqq.cagr)}`}
            tone={latest.main.cagr > 0 ? "green" : "red"}
          />
          <StatCard label="Sharpe" value={num(latest.main.sharpe, 2)} sub={`QQQ ${num(latest.qqq.sharpe, 2)}`} />
          <StatCard label="Max drawdown" value={pct(-latest.main.max_dd)} sub={`QQQ ${pct(-latest.qqq.max_dd)}`} />
          <StatCard label="Traded per day" value={`${num(row.sides_a_day, 1)}x`} sub="of the account, on average" />
        </section>

        <Section eyebrow="Caveat" title="Read this before the numbers">
          <p className="mb-3 max-w-4xl text-[13px] leading-relaxed text-zinc-200">
            {dayScreen(row.slug)?.archived ? "Archived. " : ""}
            {dayScreen(row.slug)?.reason}
          </p>
          <p className="max-w-4xl text-[13px] leading-relaxed text-zinc-200">{row.caveat}</p>
        </Section>

        <Section
          eyebrow="New data"
          title="Since the research ended"
          note={`The rules were fixed on data up to ${longDate(index.research_end)}. Later sessions are added after each close with the same rules and costs. These are simulated trades, not real fills.`}
        >
          {row.live && row.last ? (
            <>
              <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <StatCard
                  label="Since research ended"
                  value={pct(row.live.strategy.total)}
                  sub={`QQQ ${pct(row.live.qqq.total)}`}
                  tone={row.live.strategy.total > 0 ? "green" : "red"}
                />
                <StatCard label="Max drawdown" value={pct(-row.live.strategy.max_dd)} sub={`QQQ ${pct(-row.live.qqq.max_dd)}`} />
                <StatCard
                  label="Ahead of QQQ"
                  value={`${row.live.better_days} days`}
                  sub={`of ${row.live.traded_days} with a trade, ${row.live.sessions} sessions`}
                />
                <StatCard label={longDate(row.last.date)} value={pct(row.last.strategy, 2)} sub={`QQQ ${pct(row.last.qqq, 2)}`} />
              </div>
              <p className="mt-4 text-[13px] leading-relaxed text-zinc-300">
                {longDate(row.last.date)}, New York time: {row.last.did}.
              </p>
            </>
          ) : (
            <p className="text-[13px] leading-relaxed text-zinc-300">No newer sessions have been added yet.</p>
          )}
        </Section>

        <DaytradeSwitchExplorer curve={row.curve} researchEnd={index.research_end} />

        <Section eyebrow="Research brief" title="The idea, the mechanism and the evidence">
          <Step n={1} title="Where the idea came from">
            {row.origin}
          </Step>
          <Step n={2} title="How it works, step by step">
            <ol className="list-decimal space-y-1 pl-5">
              {row.rules.map((rule) => (
                <li key={rule}>{rule}</li>
              ))}
            </ol>
          </Step>
          <Step n={3} title="Why it could work">
            {row.why}
          </Step>
          <Step n={4} title="What would prove it wrong">
            <ul className="list-disc space-y-1 pl-5">
              {row.falsify.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </Step>
        </Section>

        <Section
          eyebrow="Reality checks"
          title="Does it survive real trading?"
          note="The main result assumes the order arrives 10 seconds late, takes at most 5% of the volume and moves the price by the square-root law. The spread widens when prices jump, nothing fills while trading is halted, stock is capped at 4x the account, 1 order in 50 is a minute late and 1 in 200 is lost. Fees are included."
        >
          <DataTable label="Results under different assumptions" minWidth="min-w-[720px]">
            <thead>
              <tr>
                <Th left> </Th>
                {periods.map(([p]) => [
                  <Th key={`${p}c`}>{p} CAGR</Th>,
                  <Th key={`${p}s`}>Sharpe</Th>,
                  <Th key={`${p}d`}>Max DD</Th>,
                ])}
              </tr>
            </thead>
            <tbody>
              {TESTS.map(({ key, label }) => (
                <tr key={key} className="border-t border-white/[0.06]">
                  <RowHead>{label}</RowHead>
                  {periods.map(([p, x]) => [
                    <Td key={`${p}c`} className={signTone(x[key].cagr)}>
                      {pct(x[key].cagr)}
                    </Td>,
                    <Td key={`${p}s`}>{num(x[key].sharpe, 2)}</Td>,
                    <Td key={`${p}d`}>{pct(-x[key].max_dd)}</Td>,
                  ])}
                </tr>
              ))}
            </tbody>
          </DataTable>
          <div className="mt-4">
            <DataTable label="Further checks" minWidth="min-w-[520px]">
              <thead>
                <tr>
                  <Th left> </Th>
                  {periods.map(([p]) => (
                    <Th key={p}>{p}</Th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {CHECKS.map(({ label, value }) => (
                  <tr key={label} className="border-t border-white/[0.06]">
                    <RowHead>{label}</RowHead>
                    {periods.map(([p, x]) => (
                      <Td key={p}>{value(x)}</Td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>
          <p className="mt-3 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
            The luck figure corrects for the {index.rows.length} rules shown, not for all {num(index.variants_tried)} variants tried in this project, so the real one is higher. The
            rules were picked on 2016–2023, which flatters the first period. These tables stop at {longDate(index.research_end)}.{" "}
            <a href={withBase("/daytrade/method#formulas")} className="text-sky-300 hover:text-sky-200">Formulas and sources</a>.
          </p>
        </Section>

        <Section eyebrow="Year by year" title="Return of each year" note={`${index.asOf.slice(0, 4)} runs to ${longDate(index.asOf)}.`}>
          <DataTable label="Returns by year" minWidth="min-w-[760px]">
            <thead>
              <tr>
                <Th left> </Th>
                {Object.keys(row.yearly).map((y) => (
                  <Th key={y}>{y}</Th>
                ))}
              </tr>
            </thead>
            <tbody>
              {["System", "QQQ"].map((label, i) => (
                <tr key={label} className="border-t border-white/[0.06]">
                  <RowHead>{label}</RowHead>
                  {Object.entries(row.yearly).map(([y, v]) => (
                    <Td key={y} className={signTone(v[i])}>
                      {pct(v[i])}
                    </Td>
                  ))}
                </tr>
              ))}
            </tbody>
          </DataTable>
        </Section>

        <Section
          eyebrow="Provenance"
          title="Papers and sources"
          note="A paper that supports a part of the rule does not prove this exact system. An own test means the choice came from this project."
        >
          <ul>
            {row.sources.map((s) => (
              <li key={s.title + s.claim} className="border-t border-white/[0.06] py-3 first:border-t-0 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Pill>{s.role}</Pill>
                  {s.url ? (
                    <a href={s.url} target="_blank" rel="noreferrer" className="text-[13px] text-zinc-100 underline decoration-white/20 underline-offset-4">
                      {s.title}
                    </a>
                  ) : null}
                </div>
                <p className="mt-2 max-w-4xl text-[13px] leading-relaxed text-zinc-300">{s.claim}.</p>
                <p className="mt-1 max-w-4xl text-[12px] leading-relaxed text-zinc-400">{s.limit}</p>
              </li>
            ))}
          </ul>
        </Section>
      </main>
      <SiteFooter />
    </div>
  );
}
