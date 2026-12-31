// Shape of public/data/daytrade/*.json, written by research/daytrade/export.py.

export type PeriodId = "dev" | "holdout" | "full";

export const PERIOD_LABEL: Record<PeriodId, string> = {
  dev: "Development",
  holdout: "Holdout",
  full: "Full record",
};

export const PERIOD_IDS: PeriodId[] = ["dev", "holdout", "full"];

/** Returns are fractions, max_dd is positive, *_bp are basis points. Trade fields are absent without trades. */
export type DayStats = {
  cagr: number;
  total: number;
  max_dd: number;
  sharpe: number;
  vol: number;
  tstat: number;
  days: number;
  days_traded: number;
  trades: number;
  win_day: number;
  win_rate?: number;
  avg_gross_bp?: number;
  avg_net_bp?: number;
  profit_factor?: number | null;
  avg_hold_min?: number;
  turnover_per_day?: number;
  long_share?: number;
};

export type CostStats = Record<string, DayStats>;

export type DayTests = {
  bootstrap_p: number;
  deflated_sharpe: number;
  corr_qqq: number;
  breakeven_cost_bps: number | null;
  placebo: Record<string, { draws: number; mean_sharpe: number; max_sharpe: number; mean_gross_bp: number; sd_gross_bp: number }>;
};

type Benchmarks = Partial<Record<PeriodId, Record<string, DayStats>>>;

export type DayRow = {
  slug: string;
  name: string;
  tagline: string;
  family: string;
  /** Higher return and Sharpe than holding QQQ with no deeper drawdown, per period, at the headline cost. */
  beats_qqq: Partial<Record<PeriodId, boolean>>;
  verdict: string;
  periods: Partial<Record<PeriodId, CostStats>>;
  tests: DayTests;
  spark: number[];
};

type Growth = { cagr: number; sharpe: number; max_dd: number };

export type Overlay = {
  start: string;
  end: string;
  rules: (Growth & { rule: string; double_cost_cagr: number; sides_a_day: number; passed: boolean })[];
  rows: { name: string; periods: Record<string, Growth>; beats: string[]; yearly: Record<string, number> }[];
};

export type SwitchPeriod = {
  main: Growth;
  "10k": Growth;
  "1m": Growth;
  same_exposure: Growth;
  strict2x: Growth;
  worst_seed: Growth;
  flat2: Growth;
  flat3: Growth;
  qqq: Growth;
  after_tax: number;
  qqq_after_tax: number;
  chance: number;
  /** Chance that the best of all the rules, if none worked, would add as much. */
  luck: number;
  t_added: number;
  exposure: number;
  without_best_10: number;
  beats: boolean;
};

/** A day-trade rule that sets how much QQQ to own during the session; QQQ is held every night. From research/daytrade/records.py. */
export type SwitchStrategy = {
  slug: string;
  name: string;
  tagline: string;
  origin: string;
  rules: string[];
  why: string;
  falsify: string[];
  caveat: string;
  sources: { title: string; url: string | null; role: string; claim: string; limit: string }[];
  beats: boolean;
  sides_a_day: number;
  periods: Record<string, SwitchPeriod>;
  yearly: Record<string, [number, number]>;
  corr: Record<string, number>;
  curve: SwitchCurve;
  /** Sessions after the research data ended, added by the daily job. Null before the first one. */
  live: {
    from: string;
    sessions: number;
    strategy: { total: number; max_dd: number };
    qqq: { total: number; max_dd: number };
    better_days: number;
    traded_days: number;
  } | null;
  last: { date: string; strategy: number; qqq: number; did: string } | null;
};
export type SwitchCurve = { dates: string[]; equity: number[]; qqq: number[] };
export type SwitchIndex = {
  variants_tried: number;
  account: number;
  /** Last session shown, and the last one the research used. */
  asOf: string;
  research_end: string;
  rows: SwitchStrategy[];
};

export const SWITCH_RANGES = ["All", "5Y", "3Y", "1Y", "3M", "New"] as const;
export type SwitchRangeId = (typeof SWITCH_RANGES)[number];

