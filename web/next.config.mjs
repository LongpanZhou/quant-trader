import path from "node:path";
import { fileURLToPath } from "node:url";

// Two build modes:
//
// - Server (default: `bun run dev`, `bun run build && bun run start`): the full site,
//   including the /api routes the lab uses to rerun strategies.
// - Static export (STATIC_EXPORT=1, used by `bun run build:static` for GitHub Pages):
//   plain HTML/JSON under NEXT_BASE_PATH (default /quant-trader), no server, no /api.
//   scripts/build-static.mjs runs it from a temporary copy of web/ without app/api.

const STATIC_EXPORT = process.env.STATIC_EXPORT === "1";

// An in-place static build would fail on app/api and replace the server build in .next.
// Only scripts/build-static.mjs, which builds in a temp copy, may set STATIC_EXPORT.
if (STATIC_EXPORT && process.env.STATIC_EXPORT_COPY !== "1") {
  throw new Error("STATIC_EXPORT=1: run `bun run build:static` instead of next build (it builds in a temp copy).");
}
const basePath = STATIC_EXPORT
  ? (process.env.NEXT_BASE_PATH ?? "/quant-trader").replace(/\/+$/, "")
  : "";

/** @type {import('next').NextConfig} */
const nextConfig = {
  images: { unoptimized: true },
  // Turbopack only resolves files under this folder. Set it, so a stray lockfile higher up is not taken for the root.
  turbopack: { root: path.dirname(fileURLToPath(import.meta.url)) },
  trailingSlash: true,
  // Read by lib/base-path.ts: withBase() for raw paths, and STATIC_EXPORT to disable reruns.
  env: {
    NEXT_PUBLIC_BASE_PATH: basePath,
    NEXT_PUBLIC_STATIC_EXPORT: STATIC_EXPORT ? "1" : "",
  },
};

if (STATIC_EXPORT) {
  Object.assign(nextConfig, {
    output: "export",
    basePath,
  });
  // redirects() is not supported by output: "export"; app/research/** renders
  // client-side redirect pages instead.
} else {
  Object.assign(nextConfig, {
    // Keep the trailing-slash URLs but let API route handlers answer both
    // /api/backtest and /api/backtest/ directly. Without this, Next returns a
    // 308 before the POST handler runs.
    skipTrailingSlashRedirect: true,
    // Every strategy now lives at /strategies/<slug>; keep old links working.
    async redirects() {
      return [
        { source: "/research", destination: "/strategies/", permanent: true },
        { source: "/research/:slug*", destination: "/strategies/:slug*", permanent: true },
      ];
    },
  });
}

export default nextConfig;
