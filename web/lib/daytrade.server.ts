import fs from "node:fs";
import path from "node:path";
import type { DayDetail, DayIndex, SwitchIndex } from "./daytrade";

function read<T>(name: string): T {
  const file = path.join(process.cwd(), "public", "data", "daytrade", `${name}.json`);
  return JSON.parse(fs.readFileSync(file, "utf8")) as T;
}

export const loadDayIndex = () => read<DayIndex>("index");
export const loadSwitchIndex = () => read<SwitchIndex>("switch");

/** Null for a slug that is not in the index. */
export function loadDayDetail(slug: string): DayDetail | null {
  return loadDayIndex().strategies.some((row) => row.slug === slug) ? read<DayDetail>(slug) : null;
}
