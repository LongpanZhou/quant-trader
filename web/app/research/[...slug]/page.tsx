import fs from "node:fs";
import path from "node:path";
import { ClientRedirect } from "@/components/client-redirect";

// Old /research/<slug> links. The server build redirects them in next.config.mjs; the
// static export (no redirects()) renders one page per strategy, which forwards in the
// browser. Same slug list as app/strategies/[slug].

export const dynamicParams = false;

export function generateStaticParams() {
  try {
    const file = path.join(process.cwd(), "public", "data", "research", "rebuild.json");
    const data = JSON.parse(fs.readFileSync(file, "utf8")) as { strategies: { slug: string }[] };
    return data.strategies.map((s) => ({ slug: [s.slug] }));
  } catch {
    return [];
  }
}

export default async function ResearchSlugRedirect({ params }: { params: Promise<{ slug: string[] }> }) {
  const { slug } = await params;
  return <ClientRedirect to={`/strategies/${slug.map(encodeURIComponent).join("/")}/`} />;
}
