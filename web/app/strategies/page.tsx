import type { Metadata } from "next";
import { ResearchLibrary } from "@/components/research-library";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { researchStrategyCount } from "@/lib/research-count";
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
  const manifest = loadManifest();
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
              <Pill>{researchCount} long-term systems</Pill>
              <Pill>Same rules</Pill>
            </div>
            <h1 className="display text-[2.7rem] font-semibold text-zinc-50 sm:text-[3.6rem]">
              Every system.
              <br />
              <span className="text-emerald-200">Same standard.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-[15px] leading-relaxed text-zinc-400">
              {researchCount} verified systems with the same rules, costs and metrics.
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
              text={`${devYears} is the development window; ${holdoutYears} is the one-shot holdout for the original research. Parameters are not tuned on the holdout.`}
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
              text="Signals use data through the prior session. Targets fill at the next QQQ open with a 2% rebalance band. The headline is 1 bp; 5 bp and 10 bp are reported as cost stress."
            />
            <MethodCard
              title="Provenance"
              text="32 pages link external papers, all 46 have part-level source cards, and 31 explicitly mark at least one part as an own test. The parent-session mapping is in research/strategies/PARENT_PAPERS.md; pages without a paper say so, and citations are never inferred."
            />
          </div>
          <div className="mt-4 rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4">
            <div className="text-[10px] uppercase tracking-[0.14em] text-amber-200/80">
              Current edge
            </div>
            <p className="mt-2 max-w-4xl text-[12.5px] leading-relaxed text-zinc-300">
              Full-window CAGR is not a current-edge ranking. The regime-switch overlay leads over
              2016-2026, but it lags ratio-froth in 2025 (20.49% vs 83.35%), 2026 YTD (0.79% vs
              29.83%) and the trailing year (13.67% vs 37.35%). Treat it as a period-dependent
              research overlay, not a live edge.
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

