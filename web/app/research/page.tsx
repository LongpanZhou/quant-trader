import { ClientRedirect } from "@/components/client-redirect";

// Old /research link. The server build redirects it in next.config.mjs; the static
// export (no redirects()) renders this page, which forwards in the browser.
export default function ResearchRedirect() {
  return <ClientRedirect to="/strategies/" />;
}
