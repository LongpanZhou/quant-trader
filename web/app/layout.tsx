import type { Metadata } from "next";
import "./globals.css";
import { ManifestProvider } from "@/components/manifest-provider";
import { loadManifest } from "@/lib/manifest.server";

export const metadata: Metadata = {
  title: "quant-trader — long-term and day-trading research",
  description:
    "A visual research portal for long-term and day-trading systems: equity curves, drawdowns, yearly and monthly returns, trade statistics and the exact rules.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <ManifestProvider manifest={loadManifest()}>{children}</ManifestProvider>
      </body>
    </html>
  );
}
