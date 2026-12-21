"use client";

import { createContext, useContext, type ReactNode } from "react";
import { FALLBACK_MANIFEST, type Manifest } from "@/lib/manifest";

const ManifestContext = createContext<Manifest | null>(null);
let warned = false;

/** Filled by the root layout from public/data/manifest.json (read on the server). */
export function ManifestProvider({ manifest, children }: { manifest: Manifest; children: ReactNode }) {
  return <ManifestContext.Provider value={manifest}>{children}</ManifestContext.Provider>;
}

/** The publish manifest; falls back to safe defaults (with a warning) outside the provider. */
export function useManifest(): Manifest {
  const manifest = useContext(ManifestContext);
  if (manifest) return manifest;
  if (!warned) {
    warned = true;
    console.warn("[manifest] no ManifestProvider; using fallback dates through " + FALLBACK_MANIFEST.asOf);
  }
  return FALLBACK_MANIFEST;
}
