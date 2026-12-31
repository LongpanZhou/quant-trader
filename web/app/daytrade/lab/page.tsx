import type { Metadata } from "next";
import { DaytradeLab } from "@/components/daytrade-lab";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { withBase } from "@/lib/base-path";
import { SWITCH_LAB, lastRerunDate, type LabStrategy } from "@/lib/daytrade";
import { loadDayDetail, loadDayIndex, loadSwitchIndex } from "@/lib/daytrade.server";

export const metadata: Metadata = {
  title: "Day-trading lab - quant-trader",
  description: "Rerun a day-trading strategy with your own dates, cost and parameters.",
};

export default function DaytradeLabPage() {
  const index = loadDayIndex();
  const switches = loadSwitchIndex();
  const strategies: LabStrategy[] = [
    ...switches.rows.map((row) => ({
      slug: row.slug,
      name: row.name,
      tagline: row.tagline,
      params: SWITCH_LAB.params,
      firstDate: SWITCH_LAB.firstDate,
      lastDate: switches.research_end,
      kind: "switch" as const,
      cost: 0,
    })),
    ...index.strategies.map((row) => ({
      slug: row.slug,
      name: row.name,
      tagline: row.tagline,
      params: loadDayDetail(row.slug)?.params ?? {},
      firstDate: index.full[0],
      lastDate: lastRerunDate(index, row),
      kind: "session" as const,
      cost: index.headline_cost_bps,
    })),
  ];
  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="lab" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="pt-10 sm:pt-12">
          <a href={withBase("/daytrade/")} className="text-[12px] text-zinc-400 transition hover:text-zinc-100">
            ← Day trading
          </a>
          <div className="mt-4 flex flex-wrap gap-2">
            <Pill tone="green">Research only</Pill>
            <Pill tone="blue">Python execution</Pill>
          </div>
          <h1 className="display mt-4 text-[2.4rem] font-semibold text-zinc-50 sm:text-[3.2rem]">Day-trading lab</h1>
          <p className="mt-4 max-w-2xl text-[14px] leading-relaxed text-zinc-400">
            Rerun a strategy on the 1-minute bars with your own dates, costs and settings. Trying many settings until one
            looks good is how backtests mislead: a good result here is not evidence until it holds on data you have not
            looked at.
          </p>
        </section>
        {strategies.length ? (
          <DaytradeLab strategies={strategies} />
        ) : (
          <p className="panel mt-8 p-5 text-[13px] text-zinc-400">
            There is nothing to rerun: no day-trading strategy is published right now.
          </p>
        )}
      </main>
      <SiteFooter />
    </div>
  );
}
