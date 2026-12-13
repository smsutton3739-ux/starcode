/**
 * Server-side access to the astromythology export, for the statically generated Sky Myths
 * pages (decision D4 in docs/prompts/astromythology-prompt.md).
 *
 * The file is read from disk rather than imported: an 800 KiB JSON import makes
 * TypeScript infer a type for every value in it, and anything a client component
 * imported from here would ship the whole file to the browser. Pages call `objectView()`
 * instead, which hands the client only what one page draws.
 *
 * Every word here comes from backend/app/knowledge/astromyth.py and every number from
 * the astronomy engine, via backend/scripts/export_astromyth.py. Nothing is computed or
 * written here that the export did not already contain, beyond choosing which stars fit
 * in a chart.
 */

import { readFileSync } from "node:fs";
import path from "node:path";
import type {
  AstromythData,
  Entry,
  ObjectView,
  SkyObject,
  Source,
  TraditionPanel,
  ViewStar,
} from "./astromythTypes";
import { centroid, separation } from "./skyProjection";

let cached: AstromythData | null = null;

export function loadAstromyth(): AstromythData {
  if (!cached) {
    const file = path.join(process.cwd(), "data", "astromyth.json");
    cached = JSON.parse(readFileSync(file, "utf-8")) as AstromythData;
  }
  return cached;
}

export function skyObjects(): SkyObject[] {
  return loadAstromyth().objects;
}

export function findObject(slug: string): SkyObject | undefined {
  return skyObjects().find((o) => o.slug === slug);
}

export function entriesFor(slug: string): Entry[] {
  const data = loadAstromyth();
  return data.traditions
    .map((t) => data.entries.find((e) => e.sky_object === slug && e.tradition === t.key))
    .filter((e): e is Entry => e !== undefined);
}

/** Resolve citation keys to display text, in first-use order, without repeats. */
export function resolveSources(keys: string[]): Source[] {
  const data = loadAstromyth();
  const seen = new Set<string>();
  const sources: Source[] = [];
  for (const key of keys) {
    if (seen.has(key)) continue;
    seen.add(key);
    const book = data.bibliography[key];
    if (book) {
      sources.push({ key, text: book.citation_text, url: book.url });
      continue;
    }
    const corpus = data.corpus_sources[key];
    if (corpus) {
      sources.push({ key, text: corpus.canonical_citation ?? corpus.citation_text, url: null });
      continue;
    }
    // test_astromyth_data.py guarantees every key resolves; this is the visible failure
    // if that ever stops being true, rather than a silently dropped source.
    sources.push({ key, text: `Unresolved source key: ${key}`, url: null });
  }
  return sources;
}

export function entryCitationKeys(entry: Entry): string[] {
  if (entry.status !== "attested") return [];
  return [
    ...entry.identification.citations,
    ...entry.accounts.flatMap((a) => a.citations),
    ...(entry.quote ? [entry.quote.source] : []),
  ];
}

/** Stars an object page singles out: members plus every tradition's figure stars. */
function figureStars(slug: string, obj: SkyObject): number[] {
  const hrs = new Set(obj.member_stars);
  for (const entry of entriesFor(slug)) {
    if (entry.status !== "attested") continue;
    entry.identification.stars.forEach((hr) => hrs.add(hr));
    entry.highlight_stars.forEach((hr) => hrs.add(hr));
    entry.figure_lines.forEach(([a, b]) => {
      hrs.add(a);
      hrs.add(b);
    });
  }
  return [...hrs];
}

// A cluster (the Pleiades, about two degrees across) needs a tight view to be seen as
// stars rather than a dot. A single star gets a wide one, so the neighbours that place
// it (Orion beside Sirius) are on the chart too.
const MIN_VIEW_RADIUS_DEG = 1.5;
const SINGLE_STAR_VIEW_RADIUS_DEG = 28;
const VIEW_PADDING = 1.3;

export function objectView(slug: string): ObjectView | null {
  const data = loadAstromyth();
  const obj = findObject(slug);
  if (!obj) return null;

  const starOf = (hr: number): ViewStar => {
    const c = data.catalogue[String(hr)]!;
    return { hr, name: c.name, designation: c.designation, vmag: c.vmag };
  };

  // The chart's centre and radius are fixed from J2000 positions: precession turns the
  // whole sky together, so the figure stays put on the chart while the equator and the
  // pole move under it, which is what the slider is for.
  const singled = figureStars(slug, obj);
  const j2000 = (hr: number): [number, number] => {
    const c = data.catalogue[String(hr)]!;
    return [c.ra_j2000_deg, c.dec_j2000_deg];
  };
  let viewRadiusDeg = 0;
  let inView: number[] = [];
  if (singled.length > 0) {
    const centre = centroid(singled.map(j2000));
    const farthest = Math.max(...singled.map((hr) => separation(centre, j2000(hr))));
    viewRadiusDeg =
      obj.kind === "star"
        ? SINGLE_STAR_VIEW_RADIUS_DEG
        : Math.max(MIN_VIEW_RADIUS_DEG, farthest * VIEW_PADDING);
    // Other objects' figure stars that happen to fall in view are drawn too (the
    // Pleiades beside Taurus), so the chart is not an island of named stars.
    inView = Object.keys(data.catalogue)
      .map(Number)
      .filter((hr) => separation(centre, j2000(hr)) <= viewRadiusDeg * 1.05);
  }

  const stars: Record<string, ViewStar> = {};
  for (const hr of inView) stars[String(hr)] = starOf(hr);

  const frames = data.frames.map((frame) => ({
    year: frame.year,
    stars: Object.fromEntries(inView.map((hr) => [String(hr), frame.stars[String(hr)]!])),
    poleStar: frame.pole_star,
    nearestToPole: frame.nearest_to_pole,
    referenceDec: frame.objects[slug]?.reference_dec_deg ?? null,
    galacticPole: frame.north_galactic_pole,
    venus: obj.kind === "planet" ? frame.venus_cycle : null,
  }));

  const panels: TraditionPanel[] = data.traditions.map((tradition) => {
    const entry = data.entries.find(
      (e) => e.sky_object === slug && e.tradition === tradition.key,
    )!;
    const reference = data.reference_sky[tradition.key]!;
    const sky = reference.objects[slug] ?? null;
    const av = sky?.heliacal.arcus_visionis;
    return {
      tradition,
      entry,
      sources: resolveSources(entryCitationKeys(entry)),
      sky,
      arcusSources: av ? shortCitations(av.source_keys) : null,
      venus: obj.kind === "planet" ? reference.venus_cycle : null,
    };
  });

  return {
    slug,
    label: obj.label,
    kind: obj.kind,
    memberStars: obj.member_stars,
    referenceStar: obj.reference_star === null ? null : starOf(obj.reference_star),
    orionNebula: data.markers.orion_nebula,
    stars,
    viewRadiusDeg,
    frames,
    panels,
    notes: data.notes,
  };
}

/** "Gautschy 2011; de Jong 2006": the surname part of each citation, and its year. */
export function shortCitations(keys: string[]): string {
  const data = loadAstromyth();
  return keys
    .map((key) => {
      const book = data.bibliography[key];
      if (!book) return key;
      const author = book.citation_text.split(", ")[0];
      return book.year ? `${author} ${book.year}` : author;
    })
    .join("; ");
}
