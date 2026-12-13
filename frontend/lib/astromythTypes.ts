/**
 * Shapes of `data/astromyth.json` (written by backend/scripts/export_astromyth.py) and of
 * the per-object view the Sky Myths pages hand to their client components.
 *
 * Years are astronomical throughout (0 = 1 BCE), as in the backend. Only display code
 * converts to BCE/CE, through `formatYear` in lib/claims.ts.
 */

export type ConfidenceLevel = "secure" | "probable" | "disputed";

export interface HeliacalDate {
  /** ISO-like, astronomical year: "-0999-07-09". */
  julian: string;
  gregorian: string;
  sun_depression_deg: number;
}

export interface VisibilityWindow {
  earliest: HeliacalDate | null;
  nominal: HeliacalDate | null;
  latest: HeliacalDate | null;
}

export interface Heliacal {
  rises_with_sun: HeliacalDate | null;
  sets_with_sun: HeliacalDate | null;
  first_visibility: VisibilityWindow | null;
  last_visibility: VisibilityWindow | null;
  /** Why a visibility date was not computed, in the engine's words. */
  blocker: string | null;
  arcus_visionis: { low_deg: number; high_deg: number; source_keys: string[] } | null;
}

export interface PlaceSky {
  circumpolar: boolean;
  never_rises: boolean;
  heliacal: Heliacal;
}

export interface ReferencePlaceSky extends PlaceSky {
  reference_star: number;
  reference_dec_deg: number;
}

export interface PoleStar {
  key: string;
  name: string;
  designation: string;
  hr: number;
  vmag: number;
  distance_from_pole_deg: number;
}

export interface VenusSample {
  day: number;
  /** Signed angle from the Sun: east (evening sky) positive, west (morning) negative. */
  elongation_deg: number;
}

export interface CatalogueStar {
  name: string;
  designation: string;
  vmag: number;
  ra_j2000_deg: number;
  dec_j2000_deg: number;
}

export interface BibliographyEntry {
  citation_text: string;
  url: string | null;
  public_domain: boolean;
  kind: string;
  note?: string | null;
  year?: number | null;
}

export interface Tradition {
  key: string;
  label: string;
  home: { name: string; latitude: number; longitude: number };
  /** As the build plan's table gives it, negative for BCE (-1000 is 1000 BCE). */
  reference_epoch: number;
  /** The same epoch in astronomical numbering (-999 for 1000 BCE). */
  reference_year: number;
  reference_epoch_range: [number, number] | null;
  epoch_reason: string;
  epoch_contested: boolean;
}

export interface SkyObject {
  slug: string;
  label: string;
  kind: "asterism" | "star" | "planet" | "band";
  member_stars: number[];
  reference_star: number | null;
}

export interface Account {
  summary: string;
  earliest_attestation: string | null;
  later_tellings: string | null;
  period: string | null;
  citations: string[];
}

export interface AttestedEntry {
  id: string;
  sky_object: string;
  tradition: string;
  status: "attested";
  native_name: string;
  transliteration: string | null;
  meaning: string | null;
  period: string | null;
  identification: {
    stars: number[];
    confidence: ConfidenceLevel;
    citations: string[];
    note: string;
  };
  accounts: Account[];
  figure_lines: Array<[number, number]>;
  figure_basis: string | null;
  highlight_stars: number[];
  quote: { text: string; source: string; locator: string } | null;
  reviewed: boolean;
}

export interface EmptyEntry {
  id: string;
  sky_object: string;
  tradition: string;
  status: "none_attested";
  note: string;
  reviewed: boolean;
}

export type Entry = AttestedEntry | EmptyEntry;

export interface Frame {
  year: number;
  stars: Record<string, [number, number]>;
  objects: Record<
    string,
    { reference_star: number; reference_dec_deg: number; places: Record<string, PlaceSky> }
  >;
  pole_star: PoleStar | null;
  nearest_to_pole: PoleStar;
  north_galactic_pole: { ra_deg: number; dec_deg: number };
  venus_cycle: VenusSample[];
}

export interface AstromythData {
  schema_version: number;
  engine: string;
  notes: { reviewed: string; stars: string; calendar: string; member_stars_basis: string };
  markers: { orion_nebula: number };
  bibliography: Record<string, BibliographyEntry>;
  corpus_sources: Record<string, { citation_text: string; canonical_citation: string | null }>;
  traditions: Tradition[];
  objects: SkyObject[];
  entries: Entry[];
  catalogue: Record<string, CatalogueStar>;
  frames: Frame[];
  reference_sky: Record<
    string,
    { year: number; objects: Record<string, ReferencePlaceSky>; venus_cycle: VenusSample[] }
  >;
}

// ---------------------------------------------------------------------------------------
// The view one object page passes to the browser: only what that page draws.
// ---------------------------------------------------------------------------------------

export interface Source {
  key: string;
  text: string;
  url: string | null;
}

export interface ViewStar {
  hr: number;
  name: string;
  designation: string;
  vmag: number;
}

export interface ViewFrame {
  year: number;
  /** RA/Dec of date for the stars in view, keyed by HR. */
  stars: Record<string, [number, number]>;
  poleStar: PoleStar | null;
  nearestToPole: PoleStar;
  referenceDec: number | null;
  galacticPole: { ra_deg: number; dec_deg: number };
  venus: VenusSample[] | null;
}

export interface TraditionPanel {
  tradition: Tradition;
  entry: Entry;
  sources: Source[];
  /** The object's sky at this tradition's home in its reference year, if it has a star. */
  sky: ReferencePlaceSky | null;
  /** Short names of the works the arcus visionis value comes from, if there is one. */
  arcusSources: string | null;
  /** Venus through one synodic cycle from the reference year, for the Venus page. */
  venus: VenusSample[] | null;
}

export interface ObjectView {
  slug: string;
  label: string;
  kind: SkyObject["kind"];
  memberStars: number[];
  referenceStar: ViewStar | null;
  orionNebula: number;
  /** Every star the chart may draw, with its catalogue facts. */
  stars: Record<string, ViewStar>;
  /** Angular radius of the chart, degrees, fixed per object so the slider does not zoom. */
  viewRadiusDeg: number;
  frames: ViewFrame[];
  panels: TraditionPanel[];
  notes: AstromythData["notes"];
}
