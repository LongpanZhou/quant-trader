import type { ReactNode } from "react";
import { verdictInfo } from "@/lib/daytrade";
import { Pill } from "./ui";

export function VerdictPill({ verdict }: { verdict: string }) {
  const { label, tone } = verdictInfo(verdict);
  return (
    <Pill tone={tone} className="whitespace-nowrap">
      {label}
    </Pill>
  );
}

/** A titled panel, as on the inversion page. */
export function Section({
  id,
  eyebrow,
  title,
  note,
  right,
  children,
}: {
  id?: string;
  eyebrow: string;
  title: string;
  note?: ReactNode;
  right?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="panel mt-6 min-w-0 scroll-mt-24 p-4 sm:p-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <div className="eyebrow">{eyebrow}</div>
          <h2 className="mt-1 text-lg font-semibold text-zinc-100">{title}</h2>
        </div>
        {right}
      </div>
      {note ? <p className="mt-2 max-w-4xl text-[11px] leading-relaxed text-zinc-500">{note}</p> : null}
      <div className="mt-4">{children}</div>
    </section>
  );
}

/** Scrolls sideways on a phone; focusable so the keyboard can scroll it too. */
export function DataTable({
  label,
  minWidth = "",
  children,
}: {
  label: string;
  minWidth?: string;
  children: ReactNode;
}) {
  return (
    <div
      role="region"
      aria-label={label}
      tabIndex={0}
      className="overflow-x-auto rounded-xl border border-white/[0.06]"
    >
      <table className={`tabular w-full text-left text-[12px] ${minWidth}`}>{children}</table>
    </div>
  );
}

export function Th({
  children,
  left = false,
  className = "",
  ...rest
}: {
  children?: ReactNode;
  left?: boolean;
  className?: string;
  colSpan?: number;
  rowSpan?: number;
  scope?: string;
}) {
  return (
    <th
      scope="col"
      {...rest}
      className={`whitespace-nowrap bg-[#0b0d10] px-3 py-2 text-[10px] font-medium uppercase tracking-[0.1em] text-zinc-500 ${
        left ? "text-left" : rest.colSpan ? "text-center" : "text-right"
      } ${className}`}
    >
      {children}
    </th>
  );
}

/** Row header: the first cell of a data row. */
export function RowHead({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <th scope="row" className={`px-3 py-2 text-left font-normal text-zinc-200 ${className}`}>
      {children}
    </th>
  );
}

export function Td({ children, className = "text-zinc-300" }: { children: ReactNode; className?: string }) {
  return <td className={`whitespace-nowrap px-3 py-2 text-right ${className}`}>{children}</td>;
}

export const signTone = (value: number | null | undefined) =>
  value == null ? "text-zinc-500" : value > 0 ? "text-emerald-200" : value < 0 ? "text-rose-200" : "text-zinc-300";

export function CostSwitch({
  costs,
  value,
  onChange,
}: {
  costs: number[];
  value: number;
  onChange: (cost: number) => void;
}) {
  return (
    <div role="group" aria-label="Cost per side in basis points" className="flex flex-wrap items-center gap-2">
      <span className="text-[11px] text-zinc-500">Cost per side</span>
      <div className="flex rounded-lg border border-white/10 bg-black/20 p-0.5">
        {costs.map((cost) => (
          <button
            key={cost}
            type="button"
            aria-pressed={cost === value}
            onClick={() => onChange(cost)}
            className={`whitespace-nowrap rounded-md px-2.5 py-1.5 text-[11px] transition ${
              cost === value ? "bg-white/10 font-semibold text-zinc-100" : "text-zinc-500 hover:text-zinc-300"
            }`}
          >
            {cost} bp
          </button>
        ))}
      </div>
    </div>
  );
}
