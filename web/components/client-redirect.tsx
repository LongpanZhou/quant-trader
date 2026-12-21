"use client";

import { useEffect } from "react";
import { withBase } from "@/lib/base-path";

/**
 * A client-side redirect for the static (GitHub Pages) build, where next.config
 * redirects() is not available. The server build answers these paths with a
 * 308 from redirects() before this page is ever rendered.
 */
export function ClientRedirect({ to }: { to: string }) {
  const target = withBase(to);
  useEffect(() => {
    window.location.replace(target + window.location.search + window.location.hash);
  }, [target]);
  return (
    <main className="mx-auto max-w-xl px-5 py-24 text-[13px] text-zinc-400">
      <meta httpEquiv="refresh" content={`0;url=${target}`} />
      This page has moved to{" "}
      <a className="text-emerald-200 underline" href={target}>
        {target}
      </a>
      .
    </main>
  );
}
