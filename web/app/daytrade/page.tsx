import type { Metadata } from "next";
import { DaytradeChart } from "@/components/daytrade-chart";
import { DaytradeResults } from "@/components/daytrade-switch";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { withBase } from "@/lib/base-path";
import { loadSwitchIndex } from "@/lib/daytrade.server";
import { num } from "@/lib/format";
import { longDate } from "@/lib/manifest";

export const metadata: Metadata = {
  title: "Day-trading systems, one graph  -  quant-trader",
  description: "Every day-trading system on one normalized equity chart against holding QQQ, after realistic costs.",
};

export const dynamic = "force-dynamic";

const LINK =
  "inline-flex items-center justify-center rounded-full border border-white/10 px-4 py-2 text-[11px] font-semibold text-zinc-300 transition hover:border-white/20 hover:text-zinc-50";

export default function DaytradePage() {
  const index = loadSwitchIndex();
  const { rows } = index;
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
              {rows.length} systems that hold QQQ every night and change how much they own during the day. {winners} of them beat
              holding QQQ in both test periods. Set any start and end date, then compare every system on that exact period. Data
              through {longDate(index.asOf)}.
            </p>
            <div className="mt-5 flex flex-wrap gap-2">
              <a
                href={withBase("/daytrade/lab/")}
                className="inline-flex items-center justify-center rounded-full bg-emerald-300 px-4 py-2 text-[11px] font-semibold text-[#07110a] transition hover:bg-emerald-200"
              >
                Rerun a system →
              </a>
              <a href={withBase("/daytrade/method/#practice")} className={LINK}>
                Before you trade
              </a>
              <a href={withBase("/daytrade/method/")} className={LINK}>
                How it was tested
              </a>
            </div>
          </div>
        </section>

        <section className="pt-8">
          <div className="panel-soft p-4 text-[12px] leading-relaxed text-zinc-400 sm:p-5">
            <span className="font-medium text-zinc-200">One standard.</span> Every system is simulated minute by minute with the same
            order delays, spreads, fees and trading halts. Change the start or end date and the chart, table and scatter recompute
            together. {num(index.variants_tried)} variants were tried, so some of the winners may be luck. None has traded live.
          </div>
        </section>

        <section className="pt-8">
          <DaytradeChart index={index} />
        </section>

        <DaytradeResults index={index} />
      </main>
      <SiteFooter />
    </div>
  );
}
