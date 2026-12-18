import type { MetadataRoute } from "next";
import { siteUrl } from "@/lib/site";

/**
 * Crawlers may read the public pages. Account, admin and per-analysis pages are
 * disallowed: they are either private or useless without the visitor's own token, and a
 * crawler fetching /analysis/<id> only produces 404s in the logs.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/admin", "/dashboard", "/billing", "/login", "/auth/", "/analysis/", "/shared/"],
    },
    sitemap: `${siteUrl()}/sitemap.xml`,
  };
}
