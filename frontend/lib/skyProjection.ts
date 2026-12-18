/**
 * Stereographic projection of the celestial sphere for the Sky Myths charts.
 *
 * Stereographic because it is conformal: a figure keeps its shape anywhere on the chart,
 * so Orion looks like Orion whether it is drawn at the centre or the edge. The chart is
 * drawn as the sky is seen looking up, east to the left.
 *
 * Pure functions, no DOM, so the server-rendered mini figures and the client chart draw
 * the same thing and the geometry is unit-tested.
 */

const RAD = Math.PI / 180;

export type Vec3 = [number, number, number];

export function toVector(raDeg: number, decDeg: number): Vec3 {
  const ra = raDeg * RAD;
  const dec = decDeg * RAD;
  return [Math.cos(dec) * Math.cos(ra), Math.cos(dec) * Math.sin(ra), Math.sin(dec)];
}

export function toRaDec([x, y, z]: Vec3): [number, number] {
  const norm = Math.hypot(x, y, z);
  const ra = (Math.atan2(y, x) / RAD + 360) % 360;
  return [ra, Math.asin(z / norm) / RAD];
}

/** Degrees between two positions. */
export function separation(a: [number, number], b: [number, number]): number {
  const [ax, ay, az] = toVector(a[0], a[1]);
  const [bx, by, bz] = toVector(b[0], b[1]);
  const dot = Math.min(1, Math.max(-1, ax * bx + ay * by + az * bz));
  return Math.acos(dot) / RAD;
}

/** The direction halfway among a set of positions (mean of unit vectors). */
export function centroid(points: Array<[number, number]>): [number, number] {
  const sum: Vec3 = [0, 0, 0];
  for (const [ra, dec] of points) {
    const v = toVector(ra, dec);
    sum[0] += v[0];
    sum[1] += v[1];
    sum[2] += v[2];
  }
  return toRaDec(sum);
}

export interface Projector {
  /** Chart coordinates for a sky position, or null if it is too far round the sphere. */
  (raDeg: number, decDeg: number): { x: number; y: number } | null;
}

/**
 * A projector centred on `centre` that maps a circle of `radiusDeg` onto a circle of
 * `radiusPx` around (`cx`, `cy`).
 */
export function projector(
  centre: [number, number],
  radiusDeg: number,
  cx: number,
  cy: number,
  radiusPx: number,
): Projector {
  const ra0 = centre[0] * RAD;
  const dec0 = centre[1] * RAD;
  const sinD0 = Math.sin(dec0);
  const cosD0 = Math.cos(dec0);
  // Stereographic radius of a point c from the centre is 2 tan(c / 2).
  const scale = radiusPx / (2 * Math.tan((radiusDeg * RAD) / 2));

  return (raDeg, decDeg) => {
    const ra = raDeg * RAD;
    const dec = decDeg * RAD;
    const cosC = sinD0 * Math.sin(dec) + cosD0 * Math.cos(dec) * Math.cos(ra - ra0);
    // Points more than ~150 degrees away project far off the chart; drop them rather
    // than return coordinates in the thousands that a path would draw across the view.
    if (cosC < -0.85) return null;
    const k = (2 * scale) / (1 + cosC);
    const x = k * Math.cos(dec) * Math.sin(ra - ra0);
    const y = k * (cosD0 * Math.sin(dec) - sinD0 * Math.cos(dec) * Math.cos(ra - ra0));
    // East to the left, north up.
    return { x: cx - x, y: cy - y };
  };
}

/**
 * SVG path data for a curve on the sky, broken wherever it leaves the box
 * [-margin, size + margin], so a great circle clipped by the chart draws as the visible
 * arcs only.
 */
export function pathThrough(
  points: Array<{ x: number; y: number } | null>,
  size: number,
  margin = 40,
): string {
  const inside = (p: { x: number; y: number } | null): p is { x: number; y: number } =>
    p !== null && p.x > -margin && p.x < size + margin && p.y > -margin && p.y < size + margin;
  let d = "";
  let pen = false;
  for (const p of points) {
    if (inside(p)) {
      d += `${pen ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
      pen = true;
    } else {
      pen = false;
    }
  }
  return d;
}

/** Points along the celestial equator, every `stepDeg` of right ascension. */
export function equatorPoints(stepDeg = 2): Array<[number, number]> {
  const points: Array<[number, number]> = [];
  for (let ra = 0; ra <= 360; ra += stepDeg) points.push([ra, 0]);
  return points;
}

/**
 * Points on the small circle at angular distance `90 - latitudeDeg` from `pole`: with
 * latitude 0 this is the great circle the pole defines (the galactic equator, given the
 * north galactic pole of date).
 */
export function circleAroundPole(
  pole: [number, number],
  latitudeDeg = 0,
  stepDeg = 2,
): Array<[number, number]> {
  const n = toVector(pole[0], pole[1]);
  // Any vector not parallel to n, made perpendicular to it.
  const seed: Vec3 = Math.abs(n[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const dot = seed[0] * n[0] + seed[1] * n[1] + seed[2] * n[2];
  const u = normalise([seed[0] - dot * n[0], seed[1] - dot * n[1], seed[2] - dot * n[2]]);
  const v: Vec3 = [
    n[1] * u[2] - n[2] * u[1],
    n[2] * u[0] - n[0] * u[2],
    n[0] * u[1] - n[1] * u[0],
  ];
  const cosB = Math.cos(latitudeDeg * RAD);
  const sinB = Math.sin(latitudeDeg * RAD);
  const points: Array<[number, number]> = [];
  for (let t = 0; t <= 360; t += stepDeg) {
    const c = Math.cos(t * RAD);
    const s = Math.sin(t * RAD);
    points.push(
      toRaDec([
        cosB * (c * u[0] + s * v[0]) + sinB * n[0],
        cosB * (c * u[1] + s * v[1]) + sinB * n[1],
        cosB * (c * u[2] + s * v[2]) + sinB * n[2],
      ]),
    );
  }
  return points;
}

function normalise([x, y, z]: Vec3): Vec3 {
  const n = Math.hypot(x, y, z);
  return [x / n, y / n, z / n];
}

/** Star radius in chart units by visual magnitude: brighter is larger. */
export function starRadius(vmag: number, scale = 1): number {
  return Math.max(2.4, 7 - 1.6 * vmag) * scale;
}
