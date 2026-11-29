import type { Metadata } from "next";
import type { ReactNode } from "react";
import fs from "node:fs";
import path from "node:path";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { pct } from "@/lib/format";

type Row = {
  slug: string;
  name: string;
  original_cagr: number;
  original_dd: number;
  original_sharpe: number;
  inverse_cagr: number;
  inverse_dd: number;
  inverse_sharpe: number;
  window: string;
};
type Negative = {
  slug: string;
  name: string;
  grade: string;
  original_cagr: number;
  inverse_cagr: number;
  inverse_dd: number;
  inverse_sharpe: number;
  note?: string | null;
};
type Opening = {
  bp: number;
  original_cagr: number;
  original_dd: number;
  original_sharpe: number;
  inverse_cagr: number;
  inverse_dd: number;
  inverse_sharpe: number;
};
type Payload = {
  generated: string;
  summary: {
    tested_below: number;
    inverse_above_tqqq: number;
    negative_1999: number;
    credible_1999_winners: number;
  };
  below_tqqq: Row[];
  negative_1999: Negative[];
  opening_drive: Opening[];
};

export const metadata: Metadata = {
  title: "Inversion test  -  quant-trader",
  description:
    "What happens when below-TQQQ and negative 1999-start strategies are inverted? Full results, including the reconstructed-minute artifact.",
};

function load(): Payload {
  const file = path.join(process.cwd(), "public", "data", "inverse", "results.json");
  return JSON.parse(fs.readFileSync(file, "utf8")) as Payload;
}

function tone(value: number, good = 0.3754) {
  return value >= good ? "text-emerald-200" : value < 0 ? "text-rose-200" : "text-zinc-200";
}

