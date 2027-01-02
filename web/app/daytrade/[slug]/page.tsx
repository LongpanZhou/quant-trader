import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DaytradeCurve } from "@/components/daytrade-curve";
import { DaytradePeriods } from "@/components/daytrade-periods";
import { DataTable, RowHead, Section, signTone, Td, Th, VerdictPill } from "@/components/daytrade-ui";
import { Markdown } from "@/components/markdown";
import { CodePanel } from "@/components/research-detail";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill, StatCard } from "@/components/ui";
import { YearlyChart } from "@/components/yearly-chart";
import { withBase } from "@/lib/base-path";
import { paramLabel, PERIOD_IDS, PERIOD_LABEL, type DayDetail, type Slice } from "@/lib/daytrade";
import { dayArchived } from "@/lib/daytrade-screen";
import { loadDayDetail, loadDayIndex } from "@/lib/daytrade.server";
import { num, pct } from "@/lib/format";
import type { YearRow } from "@/lib/types";

export const dynamicParams = false;

export function generateStaticParams() {
  const slugs = loadDayIndex().strategies.map(({ slug }) => ({ slug }));
  // The static export refuses an empty list; an unknown slug renders the 404 page.
  return slugs.length ? slugs : [{ slug: "none" }];
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const detail = loadDayDetail(slug);
  if (!detail) return { title: "System not found" };
  return { title: `${detail.meta.name} - day trading - quant-trader`, description: detail.meta.tagline };
}

const bp = (value: number | null | undefined, digits = 2) => (value == null ? "—" : `${num(value, digits)} bp`);

/** The verdict rules from research/daytrade/evaluate.py, with this strategy's numbers. `met` is null before the holdout run. */
function criteria(detail: DayDetail) {
  const dev = detail.periods.dev?.costs;
  const holdout = detail.periods.holdout?.costs;
  const profit = (label: string, stats?: { total: number }) => ({
    label,
    value: stats ? pct(stats.total) : "not run",
    met: stats ? stats.total > 0 : null,
  });
  return [
    profit("Development profit at 2 bp", dev?.["2"]),
    profit("Development profit at 5 bp", dev?.["5"]),
    profit("Holdout profit at 2 bp", holdout?.["2"]),
    profit("Holdout profit at 5 bp", holdout?.["5"]),
    {
      label: "Holdout Sharpe of at least 0.5 at 2 bp",
      value: holdout ? num(holdout["2"].sharpe, 2) : "not run",
      met: holdout ? holdout["2"].sharpe >= 0.5 : null,
    },
    {
      label: "Deflated-Sharpe probability of at least 95%",
      value: pct(detail.tests.deflated_sharpe),
      met: detail.tests.deflated_sharpe >= 0.95,
    },
  ];
}

/** Did it beat holding QQQ? The holdout decides; the full record contains the years the rule was built on. */
function versusQqq(detail: DayDetail): string {
  const line = (id: "dev" | "holdout", label: string) => {
    const own = detail.periods[id]?.costs[String(detail.headline_cost_bps)];
    const qqq = detail.benchmarks[id]?.QQQ;
    if (!own || !qqq) return "";
    return `${label} it ${detail.beats_qqq[id] ? "beat" : "did not beat"} holding QQQ: ${pct(own.cagr)} a year against ${pct(qqq.cagr)}, Sharpe ${num(own.sharpe, 2)} against ${num(qqq.sharpe, 2)}, worst drop ${pct(own.max_dd)} against ${pct(qqq.max_dd)}.`;
  };
  const leverage = detail.max_gross > 1 ? ` It borrows during the day: positions reach ${num(detail.max_gross, 2)}x the account.` : "";
  return `${line("holdout", "In the holdout")} ${line("dev", "In development")}${leverage}`.trim();
}

/** Calendar-year returns next to QQQ's, which are read off the daily curve. */
function yearRows(detail: DayDetail): YearRow[] {
  const { dates, qqq } = detail.curve;
  let base = 1;
  return detail.yearly.map((row) => {
    const days = dates.filter((date) => date.startsWith(String(row.year)));
    const close = qqq[dates.lastIndexOf(days[days.length - 1])];
    const bench = close / base - 1;
    base = close;
    return { year: row.year, strategy: row.ret, qqq: bench, diff: row.ret - bench, days: days.length };
  });
}

