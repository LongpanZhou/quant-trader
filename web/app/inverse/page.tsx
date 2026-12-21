import { withBase } from "@/lib/base-path";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import fs from "node:fs";
import path from "node:path";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { Pill } from "@/components/ui";
import { pct } from "@/lib/format";

type Stat = { cagr: number; dd: number; sharpe: number; multiple: number };

type Row = {
  slug: string;
  name: string;
  family: string;
  start: string;
  end: string;
  original: Stat;
  inverse: Stat | null;
  tqqq: Stat;
  qqq: Stat;
  below_tqqq: boolean;
  below_qqq: boolean;
  improved: boolean;
  inverse_above_tqqq: boolean;
  inverse_above_qqq: boolean;
  artifact: boolean;
};

type Payload = {
  generated: string;
  window: string;
  benchmark: { tqqq: Stat; qqq: Stat };
  summary: {
    tested: number;
    below_tqqq: number;
    below_qqq: number;
    inverse_above_tqqq: number;
    inverse_above_qqq: number;
    improved: number;
    credible: number;
  };
  below_tqqq: Row[];
  above_tqqq: Row[];
  inverse_winners: Row[];
  improved: Row[];
};

export function generateMetadata(): Metadata {
  // The window the inversion results were computed on (results.json), not a constant.
  let window = "default";
  try {
    window = load().window.replace("..", " to ");
  } catch {
    // keep the generic wording
  }
  return {
    title: "Inversion test - quant-trader",
    description: `Every strategy inverted on the site's default ${window} window, compared with TQQQ and QQQ.`,
  };
}

function load(): Payload {
  const file = path.join(process.cwd(), "public", "data", "inverse", "results.json");
  return JSON.parse(fs.readFileSync(file, "utf8")) as Payload;
}

function verdict(row: Row) {
  if (!row.inverse) return "not inverted";
  if (row.artifact) return "artifact";
  if (row.inverse_above_tqqq) return "above TQQQ";
  if (row.improved) return "improved, below";
  return "worse";
}

function tone(value: number, good = 0.3754) {
  return value >= good ? "text-emerald-200" : value < 0 ? "text-rose-200" : "text-zinc-200";
}

