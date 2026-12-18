"use client";

import { useId } from "react";
import type { ObjectView, ViewFrame } from "@/lib/astromythTypes";
import {
  centroid,
  circleAroundPole,
  equatorPoints,
  pathThrough,
  projector,
  starRadius,
} from "@/lib/skyProjection";
import { formatYear } from "@/lib/claims";

/**
 * A star chart for one sky object in one epoch, with one tradition's figure drawn on it.
 *
 * The chart is a night sky in both themes: stars are light points, and a light-theme
 * chart would have to draw them dark, which reads as a negative. Text drawn on it uses
 * ink-200/300 against ink-950 for contrast in either theme.
 */

// The only two colours on the chart that are not design tokens, kept as named constants
// here rather than added to Tailwind (design reference, "Star chart colours"). Both stars
// are visibly coloured to the eye, and the two of them are what Orion is drawn around.
const BETELGEUSE_HR = 2061;
const RIGEL_HR = 1713;
const STAR_TINTS: Record<number, string> = {
  [BETELGEUSE_HR]: "#F2B58A",
  [RIGEL_HR]: "#CFE0FF",
};

const SIZE = 400;
const CENTRE = SIZE / 2;
const RADIUS_PX = 175;
// IBM Plex Mono at 11px: each character is 0.6em wide.
const LABEL_CHAR_WIDTH = 6.6;
const BAND_HALF_WIDTH_DEG = 10;

export interface FigureSpec {
  /** Pairs of HR numbers to join. */
  lines: Array<[number, number]>;
  /** Stars this tradition singles out, drawn with a ring. */
  rings: number[];
  /** The Maya hearth fire: the Orion Nebula drawn as a warm glow instead of a haze. */
  warmNebula: boolean;
  /** For the caption: whose figure the lines show. */
  traditionLabel: string;
}

