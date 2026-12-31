export type SeriesPoint = {
  date: string;
  strategy: number;
  qqq: number | null;
  drawdown: number;
  qqqDrawdown: number | null;
};

export type YearRow = {
  year: number;
  strategy: number;
  qqq: number | null;
  diff: number | null;
  days: number;
};

export type Metrics = {
  cagr: number;
  totalReturn: number;
  benchmarkCagr: number | null;
  excess: number | null;
  maxDrawdown: number;
  benchmarkMaxDrawdown: number | null;
  sharpe: number;
  volatility: number;
  sortino: number;
  calmar: number;
  startEquity: number;
  endEquity: number;
  closedTrades: number;
  wins: number;
  losses: number;
  flat: number;
  winRate: number;
  profitFactor: number;
  avgTradePnl: number;
  fills: number;
  turnover: number;
  longExposure: number;
  shortExposure: number;
  years: number;
  buyHoldReturn: number;
  buyHoldDrawdown: number;
};

export type Params = {
  kind: string;
  index?: string;
  riskAsset?: string;
  leverage?: number;
  safeAsset?: string;
  smaDays?: number;
  targetVol?: number;
  volDays?: number;
  rebalanceBand?: number;
  /** Custom-lab additions. The bot strategies leave these undefined. */
  symbols?: string[];
  slippageBps?: number;
};

export type PerformanceData = {
  name: string;
  benchmark: string;
  synthetic: boolean;
  timeframe: string;
  start: string;
  end: string;
  params: Params;
  metrics: Metrics;
  series: SeriesPoint[];
  yearly: YearRow[];
  trades: number[];
};
