import type { Metadata } from "next";
import { FormulaTable } from "@/components/formulas";
import { ResearchLibrary } from "@/components/research-library";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { archivedCount, researchStrategyCount } from "@/lib/research-count";
import { pct } from "@/lib/format";
import { provenanceCounts, recentReturns } from "@/lib/library-facts";
import { defaultWindowText } from "@/lib/manifest";
import { loadManifest } from "@/lib/manifest.server";

export const metadata: Metadata = {
  title: "Library of long-term systems  -  quant-trader",
  description:
    "Every long-term system: rules, metrics, the exact report, and the papers it cites.",
};

// Built once and refreshed every 5 minutes, instead of rendered on every request.
export const revalidate = 300;

export default function StrategyLibraryPage() {
  const researchCount = researchStrategyCount();
  const archived = archivedCount();
  const manifest = loadManifest();
  const { linked, own } = provenanceCounts();
  const periods = recentReturns(["family-regime-switch", "ratio-froth"], manifest.realMinutesStart);
  const devYears = `${manifest.realMinutesStart.slice(0, 4)}-${Number(manifest.holdout.start.slice(0, 4)) - 1}`;
  const holdoutYears = `${manifest.holdout.start.slice(0, 4)}-${manifest.holdout.end.slice(0, 4)}`;
  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="catalog" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="fade-up pt-12 sm:pt-16">
          <div className="max-w-3xl">
            <div className="mb-4 flex flex-wrap gap-2">
              <Pill tone="green">Library</Pill>
              <Pill>{researchCount - archived} under observation</Pill>
              <Pill>{archived} archived</Pill>
              <Pill>Same rules</Pill>
            </div>
            <h1 className="display text-[2.7rem] font-semibold text-zinc-50 sm:text-[3.6rem]">
              Every system.
              <br />
              <span className="text-emerald-200">Same standard.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-[15px] leading-relaxed text-zinc-400">
              {researchCount} systems with the same costs and metrics.
              Set any start and end date, and every card recomputes its CAGR, drawdown and
              Sharpe for that exact window.
            </p>
            <a
              href="#methodology"
              className="mt-4 inline-flex rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
            >
              How every number is produced ↓
            </a>
          </div>
        </section>

        <section className="pt-10">
          <ResearchLibrary />
        </section>

        <section id="methodology" className="scroll-mt-24 pt-16">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div>
              <div className="eyebrow mb-2">Methodology</div>
              <h2 className="display text-2xl font-semibold text-zinc-100 sm:text-[1.7rem]">
                How every number is produced
              </h2>
            </div>
            <p className="max-w-md text-[11px] leading-relaxed text-zinc-500">
              The same rules, costs and execution apply to every system. Date changes slice the
              verified daily curve; they do not create a new backtest or a new holdout.
            </p>
          </div>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            <MethodCard
              title="Published record"
              text={`The default comparison window is ${defaultWindowText(manifest)}, the first date every system has actual data. The original published research record remains ${manifest.realMinutesStart} to ${manifest.researchFreeze}; the ${manifest.longStart.slice(0, 4)} long-run stress test is still available from the date picker.`}
            />
            <MethodCard
              title="Validation split"
              text={`${devYears} is the development window; ${holdoutYears} was meant as a one-time test. Most rules were set before it was run, but at least six were tuned or kept using those years, and the results were then used to pick which strategies to show. Only sessions after ${manifest.researchFreeze} are an independent test.`}
            />
            <MethodCard
              title="What gets archived"
              text="Each system is compared with holding QQQ, by Sharpe ratio after the T-bill return: in 2016-2023, from 2024, before 2016 where the rebuilt data is close enough, at 5 bp costs, and without its best year. One more check moves prices by half a basis point. Failing two or more archives it; two others were archived on review. Counting how many were tried, no system clearly beats QQQ."
            />
            <MethodCard
              title="Custom ranges"
              text="The date pickers slice the published daily curve, rebase it to $100 on the start date, and recompute CAGR, max drawdown and Sharpe from the slice. A custom window is a diagnostic, not a new out-of-sample test."
            />
            <MethodCard
              title="$100 starting capital"
              text="Every chart starts at $100. The ending value is the compounded result of the published equity path over your selected dates; changing the dates does not rerun a simulation."
            />
            <MethodCard
              title="Execution and costs"
              text="A signal uses only prices known at that moment and fills at the next price: the next open for daily rules, the next minute for rules that act during the day. Small changes under 2% of the account are skipped. Costs are 1 bp per side. The three strategies that go short pay it on the sale and the cover, plus 0.5% a year in borrow fees for shorts held overnight, and dividends. Many reports also show 5 and 10 bp."
            />
            <MethodCard
              title="Provenance"
              text={`${linked} of ${researchCount} pages link outside sources, and ${own} mark at least one part as our own test. Each page lists what every source supports and where it does not apply.`}
            />
          </div>
          <h3 className="mb-3 mt-8 text-[14px] font-semibold text-zinc-200">Formulas and sources</h3>
          <FormulaTable section="library" />
          <div className="mt-4 rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4">
            <div className="text-[10px] uppercase tracking-[0.14em] text-amber-200/80">
              Current edge
            </div>
            <p className="mt-2 max-w-4xl text-[12.5px] leading-relaxed text-zinc-300">
              A high long-run return does not mean a rule works now. The regime switch returned{" "}
              {periods.map(({ label, returns: [a, b] }, index) => (
                <span key={label}>
                  {index === 0 ? "" : index === periods.length - 1 ? " and " : ", "}
                  {pct(a)} {label} (ratio froth {pct(b)})
                </span>
              ))}
              .
            </p>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}

function MethodCard({ title, text }: { title: string; text: string }) {
  return (
    <div className="panel p-4">
      <div className="text-[10px] uppercase tracking-[0.14em] text-zinc-500">{title}</div>
      <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">{text}</p>
    </div>
  );
}

