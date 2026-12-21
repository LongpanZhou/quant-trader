import fs from "node:fs";
import path from "node:path";
import { FALLBACK_MANIFEST, parseManifest, type Manifest } from "./manifest";

let cache: { mtimeMs: number; manifest: Manifest } | null = null;
let warned = false;

/**
 * public/data/manifest.json, cached per process and reread only when the file
 * changes. A missing or invalid manifest falls back to FALLBACK_MANIFEST with a
 * warning, so the site keeps working.
 */
export function loadManifest(): Manifest {
  const file = path.join(process.cwd(), "public", "data", "manifest.json");
  try {
    const { mtimeMs } = fs.statSync(file);
    if (cache && cache.mtimeMs === mtimeMs) return cache.manifest;
    const manifest = parseManifest(JSON.parse(fs.readFileSync(file, "utf8")));
    if (!manifest) throw new Error("missing or malformed fields");
    cache = { mtimeMs, manifest };
    warned = false;
    return manifest;
  } catch (error) {
    if (!warned) {
      warned = true;
      console.warn(
        `[manifest] could not read ${file} (${error instanceof Error ? error.message : String(error)}); using fallback dates through ${FALLBACK_MANIFEST.asOf}`,
      );
    }
    return FALLBACK_MANIFEST;
  }
}
