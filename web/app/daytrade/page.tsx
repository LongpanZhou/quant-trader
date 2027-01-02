import type { Metadata } from "next";
import { DaytradeChart } from "@/components/daytrade-chart";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { withBase } from "@/lib/base-path";
import { loadSwitchIndex } from "@/lib/daytrade.server";
import { dayArchived } from "@/lib/daytrade-screen";
import { num } from "@/lib/format";

export const metadata: Metadata = {
  title: "Day-trading systems, one graph  -  quant-trader",
  description: "Every day-trading system on one normalized equity chart against holding QQQ, after realistic costs.",
};

export const dynamic = "force-dynamic";

export default function DaytradePage() {
  const index = loadSwitchIndex();
  const { rows } = index;
  const archived = rows.filter((row) => dayArchived(row.slug)).length;
  const winners = rows.filter((row) => row.beats).length;
  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="catalog" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="fade-up pt-12 sm:pt-16">
          <div className="max-w-3xl">
            <div className="mb-4 flex flex-wrap gap-2">
              <Pill tone="green">Day trading</Pill>
              <Pill>One graph</Pill>
              <Pill>Realistic costs</Pill>
            </div>
            <h1 className="display text-[2.7rem] font-semibold text-zinc-50 sm:text-[3.6rem]">
              One graph.
              <br />
              <span className="text-emerald-200">Every day-trading system.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-[14px] leading-relaxed text-zinc-400">
              {rows.length} day-trading systems on one shared window, with the same rules, costs and
              metrics. Set any start and end date, then compare every system on that exact
              period. The chart opens with the {rows.length - archived} under observation; one button adds the {archived} archived.
              QQQ is shown for reference.
            </p>
          </div>
        </section>

        <section className="pt-8">
          <div className="panel-soft p-4 text-[12px] leading-relaxed text-zinc-400 sm:p-5">
            <span className="font-medium text-zinc-200">One standard.</span> Every system holds QQQ overnight and is simulated
            minute by minute with the same delays, spreads and fees. {winners} of {rows.length} beat QQQ in both test periods, but{" "}
            {num(index.variants_tried)} variants were tried, so some of that may be luck. None has traded live.{" "}
            <a href={withBase("/daytrade/method/")} className="text-zinc-200 underline decoration-white/20 underline-offset-4 hover:decoration-white/60">
              Full results and how they were tested
            </a>
          </div>
        </section>

        <section className="pt-8">
          <DaytradeChart index={index} />
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
