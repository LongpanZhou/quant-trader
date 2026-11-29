"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { DATA_START, DEFAULT_END, DEFAULT_START } from "@/lib/research-range";

// Default: the common 2016-10-07..2026-11-27 window. The date picker still
// allows the full 1999 long-run stress test.
export const RANGE_START = DEFAULT_START;
export const RANGE_END = DEFAULT_END;

type StrategyRange = {
  start: string;
  end: string;
  setStart: (value: string) => void;
  setEnd: (value: string) => void;
  min: string;
  max: string;
};

const StrategyRangeContext = createContext<StrategyRange | null>(null);

/**
 * One start/end state for a strategy page: the top "Test this strategy" panel
 * and the inline growth-of-$100 chart read the same dates.
 */
export function StrategyRangeProvider({ children }: { children: ReactNode }) {
  const [start, setStart] = useState(RANGE_START);
  const [end, setEnd] = useState(RANGE_END);
  const value = useMemo(
    () => ({ start, end, setStart, setEnd, min: DATA_START, max: RANGE_END }),
    [start, end],
  );
  return <StrategyRangeContext.Provider value={value}>{children}</StrategyRangeContext.Provider>;
}

export function useStrategyRange() {
  return useContext(StrategyRangeContext);
}
