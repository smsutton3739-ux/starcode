/**
 * Birth Sky: the response shape, and the one piece of date arithmetic the browser does.
 *
 * The backend has no time-zone database on purpose. It takes a fixed offset in minutes,
 * and the browser, which ships the IANA database already, works that offset out for the
 * zone the visitor picked *on the date they entered*. That matters: a birth in London in
 * July is UTC+01:00 and one in January is UTC+00:00, and a single "current offset" would
 * put every summer birthday's Moon an hour off.
 */

export type BirthSkyClaimType = "astronomical_calculation" | "traditional_interpretation";

export interface SkyLink {
  slug: string;
  label: string;
}

export interface BirthSkyItem {
  claim_type: BirthSkyClaimType;
  text: string;
  engine: string | null;
  links: SkyLink[];
  citations: string[];
  citation_text: string | null;
  native_name: string | null;
  sky_object: SkyLink | null;
  reviewed: boolean | null;
  is_range: boolean;
  blocker: string | null;
  arcus_visionis_sources: string[];
}

export type PanelStatus = "free" | "paid" | "locked";

export interface BirthSkyPanel {
  key: string;
  label: string;
  home: string;
  status: PanelStatus;
  locked: boolean;
  items: BirthSkyItem[];
}

export interface BirthSkyResult {
  date: string;
  local_time: string | null;
  utc_offset_minutes: number;
  time_given: boolean;
  heading: string;
  engine: string;
  time_note: string | null;
  panels: BirthSkyPanel[];
  footer: string;
  reviewed_note: string | null;
}

export interface BirthSkyInput {
  date: string;
  local_time: string | null;
  utc_offset_minutes: number;
}

export const MIN_YEAR = 1000;
export const MAX_YEAR = 3000;

/** The browser's own zone, or UTC where Intl cannot say. */
export function browserTimeZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

/** Every zone the browser knows, with the visitor's own first. */
export function timeZones(own: string): string[] {
  let all: string[] = [];
  try {
    const intl = Intl as unknown as { supportedValuesOf?: (key: string) => string[] };
    all = intl.supportedValuesOf?.("timeZone") ?? [];
  } catch {
    all = [];
  }
  return Array.from(new Set([own, "UTC", ...all]));
}

/** Minutes east of UTC that ``timeZone``'s clocks showed at the instant ``utcMs``. */
function offsetAt(utcMs: number, timeZone: string): number {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone,
    hourCycle: "h23",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    era: "short",
  }).formatToParts(new Date(utcMs));
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value ?? 0);
  const era = parts.find((p) => p.type === "era")?.value ?? "AD";
  const year = era.startsWith("B") ? 1 - get("year") : get("year");
  const wall = Date.UTC(0, get("month") - 1, get("day"), get("hour"), get("minute"), get("second"));
  const shown = new Date(wall);
  shown.setUTCFullYear(year);
  return Math.round((shown.getTime() - utcMs) / 60000);
}

/**
 * The UTC offset in force in ``timeZone`` at local ``date`` and ``time`` (noon when no
 * time is given). Two passes, because the offset decides the instant and the instant
 * decides the offset: the second pass settles a date that straddles a clock change.
 */
export function utcOffsetMinutes(date: string, time: string | null, timeZone: string): number {
  const [y = 2000, m = 1, d = 1] = date.split("-").map(Number);
  const [hh = 12, mm = 0] = (time ?? "12:00").split(":").map(Number);
  const wall = new Date(Date.UTC(2000, m - 1, d, hh, mm));
  wall.setUTCFullYear(y);
  try {
    const first = offsetAt(wall.getTime(), timeZone);
    return offsetAt(wall.getTime() - first * 60000, timeZone);
  } catch {
    return 0;
  }
}
