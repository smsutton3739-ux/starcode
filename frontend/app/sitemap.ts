import type { MetadataRoute } from "next";
import { skyObjects } from "@/lib/astromyth";
import { siteUrl } from "@/lib/site";

/**
 * Public, indexable pages only. Analyses, shared reports and account pages are left out
 * on purpose: an analysis belongs to whoever submitted it, and a shared link is shared
 * with the people it was sent to, not with a search engine.
 */
export default function sitemap(): MetadataRoute.Sitemap {
  const base = siteUrl();
  const fixed = ["/", "/birth-sky", "/sky-myths", "/explore", "/about", "/pricing", "/privacy", "/terms"];
  return [
    ...fixed.map((path) => ({ url: `${base}${path}` })),
    ...skyObjects().map((o) => ({ url: `${base}/sky-myths/${o.slug}` })),
  ];
}
