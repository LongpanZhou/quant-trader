// The publish manifest (public/data/manifest.json), written by the research export
// pipeline. Every data date the site shows - the default window, the last session,
// the research freeze, the holdout - comes from here instead of a constant.
//
// Server components read it with loadManifest() (lib/manifest.server.ts); client
// components read it with useManifest() (components/manifest-provider.tsx), which
// the root layout fills from the server.

import { withBase } from "./base-path";

export type Manifest = {
  schema: number;
  /** Last session included in every published curve (YYYY-MM-DD). */
  asOf: string;
  /** Changes on every publish; used for cache busting. */
  version: string;
  generatedAt: string;
  /** Default chart window start. */
  defaultStart: string;
  /** Earliest date in the long-run curves. */
  longStart: string;
  realMinutesStart: string;
  /** End of the frozen research record; data after this is live out-of-sample. */
  researchFreeze: string;
  holdout: { start: string; end: string };
  checks: { passed: boolean; notes: string[] };
};

/** Used when manifest.json is missing or invalid: the dates of the last publish before the manifest existed. */
export const FALLBACK_MANIFEST: Manifest = {
  schema: 1,
  asOf: "2026-11-27",
  version: "2026-11-28",
  generatedAt: "2026-11-28T00:00:00Z",
  defaultStart: "2016-10-07",
  longStart: "1999-03-10",
  realMinutesStart: "2016-01-04",
  researchFreeze: "2026-10-23",
  holdout: { start: "2024-01-02", end: "2026-10-23" },
  checks: { passed: true, notes: [] },
};

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

function isDate(value: unknown): value is string {
  return typeof value === "string" && ISO_DATE.test(value);
}

/** Validate a parsed manifest.json; null when a required field is missing or malformed. */
export function parseManifest(raw: unknown): Manifest | null {
  if (!raw || typeof raw !== "object") return null;
  const m = raw as Record<string, unknown>;
  const holdout = (m.holdout ?? {}) as Record<string, unknown>;
  const checks = (m.checks ?? {}) as Record<string, unknown>;
  if (
    !isDate(m.asOf) ||
    !isDate(m.defaultStart) ||
    !isDate(m.longStart) ||
    !isDate(m.realMinutesStart) ||
    !isDate(m.researchFreeze) ||
    !isDate(holdout.start) ||
    !isDate(holdout.end) ||
    typeof m.version !== "string" ||
    !m.version
  ) {
    return null;
  }
  return {
    schema: typeof m.schema === "number" ? m.schema : 1,
    asOf: m.asOf,
    version: m.version,
    generatedAt: typeof m.generatedAt === "string" ? m.generatedAt : m.version,
    defaultStart: m.defaultStart,
    longStart: m.longStart,
    realMinutesStart: m.realMinutesStart,
    researchFreeze: m.researchFreeze,
    holdout: { start: holdout.start, end: holdout.end },
    checks: {
      passed: checks.passed !== false,
      notes: Array.isArray(checks.notes) ? checks.notes.map(String) : [],
    },
  };
}

/**
 * Append the publish version to a data URL so browsers refetch after every publish.
 * Absolute paths also get the basePath (see lib/base-path.ts) for the static build.
 */
export function versioned(url: string, manifest: Manifest) {
  url = withBase(url);
  return `${url}${url.includes("?") ? "&" : "?"}v=${encodeURIComponent(manifest.version)}`;
}

/** "2026-11-27" -> "Nov 27, 2026". */
export function longDate(iso: string) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    timeZone: "UTC",
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

/** The site's default comparison window, e.g. "2016-10-07 to 2026-11-27". */
export function defaultWindowText(manifest: Manifest) {
  return `${manifest.defaultStart} to ${manifest.asOf}`;
}