export default function InversionPage() {
  const data = load();
  const best = data.below_tqqq.reduce((a, b) => (a.inverse_cagr > b.inverse_cagr ? a : b));
  return (
    <div className="min-h-screen">
      <div className="pointer-events-none fixed inset-0 grid-lines opacity-40" />
      <SiteHeader mode="catalog" />
      <main className="relative mx-auto max-w-[1180px] px-5 pb-20 lg:px-8">
        <section className="fade-up pt-12 sm:pt-16">
          <div className="mb-4 flex flex-wrap gap-2">
            <Pill tone="green">Research note</Pill>
            <Pill>Inversion test</Pill>
            <Pill>{data.generated}</Pill>
          </div>
          <h1 className="display max-w-4xl text-[2.6rem] font-semibold text-zinc-50 sm:text-[3.4rem]">
            What happened when we inverted the losers?
          </h1>
          <p className="mt-5 max-w-3xl text-[15px] leading-relaxed text-zinc-400">
            A bad strategy is not automatically an anti-predictive one. This page is a historical
            research note: the inversions were first computed on a QQQ×3 TQQQ proxy. TQQQ has now
            been rebuilt from the Nasdaq-100 index, the original strategies are back in the library,
            and all of them were re-tested from 1999. They still lose, and none of the inverses
            clears the TQQQ bar without an explosive artifact or an 83–99% drawdown.
          </p>
        </section>

        <section className="mt-5 flex flex-wrap gap-2">
          {[
            ["Intraday 60-minute trend", "dual-speed-regime"],
            ["Opening-drive intraday", "family-intraday-microstructure-day"],
            ["Session-timing TQQQ", "family-session-timing"],
            ["Financials rotation", "family-financials-rotation"],
          ].map(([label, slug]) => (
            <a
              key={slug}
              href={`/strategies/${slug}`}
              className="rounded-full border border-amber-300/25 bg-amber-300/[0.06] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.12em] text-amber-100 transition hover:border-amber-300/40 hover:bg-amber-300/[0.1]"
            >
              {label} →
            </a>
          ))}
        </section>

        <section className="mt-6 rounded-xl border border-emerald-300/20 bg-emerald-300/[0.05] p-4 text-[12.5px] leading-relaxed text-emerald-50/90">
          <span className="font-semibold text-emerald-200">Originals restored.</span> The four
          strategy pages now show the original rules, not the inverses. Their corrected 1999-2026
          results are in the library and the comparison chart. The inverse rows below are kept as
          a historical test record, not as published strategies.
        </section>

        <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label="Below-TQQQ tested" value={String(data.summary.tested_below)} />
          <Stat
            label="Inverses above TQQQ"
            value={String(data.summary.inverse_above_tqqq)}
            tone="text-rose-200"
          />
          <Stat label="Negative from 1999" value={String(data.summary.negative_1999)} />
          <Stat
            label="Credible 1999 inverses above TQQQ"
            value={String(data.summary.credible_1999_winners)}
            tone="text-rose-200"
          />
        </section>

        <Section
          eyebrow="Opening-drive intraday"
          title="The original beats its inverse at every cost"
          note="Long-only signal complement: hold TQQQ when the opening-drive rule is flat, BIL when it buys."
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-[12px]">
              <thead className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                <tr>
                  <th className="px-3 py-2">Cost</th>
                  <th className="px-3 py-2">Original CAGR</th>
                  <th className="px-3 py-2">Original DD</th>
                  <th className="px-3 py-2">Original Sharpe</th>
                  <th className="px-3 py-2">Inverse CAGR</th>
                  <th className="px-3 py-2">Inverse DD</th>
                  <th className="px-3 py-2">Inverse Sharpe</th>
                </tr>
              </thead>
              <tbody>
                {data.opening_drive.map((row) => (
                  <tr key={row.bp} className="border-t border-white/[0.06]">
                    <td className="px-3 py-2 text-zinc-400">{row.bp} bp</td>
                    <td className="px-3 py-2 text-emerald-200">{pct(row.original_cagr)}</td>
                    <td className="px-3 py-2 text-rose-200">{pct(-row.original_dd)}</td>
                    <td className="px-3 py-2 text-zinc-300">{row.original_sharpe.toFixed(2)}</td>
                    <td className="px-3 py-2 text-rose-200">{pct(row.inverse_cagr)}</td>
                    <td className="px-3 py-2 text-rose-200">{pct(-row.inverse_dd)}</td>
                    <td className="px-3 py-2 text-zinc-300">{row.inverse_sharpe.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">
            The original is a 1 bp-only, cost-fragile strategy. The inverse is worse at 1, 5 and
            10 bp, so it should not replace it.
          </p>
        </Section>

        <Section
          eyebrow="1999 long-run negatives"
          title="One apparent winner is a reconstructed-minute artifact"
          note="Signal-level inversion on the same 1999-2026 long-run data. Grades come from the long-run audit."
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-[12px]">
              <thead className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2">Grade</th>
                  <th className="px-3 py-2">Original CAGR</th>
                  <th className="px-3 py-2">Inverse CAGR</th>
                  <th className="px-3 py-2">Inverse DD</th>
                  <th className="px-3 py-2">Inverse Sharpe</th>
                  <th className="px-3 py-2">Verdict</th>
                </tr>
              </thead>
              <tbody>
                {data.negative_1999.map((row) => (
                  <tr key={row.slug} className="border-t border-white/[0.06]">
                    <td className="px-3 py-2 text-zinc-200">{row.name}</td>
                    <td className="px-3 py-2">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[9px] uppercase tracking-[0.1em] ${
                          row.grade === "close"
                            ? "border-emerald-300/20 bg-emerald-300/[0.06] text-emerald-200"
                            : "border-amber-300/20 bg-amber-300/[0.06] text-amber-200"
                        }`}
                      >
                        {row.grade}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-rose-200">{pct(row.original_cagr)}</td>
                    <td className={`px-3 py-2 ${tone(row.inverse_cagr)}`}>{pct(row.inverse_cagr)}</td>
                    <td className="px-3 py-2 text-rose-200">{pct(-row.inverse_dd)}</td>
                    <td className="px-3 py-2 text-zinc-300">{row.inverse_sharpe.toFixed(2)}</td>
                    <td className="px-3 py-2 text-zinc-500">
                      {row.slug === "family-intraday-microstructure-day"
                        ? "artifact; real 2016-26 inverse is -8.99%"
                        : row.inverse_cagr >= 0.3754
                          ? "above TQQQ"
                          : "below TQQQ"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-[11px] leading-relaxed text-zinc-500">
            These are the corrected NDX-panel numbers. The four original strategies are published;
            their inverse-test rows are retained here for the record. Even on the corrected panel,
            no inverse clears the TQQQ bar.
          </p>
          <div className="mt-4 rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4">
            <div className="text-[10px] uppercase tracking-[0.14em] text-amber-200/80">
              Why the +186% inverse is not real
            </div>
            <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
              Before 2016, the long-run minutes are reconstructed from daily OHLC. The
              `family-intraday-microstructure-day` backtest is graded <strong>unreliable</strong>{" "}
              (0.30 daily-return correlation with the published curve). Its inverse looks like a
              186% CAGR on those synthetic minutes, but on real 2016-2026 minutes the same inverse
              returns −8.99% CAGR / 87.04% max drawdown / 0.08 Sharpe. The original long-run curve
              reaches zero, so the inverse is mathematically explosive and not publishable.
            </p>
          </div>
        </Section>

        <Section
          eyebrow="All below-TQQQ strategies"
          title="Five inverses improve; one clears the TQQQ CAGR"
          note="Long-only signal complement, 1 bp, 2016-2026 real-minute window. Two strategies are dev-only because their code rejects a 2024-2026 panel."
        >
          <div className="mb-4 flex flex-wrap items-center gap-2 text-[11px] text-zinc-500">
            <span>
              Best inverse: <span className="text-zinc-200">{best.name}</span> at{" "}
              <span className="text-emerald-200">{pct(best.inverse_cagr)}</span> CAGR and{" "}
              <span className="text-rose-200">{pct(-best.inverse_dd)}</span> max DD
            </span>
            <span className="text-zinc-700">·</span>
            <span>TQQQ CAGR bar 37.54%</span>
          </div>
          <div className="max-h-[720px] overflow-auto rounded-xl border border-white/[0.06]">
            <table className="w-full min-w-[840px] text-left text-[12px]">
              <thead className="sticky top-0 bg-[#0b0d10] text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2">Original CAGR</th>
                  <th className="px-3 py-2">Inverse CAGR</th>
                  <th className="px-3 py-2">Inverse DD</th>
                  <th className="px-3 py-2">Inverse Sharpe</th>
                  <th className="px-3 py-2">Window</th>
                  <th className="px-3 py-2">Result</th>
                </tr>
              </thead>
              <tbody>
                {data.below_tqqq.map((row) => {
                  const improved = row.inverse_cagr > row.original_cagr;
                  return (
                    <tr key={row.slug} className="border-t border-white/[0.06]">
                      <td className="px-3 py-2 text-zinc-200">{row.name}</td>
                      <td className="px-3 py-2 text-zinc-400">{pct(row.original_cagr)}</td>
                      <td className={`px-3 py-2 ${tone(row.inverse_cagr)}`}>
                        {pct(row.inverse_cagr)}
                      </td>
                      <td className="px-3 py-2 text-rose-200">{pct(-row.inverse_dd)}</td>
                      <td className="px-3 py-2 text-zinc-300">{row.inverse_sharpe.toFixed(2)}</td>
                      <td className="px-3 py-2 text-zinc-500">{row.window}</td>
                      <td className={`px-3 py-2 ${improved ? "text-amber-200" : "text-zinc-500"}`}>
                        {row.inverse_cagr >= 0.3754
                          ? "above TQQQ"
                          : improved
                            ? "better, below TQQQ"
                            : "worse"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Section>

        <Section
          eyebrow="Method"
          title="What “invert” means here"
          note="Two different tests; neither is a shorting strategy."
        >
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
              <div className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                Signal complement
              </div>
              <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
                When the original holds any QQQ/TQQQ risk, the inverse holds BIL. When the original
                is all cash/BIL, the inverse holds TQQQ. This is the only version compatible with
                the long-only harness.
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
              <div className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                Published-curve short
              </div>
              <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
                Reverse the strategy’s daily return: 1 − r. This is a paper short-P&amp;L check; it
                ignores borrow, financing and shorting constraints. It is a diagnostic, not an
                implementable strategy.
              </p>
            </div>
          </div>
          <p className="mt-4 max-w-4xl text-[12.5px] leading-relaxed text-zinc-400">
            Conclusion: the below-TQQQ strategies are not anti-predictive. Five inverses improve,
            but the only one above the TQQQ CAGR carries a 69.9% max drawdown. The one large 1999
            result is an artifact of reconstructed pre-2016 minutes. Flipping these strategies does
            not create a credible TQQQ beater.
          </p>
        </Section>

        <div className="mt-8 flex flex-wrap gap-2">
          <a
            href="/strategies"
            className="rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
          >
            ← Strategy library
          </a>
          <a
            href="https://github.com/LongpanZhou/quant-trader/blob/main/docs/inverse_test.md"
            target="_blank"
            rel="noreferrer"
            className="rounded-full border border-white/10 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
          >
            Full test note ↗
          </a>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}

function Section({
  eyebrow,
  title,
  note,
  children,
}: {
  eyebrow: string;
  title: string;
  note: string;
  children: ReactNode;
}) {
  return (
    <section className="panel mt-6 p-5">
      <div className="eyebrow">{eyebrow}</div>
      <h2 className="mt-1 text-lg font-semibold text-zinc-100">{title}</h2>
      <p className="mt-2 max-w-4xl text-[11px] leading-relaxed text-zinc-500">{note}</p>
      <div className="mt-4">{children}</div>
    </section>
  );
}

function Stat({ label, value, tone = "text-zinc-100" }: { label: string; value: string; tone?: string }) {
  return (
    <div className="panel-soft p-4">
      <div className="text-[10px] uppercase tracking-[0.14em] text-zinc-500">{label}</div>
      <div className={`tabular mt-2 text-[1.6rem] font-semibold leading-none ${tone}`}>{value}</div>
    </div>
  );
}