export default function InversionPage() {
  const data = load();
  const bench = data.benchmark;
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
            Does inverting the losers work?
          </h1>
          <p className="mt-5 max-w-3xl text-[15px] leading-relaxed text-zinc-400">
            The test now uses the site&apos;s default window, <strong>{data.window}</strong>. We
            compare every strategy with its long-only signal complement: when the original holds
            QQQ/TQQQ, the inverse holds BIL; when the original is all cash/BIL, the inverse holds
            TQQQ. The question is whether flipping the losers creates a credible TQQQ beater.
          </p>
        </section>

        <section className="mt-6 rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4 text-[12.5px] leading-relaxed text-amber-50/90">
          <span className="font-semibold text-amber-200">Old tables retired.</span> The previous
          1999-2026 and 2016-2026 inverse tables are no longer the current test. The default
          timeline is the only inversion result maintained here; the four original strategies stay
          published in the library, and their inverse records are historical tests.
        </section>

        <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Stat label="Tested" value={String(data.summary.tested)} />
          <Stat label="Below TQQQ" value={String(data.summary.below_tqqq)} />
          <Stat label="Below QQQ" value={String(data.summary.below_qqq)} />
          <Stat
            label="Inverses above TQQQ"
            value={String(data.summary.inverse_above_tqqq)}
            tone="text-rose-200"
          />
          <Stat
            label="Inverses above QQQ"
            value={String(data.summary.inverse_above_qqq)}
            tone="text-rose-200"
          />
        </section>

        <section className="mt-4 grid gap-3 sm:grid-cols-2">
          <BenchCard name="TQQQ buy & hold" stat={bench.tqqq} />
          <BenchCard name="QQQ buy & hold" stat={bench.qqq} />
        </section>

        {data.inverse_winners.length ? (
          <section className="panel mt-4 border border-emerald-300/20 bg-emerald-300/[0.04] p-5">
            <div className="eyebrow text-emerald-200/80">The one candidate</div>
            <h2 className="mt-1 text-lg font-semibold text-zinc-100">
              {data.inverse_winners[0].name}, inverted
            </h2>
            <p className="mt-2 max-w-4xl text-[12px] leading-relaxed text-zinc-400">
              This is the only inverse above TQQQ on the default window. It also has a lower
              drawdown and a higher Sharpe than TQQQ: {pct(data.inverse_winners[0].inverse?.cagr ?? 0)}{" "}
              CAGR / {pct(-(data.inverse_winners[0].inverse?.dd ?? 0))} max DD /{" "}
              {(data.inverse_winners[0].inverse?.sharpe ?? 0).toFixed(2)} Sharpe vs TQQQ{" "}
              {pct(bench.tqqq.cagr)} / {pct(-bench.tqqq.dd)} / {bench.tqqq.sharpe.toFixed(2)}.
              Every other below-TQQQ inverse is below the TQQQ bar or carries an explosive-inverse
              artifact.
            </p>
            <a
              href={withBase(`/strategies/${data.inverse_winners[0].slug}`)}
              className="mt-3 inline-flex rounded-full border border-emerald-300/25 px-3 py-1.5 text-[10px] uppercase tracking-[0.12em] text-emerald-100 transition hover:border-emerald-300/50"
            >
              Open the original strategy →
            </a>
          </section>
        ) : null}

        <Section
          eyebrow="Below TQQQ"
          title="The underperformers, inverted"
          note="Original and signal-complement inverse on the same default window. Inverse is long-only: BIL when the original is in risk, TQQQ when the original is flat."
        >
          <div className="max-h-[760px] overflow-auto rounded-xl border border-white/[0.06]">
            <table className="w-full min-w-[980px] text-left text-[12px]">
              <thead className="sticky top-0 bg-[#0b0d10] text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2 text-right">Original CAGR</th>
                  <th className="px-3 py-2 text-right">Original DD</th>
                  <th className="px-3 py-2 text-right">Original Sharpe</th>
                  <th className="px-3 py-2 text-right">Inverse CAGR</th>
                  <th className="px-3 py-2 text-right">Inverse DD</th>
                  <th className="px-3 py-2 text-right">Inverse Sharpe</th>
                  <th className="px-3 py-2">Result</th>
                </tr>
              </thead>
              <tbody>
                {data.below_tqqq.map((row) => (
                  <tr key={row.slug} className="border-t border-white/[0.06]">
                    <td className="px-3 py-2 text-zinc-200">
                      <a href={withBase(`/strategies/${row.slug}`)} className="hover:text-emerald-200">
                        {row.name}
                      </a>
                      <span className="ml-2 text-[9px] uppercase tracking-[0.1em] text-zinc-600">
                        {row.family}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-zinc-300">{pct(row.original.cagr)}</td>
                    <td className="px-3 py-2 text-right text-rose-200/80">{pct(-row.original.dd)}</td>
                    <td className="px-3 py-2 text-right text-zinc-400">
                      {row.original.sharpe.toFixed(2)}
                    </td>
                    <td className={`px-3 py-2 text-right ${row.inverse ? tone(row.inverse.cagr, 0) : "text-zinc-600"}`}>
                      {row.inverse ? pct(row.inverse.cagr) : "—"}
                    </td>
                    <td className="px-3 py-2 text-right text-rose-200/80">
                      {row.inverse ? pct(-row.inverse.dd) : "—"}
                    </td>
                    <td className="px-3 py-2 text-right text-zinc-400">
                      {row.inverse ? row.inverse.sharpe.toFixed(2) : "—"}
                    </td>
                    <td className="px-3 py-2 text-zinc-500">{verdict(row)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>

        <Section
          eyebrow="Above TQQQ"
          title="The outperformers: inverting them destroys the edge"
          note="These strategies beat TQQQ on the default timeline. Their inverse is shown for completeness, not as a candidate."
        >
          <div className="max-h-[520px] overflow-auto rounded-xl border border-white/[0.06]">
            <table className="w-full min-w-[980px] text-left text-[12px]">
              <thead className="sticky top-0 bg-[#0b0d10] text-[9px] uppercase tracking-[0.12em] text-zinc-600">
                <tr>
                  <th className="px-3 py-2">Strategy</th>
                  <th className="px-3 py-2 text-right">Original CAGR</th>
                  <th className="px-3 py-2 text-right">Original DD</th>
                  <th className="px-3 py-2 text-right">Original Sharpe</th>
                  <th className="px-3 py-2 text-right">Inverse CAGR</th>
                  <th className="px-3 py-2 text-right">Inverse DD</th>
                  <th className="px-3 py-2 text-right">Inverse Sharpe</th>
                  <th className="px-3 py-2">Result</th>
                </tr>
              </thead>
              <tbody>
                {data.above_tqqq.map((row) => (
                  <tr key={row.slug} className="border-t border-white/[0.06]">
                    <td className="px-3 py-2 text-zinc-200">
                      <a href={withBase(`/strategies/${row.slug}`)} className="hover:text-emerald-200">
                        {row.name}
                      </a>
                    </td>
                    <td className="px-3 py-2 text-right text-emerald-200">{pct(row.original.cagr)}</td>
                    <td className="px-3 py-2 text-right text-rose-200/80">{pct(-row.original.dd)}</td>
                    <td className="px-3 py-2 text-right text-zinc-400">
                      {row.original.sharpe.toFixed(2)}
                    </td>
                    <td className="px-3 py-2 text-right text-rose-200">
                      {row.inverse ? pct(row.inverse.cagr) : "—"}
                    </td>
                    <td className="px-3 py-2 text-right text-rose-200/80">
                      {row.inverse ? pct(-row.inverse.dd) : "—"}
                    </td>
                    <td className="px-3 py-2 text-right text-zinc-400">
                      {row.inverse ? row.inverse.sharpe.toFixed(2) : "—"}
                    </td>
                    <td className="px-3 py-2 text-zinc-500">{verdict(row)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>

        <Section
          eyebrow="Method"
          title="What “invert” means here"
          note="One long-only signal complement; no shorting, borrow or leverage beyond TQQQ."
        >
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
              <div className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                Signal complement
              </div>
              <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
                When the original holds any QQQ/TQQQ risk, the inverse holds BIL. When the original
                is all cash/BIL, the inverse holds TQQQ. For a 3-column book,{" "}
                <code>risk = w_QQQ + w_TQQQ</code>, then{" "}
                <code>w_TQQQ = 1 − risk</code>, <code>w_BIL = risk</code>, <code>w_QQQ = 0</code>.
              </p>
            </div>
            <div className="rounded-xl border border-white/[0.06] bg-white/[0.015] p-4">
              <div className="text-[10px] uppercase tracking-[0.12em] text-zinc-500">
                Same execution
              </div>
              <p className="mt-2 text-[12.5px] leading-relaxed text-zinc-300">
                Same next-open fills, 2% rebalance band and 1 bp cost as the library. The inverse is
                a diagnostic, not a recommendation.
              </p>
            </div>
          </div>
          <p className="mt-4 max-w-4xl text-[12.5px] leading-relaxed text-zinc-400">
            Result: {data.summary.improved} of {data.summary.tested} inverses improve on their
            original, but only {data.summary.inverse_above_tqqq} clears TQQQ. That one exception is
            the candidate above; the other {data.summary.below_tqqq - 1} below-TQQQ inverses are
            below the bar or carry an explosive-inverse artifact. Flipping a loser is usually not a
            free lunch.
          </p>
        </Section>

        <div className="mt-8 flex flex-wrap gap-2">
          <a
            href={withBase("/strategies")}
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

function BenchCard({ name, stat }: { name: string; stat: Stat }) {
  return (
    <div className="panel-soft p-4">
      <div className="text-[10px] uppercase tracking-[0.14em] text-zinc-500">{name}</div>
      <div className="mt-3 grid grid-cols-3 gap-3">
        <Mini label="CAGR" value={pct(stat.cagr)} tone="text-emerald-200" />
        <Mini label="Max DD" value={pct(-stat.dd)} tone="text-rose-200" />
        <Mini label="Sharpe" value={stat.sharpe.toFixed(2)} tone="text-zinc-200" />
      </div>
    </div>
  );
}

function Mini({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div>
      <div className="text-[9px] uppercase tracking-[0.12em] text-zinc-600">{label}</div>
      <div className={`tabular mt-1 text-[15px] font-medium ${tone}`}>{value}</div>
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
