import { DataTable, RowHead, Th } from "./daytrade-ui";

type Source = { label: string; url: string };
type Formula = { name: string; formula: string; notes: string; sources: Source[]; only?: "library" | "daytrade" };

const doi = (label: string, id: string): Source => ({ label, url: `https://doi.org/${id}` });

const FORMULAS: Formula[] = [
  {
    name: "CAGR",
    formula: "(end / start)^(1 / years) − 1",
    notes: "Compound growth, by definition. Years are calendar days / 365.25.",
    sources: [],
    only: "library",
  },
  {
    name: "CAGR",
    formula: "(end / start)^(252 / sessions) − 1",
    notes: "Compound growth, by definition, with 252 sessions to a year.",
    sources: [],
    only: "daytrade",
  },
  {
    name: "Max drawdown",
    formula: "max over t of 1 − value(t) / highest value up to t",
    notes: "By definition. Uses daily closes, so a drop within a day can be deeper.",
    sources: [],
  },
  {
    name: "Sharpe ratio",
    formula: "mean(r) / sd(r) × √252",
    notes:
      "r is the daily return. The T-bill rate is not subtracted, which flatters strategies that hold a lot of T-bills. √252 assumes each day's return is independent of the last.",
    sources: [
      doi("Sharpe (1994)", "10.3905/jpm.1994.409501"),
      doi("Lo (2002), on √252", "10.2469/faj.v58.n4.2453"),
    ],
  },
  {
    name: "3x fund, daily reset",
    formula: "ln(fund) ≈ 3 × ln(index) − 3 × σ² × T",
    notes:
      "Why TQQQ falls behind three times QQQ in choppy markets. σ² × T is the index's variance over the period. Before fees and borrowing costs. The general form is ½ × L × (L − 1) × σ² × T with L = 3.",
    sources: [doi("Avellaneda & Zhang (2010)", "10.1137/090760805")],
    only: "library",
  },
  {
    name: "Price impact",
    formula: "σ × √(order / daily volume)",
    notes:
      "How far our own order moves the price. σ and volume are the last 20 days' values. The law has a constant close to 1 that differs by market; it is set to 1 here, not measured.",
    sources: [doi("Tóth et al. (2011)", "10.1103/PhysRevX.1.021006")],
    only: "daytrade",
  },
  {
    name: "Chance against QQQ",
    formula: "share of resamples with Sharpe(rule) ≤ Sharpe(QQQ)",
    notes: "Days are resampled in blocks of 20, for the rule and QQQ together, so calm and wild stretches stay whole.",
    sources: [
      doi("Künsch (1989)", "10.1214/aos/1176347265"),
      doi("Ledoit & Wolf (2008)", "10.1016/j.jempfin.2008.03.002"),
    ],
    only: "daytrade",
  },
  {
    name: "Luck",
    formula: "share of resamples with max t(worthless rules) ≥ t(rule)",
    notes:
      "t is the average daily return a rule adds to QQQ divided by its standard error. Each rule's average is set to zero and the days are resampled 10 at a time.",
    sources: [
      doi("White (2000)", "10.1111/1468-0262.00152"),
      doi("Hansen (2005)", "10.1198/073500105000000063"),
    ],
    only: "daytrade",
  },
  {
    name: "Deflated Sharpe",
    formula: "Φ( (S − S*) × √(T − 1) / √(1 − skew × S + (kurtosis − 1) / 4 × S²) )",
    notes:
      "S is the daily Sharpe ratio over T days and S* the best one expected from N worthless tries: ((1 − γ) × Φ⁻¹(1 − 1/N) + γ × Φ⁻¹(1 − 1/(N e))) / √T, with γ = 0.5772. The paper measures how much the tries differ; here that variance is assumed to be 1/T.",
    sources: [doi("Bailey & López de Prado (2014)", "10.3905/jpm.2014.40.5.094")],
    only: "daytrade",
  },
];

/** Every calculation behind the published numbers, with its assumptions and the paper it comes from. */
export function FormulaTable({ section }: { section: "library" | "daytrade" }) {
  return (
    <DataTable label="Formulas and their sources" minWidth="min-w-[760px]">
      <thead>
        <tr>
          <Th left>Number</Th>
          <Th left>Formula</Th>
          <Th left>Meaning and assumptions</Th>
          <Th left>Source</Th>
        </tr>
      </thead>
      <tbody>
        {FORMULAS.filter((row) => !row.only || row.only === section).map((row) => (
          <tr key={row.name} className="border-t border-white/[0.06] align-top">
            <RowHead>{row.name}</RowHead>
            <td className="w-[30%] px-3 py-2 font-mono text-[11px] leading-relaxed text-zinc-200">{row.formula}</td>
            <td className="px-3 py-2 text-[11.5px] leading-relaxed text-zinc-400">{row.notes}</td>
            <td className="w-[18%] px-3 py-2 text-[11px] leading-relaxed">
              {row.sources.length === 0 ? <span className="text-zinc-500">Definition</span> : null}
              {row.sources.map((source) => (
                <a
                  key={source.url}
                  href={source.url}
                  target="_blank"
                  rel="noreferrer"
                  className="block text-sky-300 transition hover:text-sky-200"
                >
                  {source.label}
                </a>
              ))}
            </td>
          </tr>
        ))}
      </tbody>
    </DataTable>
  );
}
