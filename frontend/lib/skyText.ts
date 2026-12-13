/**
 * The words the Sky Myths pages put around computed numbers.
 *
 * Kept apart from the components so each sentence is unit-tested: a calculation box that
 * says a star "rises with the Sun" when the engine said it never sets would be the exact
 * failure this product exists to prevent, and it would look fine on screen.
 *
 * Copy rules (docs/prompts/astromythology-prompt.md, section 0): plain sentences, no em
 * dashes. Years arrive astronomical and leave as BCE/CE.
 */

import { formatYear } from "./claims";
import type {
  HeliacalDate,
  ReferencePlaceSky,
  Tradition,
  VenusSample,
} from "./astromythTypes";

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/** "-0999-07-09" → "9 July". The year is stated once, in the box heading. */
export function dayAndMonth(iso: string): string {
  const match = /^-?\d+-(\d{2})-(\d{2})$/.exec(iso);
  if (!match) return iso;
  return `${Number(match[2])} ${MONTHS[Number(match[1]) - 1]}`;
}

/** A signed angle with a true minus sign: −8.1°. */
export function degrees(value: number, places = 1): string {
  const text = Math.abs(value).toFixed(places);
  if (value < 0 && Number(text) !== 0) return `−${text}°`;
  return `${value > 0 ? "+" : ""}${text}°`;
}

/** "1000 BCE", or for a contested epoch "800 BCE (contested: 1000 to 500 BCE)". */
export function epochLabel(tradition: Tradition): string {
  const main = formatYear(tradition.reference_year);
  const range = tradition.reference_epoch_range;
  if (!range) return main;
  const [lo, hi] = range.map((y) => (y < 0 ? y + 1 : y)) as [number, number];
  const [loNumber, loEra] = formatYear(lo).split(" ");
  const hiText = formatYear(hi);
  // "1000 to 500 BCE" rather than "1000 BCE to 500 BCE" when both ends share an era.
  const span =
    loEra === hiText.split(" ")[1]
      ? `${loNumber} to ${hiText}`
      : `${loNumber} ${loEra} to ${hiText}`;
  return `${main} (contested: ${span})`;
}

/** Julian before the Gregorian reform, as the engine's dates are. */
export function calendarName(year: number): string {
  return year < 1582 ? "Julian" : "Gregorian";
}

function dateIn(date: HeliacalDate, year: number): string {
  return dayAndMonth(year < 1582 ? date.julian : date.gregorian);
}

export const NO_VISIBILITY_VALUE =
  "First dawn appearance: not computed. No published visibility value exists for these " +
  "stars in our sources yet, so the engine reports the gap instead of guessing.";

/**
 * The Calculation box's sentences for a star object at one home in one year.
 * `objectLabel` names the object; `starName` the star the engine computed for.
 */
export function riseSentences(
  sky: ReferencePlaceSky,
  year: number,
  objectLabel: string,
  starName: string,
  homeName: string,
  arcusSources: string | null,
): string[] {
  const calendar = calendarName(year);
  if (sky.circumpolar) {
    return [
      `${starName} never sets at ${homeName} in this year, so ${objectLabel} has no rising or setting date to compute.`,
    ];
  }
  if (sky.never_rises) {
    return [`${starName} never rises above the horizon at ${homeName} in this year.`];
  }
  const sentences: string[] = [];
  const h = sky.heliacal;
  if (h.rises_with_sun) {
    sentences.push(
      `${objectLabel} rises together with the Sun around ${dateIn(h.rises_with_sun, year)} (${calendar}). Computed for ${starName}.`,
    );
  }
  const first = h.first_visibility;
  if (first?.nominal && h.arcus_visionis) {
    const av = h.arcus_visionis;
    const window =
      first.earliest && first.latest
        ? `, between ${dateIn(first.earliest, year)} and ${dateIn(first.latest, year)}`
        : "";
    sentences.push(
      `First dawn appearance around ${dateIn(first.nominal, year)} (${calendar})${window}, for the Sun ${av.low_deg}° to ${av.high_deg}° below the horizon (${arcusSources ?? av.source_keys.join("; ")}).`,
    );
  } else {
    sentences.push(NO_VISIBILITY_VALUE);
  }
  return sentences;
}

export interface VenusSummary {
  eveningDays: number;
  morningDays: number;
  greatestEast: number;
  greatestWest: number;
}

/** Days east and west of the Sun, and the greatest angles, from 8-day samples. */
export function summariseVenus(samples: VenusSample[]): VenusSummary {
  let evening = 0;
  let morning = 0;
  let east = 0;
  let west = 0;
  for (let i = 1; i < samples.length; i += 1) {
    const step = samples[i]!.day - samples[i - 1]!.day;
    const e = samples[i]!.elongation_deg;
    if (e > 0) evening += step;
    else morning += step;
    east = Math.max(east, e);
    west = Math.max(west, -e);
  }
  return { eveningDays: evening, morningDays: morning, greatestEast: east, greatestWest: west };
}

export function venusSentences(samples: VenusSample[], year: number): string[] {
  const s = summariseVenus(samples);
  // Rounded to tens: the samples are 8 days apart, so a day count is not that exact.
  const round = (days: number) => Math.round(days / 10) * 10;
  return [
    `Over one 584-day cycle from 1 January ${formatYear(year)} (${calendarName(year)}), Venus spends about ${round(s.eveningDays)} days east of the Sun, where it can be an evening star, and about ${round(s.morningDays)} days west of it, where it can be a morning star.`,
    `It reaches ${Math.round(s.greatestEast)}° east and ${Math.round(s.greatestWest)}° west of the Sun.`,
    "First and last appearances are not computed: no published visibility value for Venus is in our sources yet.",
  ];
}

export const MILKY_WAY_SENTENCE =
  "The Milky Way is a band, not a point, so there is no single rising date to compute. " +
  "The chart draws its centre line from the north galactic pole of date.";

export function poleStarText(
  pole: { name: string; distance_from_pole_deg: number } | null,
): string {
  if (!pole) return "None within 10° of the pole";
  return `${pole.name}, ${pole.distance_from_pole_deg.toFixed(1)}° from the pole`;
}
