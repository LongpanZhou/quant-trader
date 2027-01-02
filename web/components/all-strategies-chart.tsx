"use client";

import {
  memo,
  useEffect,
  useMemo,
  useRef,
  useState,
  type MouseEvent,
  type PointerEvent,
} from "react";
import { useSearchParams } from "next/navigation";
import {
  Brush,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { withBase } from "@/lib/base-path";
import { downsampleKeeping, formatSeriesDate, pct } from "@/lib/format";
import { versioned } from "@/lib/manifest";
import { useManifest } from "./manifest-provider";

type Curve = {
  id: string;
  name: string;
  color: string;
  values: (number | null)[];
  default_values?: (number | null)[];
};

type Metric = {
  id: string;
  name: string;
  cagr: number;
  dd: number;
  sharpe: number;
  benchmark: boolean;
  family?: string;
  family_winner?: boolean;
  /** Failed the screening (research/strategies/SCREEN.json): off the chart until asked for. */
  archived?: boolean;
  data_from?: string;
  run_from?: string;
  hasData?: boolean;
  ruin?: { date: string; last_positive: string } | null;
  toWipeout?: boolean;
};

export type ComparePayload = {
  generated: string;
  start: string;
  end: string;
  window: string;
  dates: string[];
  series: Curve[];
  metrics: Metric[];
  note?: string;
};

/** The words and limits that differ between the long-term and the day-trading page. */
export type CompareCopy = {
  kind: string;
  /** Folder of the systems' own pages, linked from the table. */
  pages: string;
  title: string;
  costs: string;
  mapNote: string;
  tableNote: string;
  group: string;
  allGroups: string;
  /** Smallest span of the risk/return map, so that close results are not one dot. */
  frame: { dd: number; cagr: number };
};

const LONG_TERM: CompareCopy = {
  kind: "Long-term systems",
  pages: "/strategies",
  title: "Growth of $100  -  normalized  -  1 bp costs",
  costs: "1 bp costs",
  mapNote: "A system that starts later is measured from its own first day.",
  tableNote:
    "Daily curves over the selected window, 1 bp costs, same rules for every row. Before 2016 the minutes are rebuilt from daily bars, so earlier years are approximations.",
  group: "Family",
  allGroups: "All families",
  frame: { dd: 0.9, cagr: 0.8 },
};

type MarketEvent = {
  label: string;
  start: string;
  end: string;
  color: string;
  note: string;
};

// Approximate event windows, not trading-day returns. The chart maps each
// boundary to the nearest session in the selected range.
const MARKET_EVENTS: MarketEvent[] = [
  {
    label: "Dot-com crash",
    start: "2000-03-10",
    end: "2002-10-09",
    color: "#f87171",
    note: "Nasdaq-100 peaked in March 2000 and fell about 83% by October 2002; a 3x daily fund would have lost over 99%. TQQQ itself started in 2010.",
  },
  {
    label: "9/11",
    start: "2001-09-11",
    end: "2001-09-21",
    color: "#fb923c",
    note: "US markets closed for four sessions; the reopening selloff extended the dot-com bear market.",
  },
  {
    label: "Iraq War",
    start: "2003-03-20",
    end: "2003-05-01",
    color: "#fbbf24",
    note: "US-led invasion of Iraq; oil and defense volatility rose during the major-combat phase.",
  },
  {
    label: "GFC",
    start: "2007-10-09",
    end: "2009-03-09",
    color: "#f87171",
    note: "Global financial crisis; Lehman failed in September 2008 and the S&P 500 fell about 57% peak-to-trough.",
  },
  {
    label: "Euro crisis",
    start: "2010-04-23",
    end: "2012-09-06",
    color: "#60a5fa",
    note: "Greek and European sovereign-debt crisis; periphery yields spiked and the euro fell.",
  },
  {
    label: "Flash crash",
    start: "2010-05-06",
    end: "2010-05-07",
    color: "#fbbf24",
    note: "The Dow fell about 9% intraday on 2010-05-06 and recovered; liquidity briefly vanished.",
  },
  {
    label: "US downgrade",
    start: "2011-07-22",
    end: "2011-10-03",
    color: "#60a5fa",
    note: "S&P cut the US credit rating on 2011-08-05; equities and Treasury yields swung violently.",
  },
  {
    label: "China selloff",
    start: "2015-08-10",
    end: "2016-02-11",
    color: "#fbbf24",
    note: "August 2015 yuan devaluation and China growth scare; global equities sold off.",
  },
  {
    label: "Brexit",
    start: "2016-06-23",
    end: "2016-06-27",
    color: "#fb923c",
    note: "The UK voted to leave the EU on 2016-06-23; sterling and European equities fell.",
  },
  {
    label: "Q4 2018",
    start: "2018-09-20",
    end: "2018-12-24",
    color: "#fbbf24",
    note: "Fed tightening and trade-war fears; the S&P 500 fell about 20% from its September peak.",
  },
  {
    label: "COVID crash",
    start: "2020-02-19",
    end: "2020-03-23",
    color: "#f87171",
    note: "Pandemic shutdown; the S&P 500 fell about 34% in 33 days.",
  },
  {
    label: "Oil price war",
    start: "2020-03-06",
    end: "2020-04-20",
    color: "#fbbf24",
    note: "Saudi-Russia price war; WTI briefly went negative on 2020-04-20.",
  },
  {
    label: "Crypto boom",
    start: "2020-03-23",
    end: "2021-11-10",
    color: "#34d399",
    note: "Bitcoin and crypto assets rallied from the COVID low into November 2021.",
  },
  {
    label: "Crypto winter",
    start: "2021-11-10",
    end: "2022-11-21",
    color: "#c084fc",
    note: "Terra and FTX failures drove a deep crypto deleveraging and bear market.",
  },
  {
    label: "2022 bear",
    start: "2022-01-03",
    end: "2022-10-12",
    color: "#f87171",
    note: "Inflation and Fed hikes; the Nasdaq-100 fell about 33% in 2022.",
  },
  {
    label: "Russia-Ukraine",
    start: "2022-02-24",
    end: "2022-03-08",
    color: "#fb923c",
    note: "Russia invaded Ukraine on 2022-02-24; energy and commodity prices spiked.",
  },
  {
    label: "2023 banks",
    start: "2023-03-08",
    end: "2023-03-20",
    color: "#f472b6",
    note: "SVB and Signature Bank failed; regional-bank stress and rate volatility spiked.",
  },
  {
    label: "Yen carry",
    start: "2024-07-31",
    end: "2024-08-05",
    color: "#60a5fa",
    note: "A BoJ hike and yen surge unwound carry trades; global equities fell sharply.",
  },
  {
    label: "2025 tariffs",
    start: "2025-04-02",
    end: "2025-04-08",
    color: "#fb923c",
    note: "US tariff announcement and retaliation; a sharp global risk-off move.",
  },
  {
    label: "Iran-Israel",
    start: "2025-06-13",
    end: "2025-06-24",
    color: "#f87171",
    note: "June 2025 Iran-Israel conflict; oil and defense volatility rose.",
  },
];

function CompareTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  const rows = [...payload]
    .filter((item: any) => item.value != null)
    .sort((a: any, b: any) => b.value - a.value);
  return (
    <div className="min-w-[220px] rounded-xl border border-white/10 bg-[#0b0d10]/95 p-3 text-[11px] shadow-2xl backdrop-blur">
      <div className="mb-2 text-zinc-500">{formatSeriesDate(String(label))}</div>
      <div className="space-y-1.5">
        {rows.map((item: any) => (
          <div key={item.dataKey} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-zinc-400">
              <span
                className="h-1.5 w-1.5 rounded-full"
                style={{ background: item.color ?? item.stroke }}
              />
              {item.name}
            </span>
            <span className="font-medium text-zinc-100">${Number(item.value).toFixed(1)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ScatterPlot({
  metrics,
  colors,
  hoveredId,
  onHoverId,
  frame,
  returnLabel,
  label,
}: {
  frame: CompareCopy["frame"];
  returnLabel: string;
  label: string;
  metrics: Metric[];
  colors: Record<string, string>;
  hoveredId: string | null;
  onHoverId: (id: string | null) => void;
}) {
  const xField = "dd";
  const yField = "cagr";
  // Square drawing area: the SVG keeps a 1:1 box at any page width, so the plot
  // never stretches and the pointer maps to data the same way on both axes.
  const width = 520;
  const height = 520;
  const left = 56;
  const right = 18;
  const top = 18;
  const bottom = 44;
  const plotW = width - left - right;
  const plotH = height - top - bottom;
  const cagrs = metrics.map((metric) => metric.cagr).filter((value) => Number.isFinite(value));
  const dds = metrics.map((metric) => metric.dd).filter((value) => Number.isFinite(value));
  const dataMin = cagrs.length ? Math.min(...cagrs) : -0.1;
  const dataMax = cagrs.length ? Math.max(...cagrs) : 0.8;
  // CAGR cannot be below -100%; keep the wiped-out point visible without
  // inventing a -105% axis.
  const yFloor = Math.max(-1.0, Math.min(-0.1, dataMin - 0.05));
  const yCeil = Math.max(frame.cagr, dataMax + 0.05);
  // A wiped-out strategy has a 100% drawdown: keep it inside the frame.
  const xCeil = Math.max(frame.dd, (dds.length ? Math.max(...dds) : 0) + 0.05);
  const home = { x0: 0, x1: xCeil, y0: yFloor, y1: yCeil };
  const [view, setView] = useState(home);
  const [hover, setHover] = useState<{ metric: Metric; x: number; y: number } | null>(null);
  const [dragging, setDragging] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);
  const viewRef = useRef(view);
  viewRef.current = view;
  const dragRef = useRef<
    { x0: number; x1: number; y0: number; y1: number; mx: number; my: number; id: number } | null
  >(null);

  useEffect(() => {
    setView({ x0: 0, x1: xCeil, y0: yFloor, y1: yCeil });
  }, [xCeil, yFloor, yCeil]);

  const clampView = (next: { x0: number; x1: number; y0: number; y1: number }) => {
    const minSpan = 0.04;
    const spanX = Math.min(xCeil, Math.max(minSpan, next.x1 - next.x0));
    const spanY = Math.min(yCeil - yFloor, Math.max(minSpan, next.y1 - next.y0));
    const x0 = Math.min(Math.max(0, next.x0), xCeil - spanX);
    const y0 = Math.min(Math.max(yFloor, next.y0), yCeil - spanY);
    return { x0, x1: x0 + spanX, y0, y1: y0 + spanY };
  };

  // Screen pixels to SVG units (the box is square, so one factor covers both axes).
  const unitsPerPixel = () => {
    const rect = boxRef.current?.getBoundingClientRect();
    return rect && rect.width > 0 ? width / rect.width : 1;
  };

  const sx = (value: number) => left + ((value - view.x0) / (view.x1 - view.x0)) * plotW;
  const sy = (value: number) => height - bottom - ((value - view.y0) / (view.y1 - view.y0)) * plotH;
  const xTicks = Array.from({ length: 5 }, (_, i) => view.x0 + (i / 4) * (view.x1 - view.x0));
  const yTicks = Array.from({ length: 5 }, (_, i) => view.y0 + (i / 4) * (view.y1 - view.y0));
  const color = (metric: Metric) =>
    colors[metric.id] ?? (metric.benchmark ? "#71717a" : "#9ae6a5");

  const track = (metric: Metric, event: MouseEvent<SVGCircleElement>) => {
    if (dragRef.current) return;
    const rect = boxRef.current?.getBoundingClientRect();
    if (!rect) return;
    onHoverId(metric.id);
    setHover({ metric, x: event.clientX - rect.left, y: event.clientY - rect.top });
  };
  const clear = () => {
    setHover(null);
    onHoverId(null);
  };

  const zoom = (factor: number) => {
    const cx = (view.x0 + view.x1) / 2;
    const cy = (view.y0 + view.y1) / 2;
    const halfX = ((view.x1 - view.x0) * factor) / 2;
    const halfY = ((view.y1 - view.y0) * factor) / 2;
    setView(clampView({ x0: cx - halfX, x1: cx + halfX, y0: cy - halfY, y1: cy + halfY }));
  };

  useEffect(() => {
    const node = boxRef.current;
    if (!node) return;
    const handler = (event: WheelEvent) => {
      event.preventDefault();
      const rect = node.getBoundingClientRect();
      const v = viewRef.current;
      // Zoom around the point under the cursor, measured inside the plot area.
      const k = rect.width > 0 ? width / rect.width : 1;
      const mx = Math.min(1, Math.max(0, ((event.clientX - rect.left) * k - left) / plotW));
      const my = Math.min(1, Math.max(0, ((event.clientY - rect.top) * k - top) / plotH));
      const px = v.x0 + mx * (v.x1 - v.x0);
      const py = v.y1 - my * (v.y1 - v.y0);
      const factor = event.deltaY > 0 ? 1.2 : 0.84;
      setView(
        clampView({
          x0: px - (px - v.x0) * factor,
          x1: px + (v.x1 - px) * factor,
          y0: py - (py - v.y0) * factor,
          y1: py + (v.y1 - py) * factor,
        }),
      );
    };
    node.addEventListener("wheel", handler, { passive: false });
    return () => node.removeEventListener("wheel", handler);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [xCeil, yFloor, yCeil]);

  // Pointer capture keeps the drag going when the cursor leaves the chart, and
  // preventDefault stops the browser from selecting page text while dragging.
  const onPointerDown = (event: PointerEvent<SVGSVGElement>) => {
    if (event.button !== 0) return;
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = { ...view, mx: event.clientX, my: event.clientY, id: event.pointerId };
    setDragging(true);
    setHover(null);
  };

  const onPointerMove = (event: PointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag || drag.id !== event.pointerId) return;
    const k = unitsPerPixel();
    const dx = (((event.clientX - drag.mx) * k) / plotW) * (drag.x1 - drag.x0);
    const dy = (((event.clientY - drag.my) * k) / plotH) * (drag.y1 - drag.y0);
    setView(
      clampView({
        x0: drag.x0 - dx,
        x1: drag.x1 - dx,
        y0: drag.y0 + dy,
        y1: drag.y1 + dy,
      }),
    );
  };

  const endDrag = (event: PointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag || drag.id !== event.pointerId) return;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    dragRef.current = null;
    setDragging(false);
  };

  const clipId = "scatter-clip";

  return (
    <div className="select-none">
      <div
        ref={boxRef}
        className="relative mx-auto aspect-square w-full max-w-[560px]"
        onMouseLeave={() => {
          if (!dragRef.current) clear();
        }}
      >
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className={`h-full w-full ${dragging ? "cursor-grabbing" : "cursor-grab"}`}
          style={{ touchAction: "none" }}
          role="img"
          aria-label={`Risk return map: ${label}`}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onDoubleClick={() => setView(home)}
        >
          <defs>
            <clipPath id={clipId}>
              <rect x={left} y={top} width={width - left - right} height={height - top - bottom} />
            </clipPath>
          </defs>
          {xTicks.map((tick, index) => (
            <g key={`x-${index}`}>
              <line
                x1={sx(tick)}
                x2={sx(tick)}
                y1={top}
                y2={height - bottom}
                stroke="#22262c"
                strokeDasharray="4 6"
              />
              <text
                x={sx(tick)}
                y={height - 16}
                textAnchor="middle"
                fill="#9aa1ab"
                fontSize="12"
              >
                {Math.round(tick * 100)}%
              </text>
            </g>
          ))}
          {yTicks.map((tick, index) => (
            <g key={`y-${index}`}>
              <line
                x1={left}
                x2={width - right}
                y1={sy(tick)}
                y2={sy(tick)}
                stroke="#22262c"
                strokeDasharray="4 6"
              />
              <text x={left - 8} y={sy(tick) + 3} textAnchor="end" fill="#9aa1ab" fontSize="12">
                {Math.round(tick * 100)}%
              </text>
            </g>
          ))}
          <g clipPath={`url(#${clipId})`}>
            {metrics.map((metric) => {
              const active = hoveredId === metric.id;
              const dimmed = hoveredId !== null && !active;
              return (
                <g key={metric.id}>
                  <circle
                    cx={sx(metric[xField])}
                    cy={sy(metric[yField])}
                    r={active ? 6 : 4.5}
                    fill={color(metric)}
                    fillOpacity={dimmed ? 0.16 : active ? 1 : 0.9}
                    stroke={active ? "#f4f4f5" : "#08090b"}
                    strokeWidth={active ? 1.8 : 1.2}
                    onMouseEnter={(event) => track(metric, event)}
                    onMouseMove={(event) => track(metric, event)}
                    onMouseLeave={clear}
                    aria-label={`${metric.name}: ${pct(metric[yField])} ${returnLabel}, ${pct(metric[xField])} drawdown`}
                  >
                    <title>
                      {`${metric.name}: ${pct(metric[yField])} ${returnLabel}  -  ${pct(metric[xField])} DD`}
                    </title>
                  </circle>
                </g>
              );
            })}
          </g>
          <text
            x={(left + width - right) / 2}
            y={height - 2}
            textAnchor="middle"
            fill="#9aa1ab"
            fontSize="12"
          >
            Max drawdown
          </text>
          <text
            x={14}
            y={top + (height - top - bottom) / 2}
            textAnchor="middle"
            fill="#9aa1ab"
            fontSize="12"
            transform={`rotate(-90 14 ${top + (height - top - bottom) / 2})`}
          >
            {returnLabel}
          </text>
        </svg>

        <div className="absolute right-1 top-1 z-10 flex items-center gap-1 rounded-lg border border-white/10 bg-[#08090b]/90 p-0.5 backdrop-blur">
          <button
            onClick={() => zoom(0.8)}
            className="rounded px-2 py-1 text-[12px] text-zinc-300 transition hover:bg-white/10 hover:text-white"
            aria-label="Zoom in"
          >
            +
          </button>
          <button
            onClick={() => zoom(1.25)}
            className="rounded px-2 py-1 text-[12px] text-zinc-300 transition hover:bg-white/10 hover:text-white"
            aria-label="Zoom out"
          >
            -
          </button>
          <button
            onClick={() => setView(home)}
            className="rounded px-2 py-1 text-[9px] uppercase tracking-[0.1em] text-zinc-500 transition hover:bg-white/10 hover:text-zinc-200"
            aria-label="Reset zoom"
          >
            Reset
          </button>
        </div>

        {hover ? (
          <div
            className="pointer-events-none absolute z-50 w-[230px] rounded-xl border border-white/10 bg-[#0b0d10]/95 p-3 shadow-2xl backdrop-blur"
            style={{
              left: Math.max(
                8,
                Math.min(hover.x + 14, (boxRef.current?.clientWidth ?? 560) - 238),
              ),
              top: Math.max(8, Math.min(hover.y - 10, (boxRef.current?.clientHeight ?? 560) - 110)),
            }}
          >
            <div className="text-[12px] font-medium leading-snug text-zinc-100">
              {hover.metric.name}
            </div>
            <div className="mt-1 text-[10px] uppercase tracking-[0.12em] text-zinc-500">
              selected range
            </div>
            <div className="mt-2 flex gap-3 text-[11px]">
              <span className={hover.metric[yField] < 0 ? "text-rose-200" : "text-emerald-200"}>{pct(hover.metric[yField])} {returnLabel}</span>
              <span className="text-rose-200">{pct(hover.metric[xField])} DD</span>
            </div>
          </div>
        ) : null}
      </div>
      <p className="mt-1 text-[10px] text-zinc-500">
        Scroll to zoom  -  drag to pan  -  double-click to reset  -  hover for metrics
      </p>
    </div>
  );
}

// The 48-curve chart is the expensive part of this page: any prop change makes
// Recharts recompute axes and points for every series. It is memoized on the
// data, the visible set and the scale only. Hover highlighting is done with CSS
// (see hoverStyle below), so hovering a legend chip, table row or scatter dot
// never re-renders it.
const CompareLines = memo(function CompareLines({
  rows,
  ticks,
  visible,
  scale,
  events,
  hoveredEvent,
  onHoverEvent,
  tickLabel,
}: {
  tickLabel: (date: string) => string;
  rows: Record<string, string | number | null>[];
  ticks: string[];
  visible: Curve[];
  scale: "linear" | "log";
  events: MarketEvent[];
  hoveredEvent: string | null;
  onHoverEvent: (label: string | null) => void;
}) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 4, left: -8 }}>
        <CartesianGrid stroke="#22262c" strokeDasharray="4 6" vertical={false} />
        <XAxis
          dataKey="date"
          ticks={ticks}
          interval={0}
          tickFormatter={tickLabel}
          tick={{ fill: "#9aa1ab", fontSize: 12 }}
          axisLine={{ stroke: "#2a3037" }}
          tickLine={false}
        />
        <YAxis
          scale={scale}
          domain={["auto", "auto"]}
          tick={{ fill: "#9aa1ab", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(value: number) =>
            value >= 1 ? `${Math.round(value)}` : `${Number(value.toPrecision(1))}`
          }
          width={56}
        />
        <Tooltip
          content={<CompareTooltip />}
          isAnimationActive={false}
          allowEscapeViewBox={{ x: true, y: true }}
          wrapperStyle={{ zIndex: 9999, pointerEvents: "none" }}
        />
        {events.map((event) => (
          <ReferenceArea
            key={event.label}
            x1={event.start}
            x2={event.end}
            stroke={event.color}
            strokeDasharray="3 3"
            strokeOpacity={1}
            strokeWidth={event.label === hoveredEvent ? 2 : 1}
            fill={event.color}
            fillOpacity={event.label === hoveredEvent ? 0.3 : 0.12}
            ifOverflow="hidden"
            className="cursor-help"
            onMouseEnter={() => onHoverEvent(event.label)}
            onMouseLeave={() => onHoverEvent(null)}
          />
        ))}
        {visible.map((curve) => (
          <Line
            key={curve.id}
            className={`cmp-line ${lineClass(curve.id)}`}
            type="linear"
            dataKey={curve.id}
            name={curve.name}
            stroke={curve.color}
            strokeWidth={curve.id === "tqqq" ? 1.3 : 1.9}
            strokeDasharray={curve.id === "tqqq" ? "4 4" : undefined}
            dot={false}
            connectNulls
            isAnimationActive={false}
            activeDot={false}
          />
        ))}
        <Brush
          dataKey="date"
          height={26}
          stroke="#3f3f46"
          fill="#0b0d10"
          travellerWidth={8}
          tickFormatter={tickLabel}
        />
      </LineChart>
    </ResponsiveContainer>
  );
});

function lineClass(id: string) {
  return `cmp-${id.replace(/[^a-zA-Z0-9_-]/g, "_")}`;
}

function hoverStyle(id: string | null) {
  if (!id) return "";
  const own = `.cmp-chart .cmp-line.${lineClass(id)} .recharts-line-curve`;
  return `.cmp-chart .cmp-line .recharts-line-curve{stroke-opacity:.12}${own}{stroke-opacity:1;stroke-width:3}`;
}

/** One chart, risk/return map and table for a set of systems. Without a payload it loads the long-term comparison. */
export function AllStrategiesChart({ payload, copy = LONG_TERM }: { payload?: ComparePayload; copy?: CompareCopy }) {
  const [loadedData, setData] = useState<ComparePayload | null>(null);
  const [showArchived, setShowArchived] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [scale, setScale] = useState<"linear" | "log">("log");
  const [above, setAbove] = useState<"all" | "positive" | "tqqq" | "qqq">("all");
  const [family, setFamily] = useState<string>("all");
  const [hovered, setHovered] = useState<string | null>(null);
  const [hoveredEvent, setHoveredEvent] = useState<string | null>(null);
  const [rangeStart, setRangeStart] = useState("");
  const [rangeEnd, setRangeEnd] = useState("");
  const search = useSearchParams();
  const queryStart = search.get("start") ?? "";
  const queryEnd = search.get("end") ?? "";
  const manifest = useManifest();
  const defaultStart = manifest.defaultStart;

  useEffect(() => {
    if (payload) {
      setData(payload); // drawn after mounting, as the loaded data is: the chart library's ids differ on the server
      return;
    }
    fetch(versioned("/data/compare/all-long.min.json", manifest))
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((loaded: ComparePayload) => setData(loaded))
      .catch((reason) => setError(String(reason)));
  }, [manifest, payload]);

  useEffect(() => {
    if (loadedData) {
      const fallbackStart =
        loadedData.start < defaultStart && loadedData.end >= defaultStart ? defaultStart : loadedData.start;
      const start =
        queryStart && queryStart >= loadedData.start && queryStart <= loadedData.end
          ? queryStart
          : fallbackStart;
      const end = queryEnd && queryEnd >= loadedData.start && queryEnd <= loadedData.end ? queryEnd : loadedData.end;
      setRangeStart(start);
      setRangeEnd(end);
    }
  }, [loadedData, queryStart, queryEnd, defaultStart]);

  const archivedCount = loadedData?.metrics.filter((metric) => metric.archived).length ?? 0;
  const data = useMemo(() => {
    if (!loadedData || showArchived) return loadedData;
    const off = new Set(loadedData.metrics.filter((metric) => metric.archived).map((metric) => metric.id));
    if (off.size === 0) return loadedData;
    return {
      ...loadedData,
      series: loadedData.series.filter((curve) => !off.has(curve.id)),
      metrics: loadedData.metrics.filter((metric) => !off.has(metric.id)),
    };
  }, [loadedData, showArchived]);

  const view = useMemo(() => {
    if (!data) return null;
    const start = rangeStart || data.start;
    const end = rangeEnd || data.end;
    const idx = data.dates
      .map((date, index) => ({ date, index }))
      .filter((item) => item.date >= start && item.date <= end);
    if (idx.length < 2) return null;
    const dates = idx.map((item) => item.date);
    const series = data.series.map((curve) => {
      const source =
        start >= defaultStart && curve.default_values ? curve.default_values : curve.values;
      const raw = idx.map((item) => source[item.index]);
      // A strategy can lose everything ($0); a log axis cannot draw 0, and one such
      // point blanks the whole chart. Rebase from the first positive value and leave
      // non-positive points out (the metrics below still show the loss).
      const base = raw.find((value): value is number => value != null && value > 0);
      return {
        ...curve,
        values: raw.map((value) =>
          value == null || base == null || value <= 0 ? null : (value / base) * 100,
        ),
      };
    });
    const underAYear = Date.parse(dates[dates.length - 1]) - Date.parse(dates[0]) < 365.25 * 86_400_000;
    const metrics = data.metrics.map((metric) => {
      const curve = series.find((item) => item.id === metric.id);
      if (!curve) return metric;
      if (metric.ruin && start <= metric.ruin.date) {
        // The line stops at the wipeout, but the table/scatter should show the
        // full-period -100%, not the CAGR to the last positive tick.
        return { ...metric, hasData: true, toWipeout: true };
      }
      // Each curve over its own span: a strategy whose data starts later than the
      // range (e.g. HYG from 2007) is measured from its own first day.
      const firstAt = curve.values.findIndex((value) => value != null);
      let lastAt = curve.values.length - 1;
      while (lastAt > 0 && curve.values[lastAt] == null) lastAt -= 1;
      const values = curve.values.filter((value): value is number => value != null);
      if (values.length < 2 || firstAt < 0) {
        return { ...metric, cagr: 0, dd: 0, sharpe: 0, hasData: false };
      }
      const years = (Date.parse(dates[lastAt]) - Date.parse(dates[firstAt])) / 86_400_000 / 365.25;
      const first = values[0];
      const last = values[values.length - 1];
      const rets = values.slice(1).map((value, index) => value / values[index] - 1);
      const mean = rets.reduce((sum, value) => sum + value, 0) / rets.length;
      const sd = Math.sqrt(rets.reduce((sum, value) => sum + (value - mean) ** 2, 0) / rets.length);
      let peak = -Infinity;
      let dd = 0;
      for (const value of values) {
        peak = Math.max(peak, value);
        dd = Math.min(dd, value / peak - 1);
      }
      return {
        ...metric,
        cagr: underAYear ? last / first - 1 : years > 0 ? (last / first) ** (1 / years) - 1 : 0,
        dd: Math.abs(dd),
        sharpe: sd > 0 ? (mean / sd) * Math.sqrt(252) : 0,
      };
    });
    return { dates, series, metrics, start, end };
  }, [data, rangeStart, rangeEnd, defaultStart]);

  const events = useMemo(() => {
    if (!view) return [] as MarketEvent[];
    const dates = view.dates;
    return MARKET_EVENTS.filter(
      (event) => event.start >= view.start && event.end <= view.end,
    )
      .map((event) => {
        const start = dates.find((date) => date >= event.start) ?? dates[0];
        const end =
          [...dates].reverse().find((date) => date <= event.end) ?? dates[dates.length - 1];
        return { ...event, start, end };
      })
      .filter((event) => event.start <= event.end);
  }, [view]);

  const rows = useMemo(() => {
    if (!view) return [];
    return view.dates.map((date, index) => {
      const row: Record<string, string | number | null> = { date };
      view.series.forEach((curve) => {
        row[curve.id] = curve.values[index];
      });
      return row;
    });
  }, [view]);

  const spanYears = view
    ? (Date.parse(view.dates[view.dates.length - 1]) - Date.parse(view.dates[0])) / 86_400_000 / 365.25
    : 0;
  const shortRange = spanYears < 3;
  // Annualizing a few weeks exaggerates them, so a window under a year shows its plain return.
  const returnLabel = spanYears < 1 ? "Return" : "CAGR";
  const tickLabel = useMemo(
    () => (date: string) =>
      shortRange
        ? new Date(`${date}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" })
        : date.slice(0, 4),
    [shortRange],
  );

  const ticks = useMemo(() => {
    if (!view) return [];
    const out: string[] = [];
    if (shortRange) {
      // Under three years: the first session of each month, at most about ten labels.
      const months = view.dates.filter((date, i) => i === 0 || date.slice(0, 7) !== view.dates[i - 1].slice(0, 7));
      const step = Math.ceil(months.length / 10);
      return months.filter((_, i) => i % step === 0);
    }
    let lastYear = "";
    // A range that opens in December gets its first label at the next even year, clear of the edge.
    const lateStart = view.dates[0].slice(5, 7) === "12";
    view.dates.forEach((date) => {
      const year = date.slice(0, 4);
      if (lateStart && year === view.dates[0].slice(0, 4)) return;
      if (year !== lastYear && ((out.length === 0 && !lateStart) || Number(year) % 2 === 0)) {
        out.push(date);
        lastYear = year;
      }
    });
    return out;
  }, [view, shortRange]);

  // The chart draws 48 curves; on 27 years of daily rows that is ~330k points,
  // which makes every redraw slow. Draw ~1000 rows instead (tick dates and each
  // curve's last value kept); metrics, table and scatter still use every day.
  const drawnRows = useMemo(() => {
    if (!view) return rows;
    const keep = [...ticks, ...events.flatMap((event) => [event.start, event.end])];
    view.series.forEach((curve) => {
      let last = curve.values.length - 1;
      while (last > 0 && curve.values[last] == null) last -= 1;
      if (last >= 0) keep.push(view.dates[last]);
    });
    return downsampleKeeping(rows, 1000, keep);
  }, [rows, ticks, view, events]);

  const metricById = useMemo(() => {
    const map = new Map<string, Metric>();
    (view?.metrics ?? []).forEach((metric) => map.set(metric.id, metric));
    return map;
  }, [view]);

  const colorById = useMemo(() => {
    const map: Record<string, string> = {};
    (view?.series ?? []).forEach((curve) => {
      map[curve.id] = curve.color;
    });
    return map;
  }, [view]);

  const families = useMemo(() => {
    const set = new Set<string>();
    (view?.metrics ?? []).forEach((metric) => {
      if (!metric.benchmark) set.add(metric.family ?? "other");
    });
    return [...set].sort();
  }, [view]);

  const inFamily = (id: string) =>
    family === "all" || (metricById.get(id)?.family ?? "other") === family;

  const legendSeries = useMemo(() => {
    if (!view) return [];
    const list = view.series.filter(
      (curve) => curve.id === "tqqq" || curve.id === "qqq" || inFamily(curve.id),
    );
    return [...list].sort((a, b) => {
      const bench =
        (a.id === "tqqq" || a.id === "qqq" ? 1 : 0) - (b.id === "tqqq" || b.id === "qqq" ? 1 : 0);
      return bench || a.name.localeCompare(b.name);
    });
  }, [view, family, metricById]);

  const visible = useMemo(() => {
    const list =
      view?.series.filter(
        (curve) =>
          curve.id === "tqqq" || curve.id === "qqq" || (inFamily(curve.id) && !hidden.has(curve.id)),
      ) ?? [];
    return [...list].sort((a, b) => {
      const bench =
        (a.id === "tqqq" || a.id === "qqq" ? 1 : 0) - (b.id === "tqqq" || b.id === "qqq" ? 1 : 0);
      return bench || a.name.localeCompare(b.name);
    });
  }, [view, family, hidden, metricById]);
  const visibleIds = useMemo(() => new Set(visible.map((curve) => curve.id)), [visible]);
  const visibleMetrics = useMemo(
    () => (view?.metrics ?? []).filter((metric) => visibleIds.has(metric.id)),
    [view, visibleIds],
  );

  // Compare each strategy with a benchmark over the same dates. This matters on
  // the 1999 view: TQQQ only exists from 2010-02-11, so its CAGR must not be
  // compared with a strategy's 1999-start CAGR.
  const compareToBench = (metric: Metric, benchId: "tqqq" | "qqq") => {
    if (!view || metric.benchmark) return null;
    const curve = view.series.find((item) => item.id === metric.id);
    const bench = view.series.find((item) => item.id === benchId);
    if (!curve || !bench) return null;
    const first = (c: { values: Array<number | null> }) =>
      c.values.findIndex((value) => value != null);
    const last = (c: { values: Array<number | null> }) => {
      let i = c.values.length - 1;
      while (i > 0 && c.values[i] == null) i -= 1;
      return i;
    };
    const start = Math.max(first(curve), first(bench));
    const end = Math.min(last(curve), last(bench));
    if (start < 0 || end <= start) return null;
    const years = (Date.parse(view.dates[end]) - Date.parse(view.dates[start])) / 86_400_000 / 365.25;
    if (!(years > 0)) return null;
    const cagr = (c: { values: Array<number | null> }) => {
      const a = c.values[start];
      const b = c.values[end];
      return a != null && b != null && a > 0 && b > 0 ? (b / a) ** (1 / years) - 1 : null;
    };
    const strategy = cagr(curve);
    const benchmark = cagr(bench);
    return strategy != null && benchmark != null ? { strategy, benchmark } : null;
  };

  const toggle = (id: string) => {
    setHidden((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const showAll = () => {
    setAbove("all");
    setFamily("all");
    setHidden(new Set());
    setHovered(null);
  };

  const showTop = () => {
    if (!view) return;
    setAbove("all");
    setHovered(null);
    const top = new Set(
      view.metrics
        .filter((metric) => !metric.benchmark && (family === "all" || (metric.family ?? "other") === family))
        .sort((a, b) => b.cagr - a.cagr)
        .slice(0, Math.min(6, Math.ceil((view.metrics.length - 1) / 2)))
        .map((metric) => metric.id),
    );
    top.add("tqqq");
    top.add("qqq");
    setHidden(new Set(view.series.filter((curve) => !top.has(curve.id)).map((curve) => curve.id)));
  };

  const applyAbove = (key: "all" | "positive" | "tqqq" | "qqq", nextFamily: string) => {
    setAbove(key);
    setHovered(null);
    if (!view || key === "all") {
      setHidden(new Set());
      return;
    }
    const keep = new Set<string>(["tqqq", "qqq"]);
    if (key === "positive") {
      view.metrics.forEach((metric) => {
        if (metric.benchmark) return;
        if (metric.cagr > 0 && (nextFamily === "all" || (metric.family ?? "other") === nextFamily)) {
          keep.add(metric.id);
        }
      });
      setHidden(new Set(view.series.filter((curve) => !keep.has(curve.id)).map((curve) => curve.id)));
      return;
    }
    if (key !== "tqqq" && key !== "qqq") return;
    const matches = view.metrics.filter((metric) => {
      if (metric.benchmark) return false;
      if (nextFamily !== "all" && (metric.family ?? "other") !== nextFamily) return false;
      const cmp = compareToBench(metric, key);
      return cmp != null && cmp.strategy > cmp.benchmark;
    });
    matches.forEach((metric) => keep.add(metric.id));
    setHidden(new Set(view.series.filter((curve) => !keep.has(curve.id)).map((curve) => curve.id)));
  };

  const filterAbove = (key: "all" | "positive" | "tqqq" | "qqq") => applyAbove(key, family);

  const changeFamily = (next: string) => {
    setFamily(next);
    applyAbove(above, next);
  };

  const table = useMemo(
    () =>
      [...visibleMetrics].sort((a, b) => {
        const bench = (a.benchmark ? 1 : 0) - (b.benchmark ? 1 : 0);
        return bench || a.name.localeCompare(b.name);
      }),
    [visibleMetrics],
  );

  if (error) {
    return (
      <div className="panel p-6 text-[12px] text-rose-200">
        Could not load the comparison data: {error}
      </div>
    );
  }

  if (!data) {
    return <div className="panel h-[420px] animate-pulse bg-white/[0.02]" />;
  }

  if (!view) {
    return <div className="panel p-6 text-[12px] text-rose-200">Start date must be before end date.</div>;
  }

  const strategyCount = view.metrics.filter((metric) => !metric.benchmark).length;
  const tqqqBench = view.metrics.find((metric) => metric.id === "tqqq" && metric.benchmark);
  const qqqBench = view.metrics.find((metric) => metric.id === "qqq" && metric.benchmark);
  const familyMatch = (metric: Metric) =>
    family === "all" || (metric.family ?? "other") === family;
  const aboveCount = (benchId: "tqqq" | "qqq") =>
    view.metrics.filter((metric) => {
      if (metric.benchmark || !familyMatch(metric)) return false;
      const cmp = compareToBench(metric, benchId);
      return cmp != null && cmp.strategy > cmp.benchmark;
    }).length;
  const aboveTqqqCount = aboveCount("tqqq");
  const aboveQqqCount = aboveCount("qqq");

  return (
    <div className="space-y-8">
      <section className="panel p-4 sm:p-6">
        <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="eyebrow">{copy.kind}, one graph</div>
            <h2 className="mt-1 text-lg font-semibold text-zinc-100">
              {copy.title}
            </h2>
            <p className="mt-1 text-[11px] text-zinc-500">
              {view.start} to {view.end} - {view.series.length} curves - {strategyCount} systems + {tqqqBench ? "TQQQ/QQQ" : "QQQ"}
            </p>
          </div>
          <div className="flex flex-col items-start gap-2">
            <div className="flex flex-wrap items-center gap-2">
            <label className="flex items-center gap-1.5 rounded-full border border-white/10 bg-black/20 px-2.5 py-1 text-[10px] text-zinc-500">
              <span className="uppercase tracking-[0.12em]">Start</span>
              <input
                type="date"
                min={data.start}
                max={data.end}
                value={rangeStart || data.start}
                onChange={(event) => setRangeStart(event.target.value)}
                className="bg-transparent text-[10px] text-zinc-200 outline-none"
                aria-label="Compare start date"
              />
            </label>
            <label className="flex items-center gap-1.5 rounded-full border border-white/10 bg-black/20 px-2.5 py-1 text-[10px] text-zinc-500">
              <span className="uppercase tracking-[0.12em]">End</span>
              <input
                type="date"
                min={data.start}
                max={data.end}
                value={rangeEnd || data.end}
                onChange={(event) => setRangeEnd(event.target.value)}
                className="bg-transparent text-[10px] text-zinc-200 outline-none"
                aria-label="Compare end date"
              />
            </label>
            {archivedCount > 0 ? (
              <button
                type="button"
                aria-pressed={showArchived}
                onClick={() => {
                  setShowArchived((on) => !on);
                  showAll();
                }}
                className={`rounded-full border px-2.5 py-1 text-[10px] transition ${
                  showArchived
                    ? "border-emerald-300/30 bg-emerald-300/[0.08] text-emerald-100"
                    : "border-white/10 text-zinc-400 hover:border-white/20 hover:text-zinc-100"
                }`}
              >
                {showArchived ? "Hide archived" : `Show ${archivedCount} archived`}
              </button>
            ) : null}
            <div className="flex rounded-lg border border-white/10 bg-black/20 p-0.5">
              {(["linear", "log"] as const).map((option) => (
                <button
                  key={option}
                  onClick={() => setScale(option)}
                  className={`rounded-md px-2.5 py-1 text-[10px] uppercase tracking-[0.14em] transition ${
                    scale === option
                      ? "bg-white/10 text-zinc-100"
                      : "text-zinc-500 hover:text-zinc-300"
                  }`}
                >
                  {option}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-1.5 rounded-full border border-white/10 bg-black/20 px-2.5 py-1 text-[10px] text-zinc-500">
              <span className="uppercase tracking-[0.12em]">{copy.group}</span>
              <select
                value={family}
                onChange={(event) => changeFamily(event.target.value)}
                className="max-w-[130px] bg-transparent text-[10px] text-zinc-200 outline-none"
                aria-label={`Filter by ${copy.group.toLowerCase()}`}
              >
                <option value="all">{copy.allGroups}</option>
                {families.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </label>
            </div>
            <div className="flex flex-wrap items-center gap-2">
            {tqqqBench ? (
            <button
              onClick={() => filterAbove("tqqq")}
              className={`rounded-full border px-3 py-1 text-[10px] uppercase tracking-[0.14em] transition ${
                above === "tqqq"
                  ? "border-emerald-300/30 bg-emerald-300/[0.08] text-emerald-100"
                  : "border-white/10 text-zinc-400 hover:border-white/20 hover:text-zinc-100"
              }`}
            >
              Above TQQQ · {tqqqBench ? pct(tqqqBench.cagr) : "—"} ({aboveTqqqCount})
            </button>
            ) : null}
            <button
              onClick={() => filterAbove("qqq")}
              className={`rounded-full border px-3 py-1 text-[10px] uppercase tracking-[0.14em] transition ${
                above === "qqq"
                  ? "border-emerald-300/30 bg-emerald-300/[0.08] text-emerald-100"
                  : "border-white/10 text-zinc-400 hover:border-white/20 hover:text-zinc-100"
              }`}
            >
              Above QQQ · {qqqBench ? pct(qqqBench.cagr) : "—"} ({aboveQqqCount})
            </button>
            <button
              onClick={showAll}
              className="rounded-full border border-white/10 px-3 py-1 text-[10px] uppercase tracking-[0.14em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
            >
              All
            </button>
            <button
              onClick={() => {
                setAbove("all");
                setHovered(null);
                setHidden(
                  new Set(
                    view.series
                      .filter((curve) => curve.id !== "tqqq" && curve.id !== "qqq")
                      .map((curve) => curve.id),
                  ),
                );
              }}
              className="rounded-full border border-white/10 px-3 py-1 text-[10px] uppercase tracking-[0.14em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
            >
              Hide all
            </button>
            <button
              onClick={showTop}
              className="rounded-full border border-white/10 px-3 py-1 text-[10px] uppercase tracking-[0.14em] text-zinc-400 transition hover:border-white/20 hover:text-zinc-100"
            >
              Top {Math.min(6, Math.ceil(strategyCount / 2))}
            </button>
            </div>
          </div>
        </div>

        <div className="mb-4 flex flex-wrap gap-2">
          {legendSeries.map((curve) => {
            const off = hidden.has(curve.id);
            const isHovered = hovered === curve.id;
            return (
              <button
                key={curve.id}
                onClick={() => toggle(curve.id)}
                onMouseEnter={() => setHovered(curve.id)}
                onMouseLeave={() => setHovered(null)}
                onFocus={() => setHovered(curve.id)}
                onBlur={() => setHovered(null)}
                title={off ? `Show ${curve.name}` : `Hide ${curve.name}`}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] transition ${
                  isHovered
                    ? "border-emerald-300/40 bg-emerald-300/[0.08] text-emerald-100"
                    : off
                      ? "border-white/[0.06] text-zinc-600"
                      : "border-white/10 text-zinc-300 hover:border-white/20 hover:text-zinc-100"
                }`}
              >
                <span
                  className="h-1.5 w-1.5 rounded-full"
                  style={{ background: off ? "#3f3f46" : curve.color }}
                />
                {curve.name}
              </button>
            );
          })}
        </div>

        {events.length ? (
          <div className="mb-3 flex flex-wrap gap-x-3 gap-y-1 text-[9px] uppercase tracking-[0.08em] text-zinc-500">
            {events.map((event) => (
              <span
                key={event.label}
                className="group relative inline-flex items-center gap-1.5"
                onMouseEnter={() => setHoveredEvent(event.label)}
                onMouseLeave={() => setHoveredEvent(null)}
                onFocus={() => setHoveredEvent(event.label)}
                onBlur={() => setHoveredEvent(null)}
                tabIndex={0}
              >
                <span
                  className="h-2.5 w-4 rounded-[1px] border border-dashed"
                  style={{ borderColor: event.color, backgroundColor: `${event.color}18` }}
                />
                <span className="cursor-help normal-case tracking-normal text-zinc-400">
                  {event.label}
                </span>
                <span className="pointer-events-none absolute left-0 top-full z-40 mt-1 hidden w-64 rounded-lg border border-white/10 bg-[#0b0d10]/95 p-2 text-[10px] normal-case tracking-normal text-zinc-300 shadow-xl group-hover:block">
                  <span className="block font-medium text-zinc-100">{event.label}</span>
                  <span className="block text-zinc-500">
                    {event.start} → {event.end}
                  </span>
                  <span className="mt-1 block leading-relaxed">{event.note}</span>
                </span>
              </span>
            ))}
          </div>
        ) : null}

        <div className="cmp-chart h-[520px] w-full min-w-0">
          <style>{hoverStyle(hovered)}</style>
          <CompareLines
            rows={drawnRows}
            ticks={ticks}
            visible={visible}
            scale={scale}
            events={events}
            hoveredEvent={hoveredEvent}
            onHoverEvent={setHoveredEvent}
            tickLabel={tickLabel}
          />
        </div>
      </section>

      <section className="grid gap-5 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="panel p-4 sm:p-5">
          <div className="mb-4">
            <div className="eyebrow">Risk vs return</div>
            <h2 className="mt-1 text-lg font-semibold text-zinc-100">
              {copy.kind}, same standard
            </h2>
            <p className="mt-1 text-[11px] leading-relaxed text-zinc-500">
              {returnLabel} vs max drawdown over the selected range, {copy.costs}. {copy.mapNote} Scroll to zoom and
              drag to pan.
            </p>
          </div>
          <ScatterPlot
            metrics={visibleMetrics}
            colors={colorById}
            hoveredId={hovered}
            onHoverId={setHovered}
            frame={copy.frame}
            returnLabel={returnLabel}
            label={copy.kind}
          />
        </div>

        <div className="panel overflow-hidden">
          <div className="border-b border-white/[0.06] px-4 py-4 sm:px-5">
            <div className="eyebrow">Metrics</div>
            <h2 className="mt-1 text-lg font-semibold text-zinc-100">
              {family === "all" ? copy.kind : `${copy.kind}: ${family}`}
            </h2>
            <p className="mt-1 text-[11px] text-zinc-500">
              {copy.tableNote} Click a name for its page. Hover a row to highlight its line.
            </p>
          </div>
          <div className="max-h-[600px] overflow-auto">
            <table className="w-full text-[11px]">
              <thead className="sticky top-0 bg-[#0b0d10] text-zinc-500">
                <tr>
                  <th className="px-4 py-2 text-left font-medium">System</th>
                  <th className="px-2 py-2 text-right font-medium">{returnLabel}</th>
                  <th className="px-2 py-2 text-right font-medium">DD</th>
                  <th className="px-4 py-2 text-right font-medium">Sharpe</th>
                </tr>
              </thead>
              <tbody>
                {table.map((metric) => (
                  <tr
                    key={metric.id}
                    onMouseEnter={() => setHovered(metric.id)}
                    onMouseLeave={() => setHovered(null)}
                    className={`border-t border-white/[0.04] transition ${
                      hovered === metric.id ? "bg-white/[0.04]" : ""
                    }`}
                  >
                    <td className="px-4 py-2 text-zinc-300">
                      <span className="flex items-center gap-2">
                        <span
                          className="h-1.5 w-1.5 shrink-0 rounded-full"
                          style={{ background: colorById[metric.id] ?? "#71717a" }}
                        />
                        <span>
                          {!metric.benchmark ? (
                            <a href={withBase(`${copy.pages}/${metric.id}/`)} className="block hover:text-emerald-200">
                              {metric.name}
                            </a>
                          ) : (
                            <span className="block">{metric.name}</span>
                          )}
                          <span className="block text-[9px] uppercase tracking-[0.1em] text-zinc-600">
                            {metric.benchmark
                              ? "benchmark"
                              : `${metric.family ?? "other"}${
                                  metric.data_from && metric.data_from > manifest.longStart
                                    ? ` · data ${metric.data_from}`
                                    : ""
                                }${metric.hasData === false ? " · no data in window" : ""}${
                                  metric.toWipeout && metric.ruin
                                    ? ` · wiped out ${metric.ruin.date}`
                                    : ""
                                }`}
                          </span>
                        </span>
                      </span>
                    </td>
                    <td className={`px-2 py-2 text-right ${metric.cagr < 0 ? "text-rose-200/80" : "text-emerald-200/90"}`}>
                      {metric.hasData === false ? "—" : pct(metric.cagr)}
                    </td>
                    <td className="px-2 py-2 text-right text-rose-200/80">
                      {metric.hasData === false ? "—" : pct(metric.dd)}
                    </td>
                    <td className="px-4 py-2 text-right text-zinc-400">
                      {metric.hasData === false ? "—" : metric.sharpe.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}



