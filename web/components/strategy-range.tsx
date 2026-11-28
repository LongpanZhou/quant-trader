"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";

export const RANGE_START = "2016-01-04";
export const RANGE_END = "2026-10-23";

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
    () => ({ start, end, setStart, setEnd, min: RANGE_START, max: RANGE_END }),
    [start, end],
  );
  return <StrategyRangeContext.Provider value={value}>{children}</StrategyRangeContext.Provider>;
}

export function useStrategyRange() {
  return useContext(StrategyRangeContext);
}
