/**
 * The public origin, for the sitemap and robots.txt, which must give absolute URLs.
 *
 * `SITE_URL` is read at build time (both routes are static). It is not a NEXT_PUBLIC_
 * variable because nothing in the browser needs it. The default is the production
 * domain, so a deployment that forgets it still publishes correct URLs for the live
 * site; a staging deployment should set its own.
 */
export function siteUrl(): string {
  const raw = process.env.SITE_URL?.trim() || "https://astro-decoded.com";
  return raw.replace(/\/+$/, "");
}