export function StarFigure({
  view,
  frame,
  figure,
  compact = false,
}: {
  view: ObjectView;
  frame: ViewFrame;
  figure: FigureSpec;
  /** Index-card size: no labels, no equator caption. */
  compact?: boolean;
}) {
  const id = useId();
  const titleId = `${id}-title`;
  const descId = `${id}-desc`;

  const position = (hr: number) => frame.stars[String(hr)];
  const anchor = view.memberStars.length > 0 ? view.memberStars : Object.keys(view.stars).map(Number);
  const centre = centroid(anchor.map(position).filter((p): p is [number, number] => !!p));
  const project = projector(centre, view.viewRadiusDeg, CENTRE, CENTRE, RADIUS_PX);

  const drawn = Object.values(view.stars)
    .map((star) => {
      const p = position(star.hr);
      const xy = p ? project(p[0], p[1]) : null;
      return xy ? { ...star, ...xy } : null;
    })
    .filter((s): s is NonNullable<typeof s> => s !== null)
    .filter((s) => s.x > 0 && s.x < SIZE && s.y > 0 && s.y < SIZE)
    // Faint first so bright stars paint over them.
    .sort((a, b) => b.vmag - a.vmag);

  const at = new Map(drawn.map((s) => [s.hr, s]));
  const singled = new Set([...view.memberStars, ...figure.rings, ...figure.lines.flat()]);

  // Label the brightest singled-out stars first and skip any that would overlap one
  // already labelled: the Pleiades are a cluster, and nine names on top of each other
  // read as none.
  // Each label is tested as a box against the boxes already placed, since a name is
  // wide and short: Orion's three belt stars are close enough that their names would
  // print over each other. Only the brightest of such a group is named.
  const labelled: Array<(typeof drawn)[number] & { right: boolean; box: Box }> = [];
  if (!compact) {
    for (const star of [...drawn].sort((a, b) => a.vmag - b.vmag)) {
      if (star.hr === view.orionNebula) continue;
      if (!singled.has(star.hr) || star.name === star.designation) continue;
      const right = star.x < SIZE - 90;
      const box = labelBox(star.x, star.y, starRadius(star.vmag), star.name, right);
      if (labelled.some((o) => overlaps(o.box, box))) continue;
      labelled.push({ ...star, right, box });
    }
  }

  const equator = pathThrough(
    equatorPoints().map(([ra, dec]) => project(ra, dec)),
    SIZE,
  );
  const equatorLabel = equatorLabelPoint(equatorPoints().map(([ra, dec]) => project(ra, dec)));

  const galaxy =
    view.kind === "band"
      ? pathThrough(
          circleAroundPole([frame.galacticPole.ra_deg, frame.galacticPole.dec_deg]).map(
            ([ra, dec]) => project(ra, dec),
          ),
          SIZE,
        )
      : null;
  // A schematic band about 20 degrees wide: the stroke width is that angle at the
  // chart's centre scale, where stereographic distortion is least.
  const bandWidth =
    (RADIUS_PX / (2 * Math.tan((view.viewRadiusDeg * Math.PI) / 360))) *
    ((2 * BAND_HALF_WIDTH_DEG * Math.PI) / 180);

  const nebula = at.get(view.orionNebula);
  const scale = compact ? 1.3 : 1;
  const named = drawn
    .filter((s) => singled.has(s.hr) && s.hr !== view.orionNebula)
    .sort((a, b) => a.vmag - b.vmag)
    .map((s) => (s.name === s.designation ? s.designation : `${s.name} (${s.designation})`));
  const lineNames = figure.lines
    .map(([a, b]) => [at.get(a), at.get(b)])
    .filter(([a, b]) => a && b)
    .map(([a, b]) => `${a!.name} to ${b!.name}`);

  return (
    <svg
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      role="img"
      aria-labelledby={`${titleId} ${descId}`}
      className="block h-auto w-full rounded-[10px]"
    >
      <title id={titleId}>
        {`${view.label} in ${formatYear(frame.year)}, ${figure.traditionLabel} figure`}
      </title>
      <desc id={descId}>
        {`Stars shown: ${named.join(", ") || "none"}.`}
        {lineNames.length > 0 ? ` Lines join ${lineNames.join("; ")}.` : " No figure lines."}
        {galaxy ? " A shaded band marks the Milky Way along galactic latitude 0." : ""}
      </desc>

      <rect width={SIZE} height={SIZE} className="fill-ink-950" />

      {galaxy && (
        <path
          d={galaxy}
          className="stroke-lapis-300"
          strokeOpacity={0.18}
          strokeWidth={bandWidth}
          strokeLinecap="round"
          fill="none"
        />
      )}

      {equator && (
        <path
          d={equator}
          className="stroke-ink-700"
          strokeWidth={1}
          strokeDasharray="5 5"
          fill="none"
        />
      )}
      {!compact && equatorLabel && (
        <text
          x={equatorLabel.x}
          y={equatorLabel.y - 6}
          className="fill-ink-300 font-mono"
          fontSize={11}
        >
          Celestial equator
        </text>
      )}

      {nebula &&
        (figure.warmNebula ? (
          <g>
            <circle cx={nebula.x} cy={nebula.y} r={14} className="fill-terra-400" opacity={0.35} />
            <circle cx={nebula.x} cy={nebula.y} r={7} className="fill-gold-300" opacity={0.6} />
          </g>
        ) : (
          <circle cx={nebula.x} cy={nebula.y} r={9} className="fill-lapis-300" opacity={0.3} />
        ))}

      {figure.lines.map(([a, b]) => {
        const p = at.get(a);
        const q = at.get(b);
        if (!p || !q) return null;
        return (
          <line
            key={`${a}-${b}`}
            x1={p.x}
            y1={p.y}
            x2={q.x}
            y2={q.y}
            className="stroke-gold-300"
            strokeWidth={1.6}
            strokeOpacity={0.85}
          />
        );
      })}

      {drawn.map((star) =>
        star.hr === view.orionNebula ? null : (
          <circle
            key={star.hr}
            cx={star.x}
            cy={star.y}
            r={starRadius(star.vmag, scale)}
            className={STAR_TINTS[star.hr] ? undefined : "fill-ink-50"}
            fill={STAR_TINTS[star.hr]}
          />
        ),
      )}

      {figure.rings.map((hr) => {
        const star = at.get(hr);
        if (!star) return null;
        return (
          <circle
            key={`ring-${hr}`}
            cx={star.x}
            cy={star.y}
            r={starRadius(star.vmag, scale) + 4}
            className="stroke-gold-300"
            strokeWidth={1.2}
            fill="none"
          />
        );
      })}

      {labelled.map((star) => {
        // Labels on the right of the star unless that would run off the chart.
        const right = star.right;
        return (
          <text
            key={`label-${star.hr}`}
            x={star.x + (right ? 1 : -1) * (starRadius(star.vmag) + 5)}
            y={star.y + 4}
            textAnchor={right ? "start" : "end"}
            className="fill-ink-200 font-mono"
            fontSize={11}
          >
            {star.name}
          </text>
        );
      })}
    </svg>
  );
}

