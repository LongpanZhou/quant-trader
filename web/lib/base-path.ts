// Static-export support (GitHub Pages serves the site under /quant-trader/).
//
// next.config.mjs sets NEXT_PUBLIC_BASE_PATH ("" for the dev/production server,
// "/quant-trader" for `npm run build:static`) and NEXT_PUBLIC_STATIC_EXPORT ("1" only
// for the static build). Both are inlined at build time.
//
// next/link and the router add the basePath on their own. Everything else that
// names a file or page by an absolute path - fetch("/data/..."), plain <a href="/...">,
// <img src="/..."> - must go through withBase().

export const BASE_PATH = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").replace(/\/+$/, "");

/** True in the GitHub Pages build: there is no server, so /api/* routes do not exist. */
export const STATIC_EXPORT = process.env.NEXT_PUBLIC_STATIC_EXPORT === "1";

/** Shown next to disabled run buttons in the static build. */
export const STATIC_RERUN_NOTE = "Reruns are available when the site runs locally (npm run dev).";

/** Prefix an absolute site path ("/data/x.json", "/strategies/") with the basePath. */
export function withBase(path: string): string;
export function withBase(path: string | null | undefined): string | undefined;
export function withBase(path: string | null | undefined): string | undefined {
  if (path == null) return undefined;
  if (!BASE_PATH || !path.startsWith("/") || path.startsWith("//")) return path;
  if (path === BASE_PATH || path.startsWith(`${BASE_PATH}/`)) return path;
  return `${BASE_PATH}${path}`;
}