const PLACEBO: Record<string, string> = {
  random_side: "Same stocks, times and sizes, but a coin flip decides long or short.",
  random_stock: "Same times and sizes, but in a randomly chosen index member.",
};

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const detail = loadDayDetail(slug);
  if (!detail) notFound();
  const { costs } = loadDayIndex();
  const { meta, tests, breakdown } = detail;
  const cost = String(detail.headline_cost_bps);
  const mainId = detail.periods.full ? "full" : "dev";
  const main = detail.periods[mainId]!;
  const stats = main.costs[cost];
  const devGross = detail.periods.dev?.costs[cost].avg_gross_bp;
  const span = `${main.start.slice(0, 4)}–${main.end.slice(0, 4)}, ${detail.headline_cost_bps} bp`;
  const qqq = detail.benchmarks[mainId]?.QQQ;
  const years = yearRows(detail);
  const periods = PERIOD_IDS.filter((id) => detail.periods[id]);
  const scope = `${PERIOD_LABEL[mainId]} period, ${detail.headline_cost_bps} bp per side.`;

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
            <VerdictPill verdict={detail.verdict} />
            {dayArchived(detail.slug) ? <Pill>Archived</Pill> : null}
            <Pill>{meta.family}</Pill>
          </div>
          <h1 className="display mt-4 max-w-4xl text-[2.2rem] font-semibold text-zinc-50 sm:text-[3rem]">{meta.name}</h1>
          <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-zinc-400">{meta.tagline}</p>
          <a
            href={withBase(`/daytrade/lab/?slug=${detail.slug}`)}
            className="mt-5 inline-flex items-center justify-center rounded-full bg-emerald-300 px-4 py-2 text-[11px] font-semibold text-[#07110a] transition hover:bg-emerald-200"
          >
            Rerun with other settings →
          </a>
        </section>

        <section className="mt-8 grid grid-cols-2 gap-3 lg:grid-cols-5">
          <StatCard label="CAGR" value={pct(stats.cagr)} sub={span} tone={stats.cagr > 0 ? "green" : "red"} />
          <StatCard label="Sharpe" value={num(stats.sharpe, 2)} sub={qqq ? `QQQ ${num(qqq.sharpe, 2)}` : undefined} />
          <StatCard
            label="Max drawdown"
            value={pct(-stats.max_dd)}
            sub={qqq ? `QQQ ${pct(-qqq.max_dd)}` : undefined}
          />
          <StatCard label="Breakeven cost" value={bp(tests.breakeven_cost_bps)} sub="per side, development" />
          <StatCard label="Trades" value={num(stats.trades)} sub={`on ${num(stats.days_traded)} of ${num(stats.days)} days`} />
        </section>

        <Section
          eyebrow="Verdict"
          title={
            detail.periods.holdout
              ? "How the verdict was reached"
              : "No verdict yet: the holdout has not been run"
          }
          note="Survives needs all six. Marginal needs a profit at 2 bp in both periods. Anything else fails."
        >
          <p className="mb-4 max-w-4xl text-[13px] leading-relaxed text-zinc-200">
            {versusQqq(detail)}
          </p>
          <ul className="grid gap-2 md:grid-cols-2">
            {criteria(detail).map((item) => (
              <li
                key={item.label}
                className="flex items-center justify-between gap-3 rounded-lg border border-white/[0.06] bg-white/[0.015] px-3 py-2 text-[12px]"
              >
                <span className="text-zinc-300">{item.label}</span>
                <span className="tabular shrink-0 text-right">
                  <span className="text-zinc-400">{item.value}</span>
                  {item.met == null ? null : (
                    <span className={`ml-2 font-medium ${item.met ? "text-emerald-200" : "text-rose-200"}`}>
                      {item.met ? "✓ met" : "✕ missed"}
                    </span>
                  )}
                </span>
              </li>
            ))}
          </ul>
        </Section>

        <Section eyebrow="Rule" title="The idea and the exact rules">
          <p className="max-w-4xl text-[14px] leading-relaxed text-zinc-300">{meta.hypothesis}</p>
          <div className="mt-5 grid gap-6 lg:grid-cols-[1.5fr_1fr]">
            <ol className="list-decimal space-y-2 pl-5 text-[12.5px] leading-relaxed text-zinc-400">
              {meta.rules.map((rule) => (
                <li key={rule} className="pl-1">
                  {rule}
                </li>
              ))}
            </ol>
            <div className="min-w-0 space-y-5">
              <div>
                <h3 className="text-[13px] font-semibold text-zinc-200">Parameters</h3>
                <dl className="mt-2 text-[12px]">
                  {Object.entries(detail.params).map(([key, value]) => (
                    <div key={key} className="flex justify-between gap-3 border-t border-white/[0.06] py-1.5">
                      <dt className="text-zinc-400">{paramLabel(key)}</dt>
                      <dd className="tabular text-zinc-200">{value}</dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-2 text-[11px] text-zinc-500">
                  {detail.variants_tried === 1 ? "1 variant was" : `${detail.variants_tried} variants were`} tried on
                  development data.
                </p>
              </div>
              <div>
                <h3 className="text-[13px] font-semibold text-zinc-200">Sources</h3>
                {meta.sources.length ? (
                  <ul className="mt-2 space-y-2 text-[12px] leading-relaxed text-zinc-400">
                    {meta.sources.map((source) => (
                      <li key={source.title}>
                        {source.url ? (
                          <a
                            href={source.url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-emerald-200 underline decoration-emerald-200/30 underline-offset-2 transition hover:decoration-emerald-200"
                          >
                            {source.title} ↗
                          </a>
                        ) : (
                          source.title
                        )}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-[12px] text-zinc-400">No published source.</p>
                )}
              </div>
            </div>
          </div>
        </Section>

        <DaytradePeriods
          detail={{
            headline_cost_bps: detail.headline_cost_bps,
            periods: detail.periods,
            benchmarks: detail.benchmarks,
          }}
          costs={costs}
        />

        <section className="panel mt-6 min-w-0 p-4 sm:p-5">
          <DaytradeCurve {...detail.curve} holdoutStart={detail.periods.holdout?.start} />
        </section>

        <section className="panel mt-6 grid min-w-0 gap-6 p-4 sm:p-5 lg:grid-cols-[1.2fr_1fr]">
          <YearlyChart yearly={years} benchmark="QQQ" />
          <DataTable label="Yearly returns">
            <thead>
              <tr>
                <Th left>Year</Th>
                <Th>System</Th>
                <Th>QQQ</Th>
                <Th>Sharpe</Th>
                <Th>Daily DD</Th>
              </tr>
            </thead>
            <tbody>
              {detail.yearly.map((row, i) => (
                <tr key={row.year} className="border-t border-white/[0.06]">
                  <RowHead>{row.year}</RowHead>
                  <Td className={signTone(row.ret)}>{pct(row.ret)}</Td>
                  <Td>{pct(years[i].qqq)}</Td>
                  <Td>{num(row.sharpe, 2)}</Td>
                  <Td>{pct(-row.max_dd)}</Td>
                </tr>
              ))}
            </tbody>
          </DataTable>
        </section>

        <Section
          eyebrow="Costs"
          title="How much trading cost the rule can carry"
          note={`The average development trade breaks even at ${bp(tests.breakeven_cost_bps)} per side. Each trade pays the cost twice, once to open and once to close.`}
        >
          <DataTable label="Cost sensitivity" minWidth={periods.length > 1 ? "min-w-[820px]" : "min-w-[420px]"}>
            <thead>
              <tr>
                <Th left rowSpan={2}>
                  Cost per side
                </Th>
                {periods.map((id) => (
                  <Th key={id} colSpan={3} scope="colgroup" className="border-l border-white/[0.06]">
                    {PERIOD_LABEL[id]}
                  </Th>
                ))}
              </tr>
              <tr>
                {periods.map((id) => (
                  <CostHeads key={id} />
                ))}
              </tr>
            </thead>
            <tbody>
              {costs.map((c) => (
                <tr key={c} className="border-t border-white/[0.06]">
                  <RowHead>
                    {c} bp{c === detail.headline_cost_bps ? <span className="text-zinc-500"> (headline)</span> : null}
                  </RowHead>
                  {periods.map((id) => {
                    const s = detail.periods[id]!.costs[String(c)];
                    return (
                      <CostCells key={id} cagr={s.cagr} sharpe={s.sharpe} net={s.avg_net_bp} />
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </DataTable>
        </Section>

        <Section
          eyebrow="Breakdown"
          title="Where the result comes from"
          note={`${scope} Contribution adds up each trade's net return times its share of the account, without compounding.`}
        >
          {breakdown.exit ? (
            <>
              <div className="grid gap-5 lg:grid-cols-2">
                <Slices title="Entry time (New York, half hours)" head="From" rows={breakdown.entry_time} />
                <div className="min-w-0 space-y-5">
                  <Slices title="Long or short" head="Side" rows={breakdown.side} />
                  <Slices title="How trades ended" head="Exit" rows={breakdown.exit} />
                </div>
                <Slices title="Best symbols" head="Symbol" rows={breakdown.best_symbols} />
                <Slices title="Worst symbols" head="Symbol" rows={breakdown.worst_symbols} />
              </div>
              <p className="mt-4 text-[12px] leading-relaxed text-zinc-400">
                {num(breakdown.symbols_traded ?? 0)} symbols were traded. Without its 10 best days the total return would
                be {pct(breakdown.ret_without_best_10_days)} instead of {pct(stats.total)}.
              </p>
            </>
          ) : (
            <p className="text-[12px] text-zinc-400">This system never traded.</p>
          )}
        </Section>

        <Section
          eyebrow="Robustness"
          title="Is it more than luck?"
          note={`Development data only, ${detail.headline_cost_bps} bp per side.`}
        >
          <div className="grid gap-3 md:grid-cols-3">
            <Test title="Bootstrap p-value" value={num(tests.bootstrap_p, 3)}>
              If the rule had no edge, luck alone would produce a result at least this good about {pct(tests.bootstrap_p)}{" "}
              of the time; small is good.
            </Test>
            <Test title="Deflated Sharpe" value={pct(tests.deflated_sharpe)}>
              The probability that the true Sharpe ratio is above{" "}
              {detail.trials_deflated === 1
                ? "zero (only one variant was tried, so there is no luck of the draw to deduct)"
                : `what the best of ${num(detail.trials_deflated)} skill-less variants would show by luck`}
              ; 95% is the bar.
            </Test>
            <Test title="Correlation with QQQ" value={num(tests.corr_qqq, 3)}>
              How closely daily returns follow the index: 0 means unrelated, 1 means the same moves.
            </Test>
          </div>

          <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Placebo: the same trades without the signal</h3>
          <p className="mt-1 max-w-4xl text-[12px] leading-relaxed text-zinc-500">
            Average profit per trade before costs. If random versions do about as well as the rule, the signal adds
            nothing; a gap under two spreads can easily be chance.
          </p>
          <div className="mt-3">
            <DataTable label="Placebo tests" minWidth="min-w-[480px]">
              <thead>
                <tr>
                  <Th left>Version</Th>
                  <Th>Gross per trade</Th>
                  <Th>Spread (1 s.d.)</Th>
                  <Th>Draws</Th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-t border-white/[0.06]">
                  <RowHead>The rule itself</RowHead>
                  <Td className="font-medium text-zinc-100">{devGross === undefined ? "—" : bp(devGross)}</Td>
                  <Td>—</Td>
                  <Td>—</Td>
                </tr>
                {Object.entries(tests.placebo).map(([key, row]) => (
                  <tr key={key} className="border-t border-white/[0.06]">
                    <RowHead>{PLACEBO[key] ?? paramLabel(key)}</RowHead>
                    <Td>{bp(row.mean_gross_bp)}</Td>
                    <Td>{bp(row.sd_gross_bp)}</Td>
                    <Td>{row.draws}</Td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>

          <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Neighbouring parameters</h3>
          <p className="mt-1 max-w-4xl text-[12px] leading-relaxed text-zinc-500">
            One setting changes at a time; a real effect should not depend on the exact number.
          </p>
          <div className="mt-3">
            <DataTable label="Neighbouring parameters" minWidth="min-w-[640px]">
              <thead>
                <tr>
                  <Th left>Setting</Th>
                  <Th>CAGR</Th>
                  <Th>Sharpe</Th>
                  <Th>Max DD</Th>
                  <Th>Trades</Th>
                  <Th>Net per trade</Th>
                </tr>
              </thead>
              <tbody>
                {detail.neighbours.map((row) => (
                  <tr
                    key={`${row.param}-${row.value}`}
                    className={`border-t border-white/[0.06] ${row.chosen ? "bg-white/[0.04]" : ""}`}
                  >
                    <RowHead>
                      {paramLabel(row.param)} = {row.value}
                      {row.chosen ? <span className="text-zinc-500"> (chosen)</span> : null}
                    </RowHead>
                    <Td className={signTone(row.cagr)}>{pct(row.cagr)}</Td>
                    <Td>{num(row.sharpe, 2)}</Td>
                    <Td>{pct(-row.max_dd)}</Td>
                    <Td>{num(row.trades)}</Td>
                    <Td>{bp(row.avg_net_bp)}</Td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>

          <h3 className="mt-6 text-[14px] font-semibold text-zinc-200">Parts of the development period</h3>
          <div className="mt-3">
            <DataTable label="Development sub-periods" minWidth="min-w-[480px]">
              <thead>
                <tr>
                  <Th left>Years</Th>
                  <Th>CAGR</Th>
                  <Th>Sharpe</Th>
                  <Th>Max DD</Th>
                  <Th>Trades</Th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(detail.subperiods).map(([years, s]) => (
                  <tr key={years} className="border-t border-white/[0.06]">
                    <RowHead>{years}</RowHead>
                    <Td className={signTone(s.cagr)}>{pct(s.cagr)}</Td>
                    <Td>{num(s.sharpe, 2)}</Td>
                    <Td>{pct(-s.max_dd)}</Td>
                    <Td>{num(s.trades)}</Td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>
        </Section>

        <Section eyebrow="Report" title="Research notes">
          {detail.report ? (
            <Markdown>{detail.report}</Markdown>
          ) : (
            <p className="text-[12px] text-zinc-400">No written report has been published for this system yet.</p>
          )}
        </Section>

        <div className="mt-6">
          <CodePanel
            code={detail.code}
            path={`research/daytrade/strategies/${detail.slug}/strategy.py`}
            name={meta.name}
          />
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}

function CostHeads() {
  return (
    <>
      <Th className="border-l border-white/[0.06]">CAGR</Th>
      <Th>Sharpe</Th>
      <Th>Net per trade</Th>
    </>
  );
}

function CostCells({ cagr, sharpe, net }: { cagr: number; sharpe: number; net?: number }) {
  return (
    <>
      <Td className={`border-l border-white/[0.06] ${signTone(cagr)}`}>{pct(cagr)}</Td>
      <Td>{num(sharpe, 2)}</Td>
      <Td>{bp(net)}</Td>
    </>
  );
}

function Slices({ title, head, rows = [] }: { title: string; head: string; rows?: Slice[] }) {
  return (
    <div className="min-w-0">
      <h3 className="mb-2 text-[13px] font-semibold text-zinc-200">{title}</h3>
      <DataTable label={title}>
        <thead>
          <tr>
            <Th left>{head}</Th>
            <Th>Trades</Th>
            <Th>Net per trade</Th>
            <Th>Contribution</Th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-t border-white/[0.06]">
              <RowHead>{row.key}</RowHead>
              <Td>{num(row.trades)}</Td>
              <Td>{bp(row.avg_net_bp)}</Td>
              <Td className={signTone(row.pnl)}>{pct(row.pnl)}</Td>
            </tr>
          ))}
        </tbody>
      </DataTable>
    </div>
  );
}

function Test({ title, value, children }: { title: string; value: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
      <h3 className="text-[13px] font-semibold text-zinc-200">{title}</h3>
      <div className="stat-value mt-1 text-[1.4rem] font-semibold text-zinc-100">{value}</div>
      <p className="mt-2 text-[12px] leading-relaxed text-zinc-400">{children}</p>
    </div>
  );
}