interface Box {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/** The box a star's name occupies, padded by 2 units, including the star itself. */
function labelBox(x: number, y: number, r: number, name: string, right: boolean): Box {
  const width = name.length * LABEL_CHAR_WIDTH + r + 5;
  return right
    ? { x0: x - r - 2, y0: y - 8, x1: x + width + 2, y1: y + 8 }
    : { x0: x - width - 2, y0: y - 8, x1: x + r + 2, y1: y + 8 };
}

function overlaps(a: Box, b: Box): boolean {
  return a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
}

/** A point on the equator inside the chart, towards its left edge, for the caption. */
function equatorLabelPoint(points: Array<{ x: number; y: number } | null>) {
  const visible = points.filter(
    (p): p is { x: number; y: number } =>
      p !== null && p.x > 12 && p.x < SIZE - 120 && p.y > 24 && p.y < SIZE - 12,
  );
  if (visible.length === 0) return null;
  return visible.reduce((best, p) => (p.x < best.x ? p : best));
}

/** Venus has no star figure: its angle from the Sun through one synodic cycle instead. */
export function VenusCycleFigure({
  samples,
  year,
  compact = false,
}: {
  samples: Array<{ day: number; elongation_deg: number }>;
  year: number;
  compact?: boolean;
}) {
  const id = useId();
  const width = 400;
  const height = compact ? 400 : 260;
  const padX = compact ? 16 : 44;
  const padY = 24;
  const maxDay = samples[samples.length - 1]?.day ?? 584;
  const limit = 50;
  const x = (day: number) => padX + ((width - 2 * padX) * day) / maxDay;
  const y = (deg: number) => height / 2 - ((height / 2 - padY) * deg) / limit;
  const d = samples
    .map((s, i) => `${i === 0 ? "M" : "L"}${x(s.day).toFixed(1)} ${y(s.elongation_deg).toFixed(1)}`)
    .join("");
  const east = Math.max(...samples.map((s) => s.elongation_deg));
  const west = Math.max(...samples.map((s) => -s.elongation_deg));

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-labelledby={`${id}-title ${id}-desc`}
      className="block h-auto w-full rounded-[10px]"
    >
      <title id={`${id}-title`}>{`Venus through one 584-day cycle from ${formatYear(year)}`}</title>
      <desc id={`${id}-desc`}>
        {`Venus' angle from the Sun, day by day. Above the line it is east of the Sun and can be an evening star, reaching ${Math.round(east)} degrees; below, west of the Sun and a possible morning star, reaching ${Math.round(west)} degrees.`}
      </desc>
      <rect width={width} height={height} className="fill-ink-950" />
      <line
        x1={padX}
        x2={width - padX}
        y1={y(0)}
        y2={y(0)}
        className="stroke-ink-700"
        strokeDasharray="5 5"
      />
      <path d={d} className="stroke-gold-300" strokeWidth={2} fill="none" />
      {!compact && (
        <g className="fill-ink-300 font-mono" fontSize={11}>
          <text x={padX} y={padY - 8}>
            Evening star (east of the Sun)
          </text>
          <text x={padX} y={height - 8}>
            Morning star (west of the Sun)
          </text>
          <text x={width - padX} y={y(0) - 6} textAnchor="end">
            Sun
          </text>
          <text x={padX - 6} y={y(40) + 4} textAnchor="end">
            40°
          </text>
          <text x={padX - 6} y={y(-40) + 4} textAnchor="end">
            40°
          </text>
        </g>
      )}
    </svg>
  );
}