/** Index of the last close before the range, which is the $100 starting point. "New" is everything after the research data. */
export function rangeStart(dates: string[], range: SwitchRangeId, researchEnd: string): number {
  if (range === "All") return -1;
  let from = researchEnd;
  if (range !== "New") {
    const day = new Date(`${dates[dates.length - 1]}T00:00:00Z`);
    if (range === "3M") day.setUTCMonth(day.getUTCMonth() - 3);
    else day.setUTCFullYear(day.getUTCFullYear() - Number(range[0]));
    from = day.toISOString().slice(0, 10);
  }
  const next = dates.findIndex((date) => date > from);
  return next < 0 ? dates.length - 1 : next - 1;
}

export type DayIndex = {
  costs: number[];
  headline_cost_bps: number;
  dev: [string, string];
  holdout: [string, string];
  full: [string, string];
  main_period: PeriodId;
  variants_tried: number;
  benchmarks: Benchmarks;
  data: {
    first: string;
    last: string;
    sessions: number;
    symbols_with_prices: number;
    member_day_coverage: number;
    coverage_by_year: Record<string, number>;
    missing_member_days: Record<string, number>;
  };
  strategies: DayRow[];
  /** The day-trade rule added to something held around the clock (research/daytrade/multi.py). */
  overlay: Overlay;
  spark_dates: string[];
  spark_qqq: number[];
};

export type Slice = { key: string; trades: number; avg_net_bp: number; pnl: number };

export type DayDetail = {
  slug: string;
  meta: {
    name: string;
    tagline: string;
    family: string;
    hypothesis: string;
    rules: string[];
    sources: { title: string; url?: string }[];
  };
  params: Record<string, number>;
  variants_tried: number;
  trials_deflated: number;
  max_gross: number;
  beats_qqq: Partial<Record<PeriodId, boolean>>;
  headline_cost_bps: number;
  periods: Partial<Record<PeriodId, { start: string; end: string; costs: CostStats }>>;
  benchmarks: Benchmarks;
  tests: DayTests;
  subperiods: Record<string, DayStats>;
  neighbours: {
    param: string;
    value: number;
    chosen: boolean;
    cagr: number;
    sharpe: number;
    max_dd: number;
    trades: number;
    avg_net_bp: number | null;
  }[];
  yearly: { year: number; ret: number; sharpe: number; max_dd: number }[];
  /** Empty when the strategy never traded. */
  breakdown: Partial<{
    exit: Slice[];
    side: Slice[];
    entry_time: Slice[];
    best_symbols: Slice[];
    worst_symbols: Slice[];
    symbols_traded: number;
    total_pnl: number;
    ret_without_best_10_days: number;
  }>;
  curve: { dates: string[]; equity: number[]; qqq: number[] };
  verdict: string;
  report: string;
  code: string;
};

export type LabStrategy = {
  slug: string;
  name: string;
  tagline: string;
  params: Record<string, number>;
  /** Dates a rerun may use. The last is the end of the development period until the holdout has been run. */
  firstDate: string;
  lastDate: string;
  /** "switch" holds QQQ overnight and has modelled costs, so its cost field is an extra; "session" is flat overnight. */
  kind: "switch" | "session";
  cost: number;
};

/** What the lab may change for a session switch, as in research/daytrade/run_switch.py. The rules themselves are fixed. */
export const SWITCH_LAB = { params: { account: 100_000, late: 0 }, limits: { account: [1_000, 10_000_000], late: [0, 60] }, firstDate: "2017-01-03" } as const;

export const HOLDOUT_NOT_RUN = "holdout not run";

const VERDICTS: Record<string, { label: string; tone: "green" | "amber" | "red" | "neutral" }> = {
  survives: { label: "Survives", tone: "green" },
  marginal: { label: "Marginal", tone: "amber" },
  fails: { label: "Fails", tone: "red" },
  [HOLDOUT_NOT_RUN]: { label: "Holdout not run", tone: "neutral" },
};

export const verdictInfo = (verdict: string) => VERDICTS[verdict] ?? { label: verdict, tone: "neutral" as const };

/** Reruns stay inside the development period until a strategy's one holdout run is published. */
export const lastRerunDate = (index: DayIndex, row: DayRow) => (row.periods.holdout ? index.full[1] : index.dev[1]);

/** "stop_atr" -> "stop atr" */
export const paramLabel = (key: string) =>
  key === "account" ? "Account ($)" : key === "late" ? "Orders late (minutes)" : key.replace(/_/g, " ");
