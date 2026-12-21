"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { useManifest } from "./manifest-provider";

// Default: the common window (manifest defaultStart .. asOf). The date picker still
// allows the full long-run stress test from manifest longStart.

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
  const manifest = useManifest();
  const [start, setStart] = useState(manifest.defaultStart);
  const [end, setEnd] = useState(manifest.asOf);
  const value = useMemo(
    () => ({ start, end, setStart, setEnd, min: manifest.longStart, max: manifest.asOf }),
    [start, end, manifest.longStart, manifest.asOf],
  );
  return <StrategyRangeContext.Provider value={value}>{children}</StrategyRangeContext.Provider>;
}

export function useStrategyRange() {
  return useContext(StrategyRangeContext);
}
