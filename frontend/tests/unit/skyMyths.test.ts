import { describe, expect, it } from "vitest";
import {
  centroid,
  circleAroundPole,
  projector,
  separation,
  starRadius,
} from "@/lib/skyProjection";
import {
  dayAndMonth,
  degrees,
  epochLabel,
  NO_VISIBILITY_VALUE,
  poleStarText,
  riseSentences,
  summariseVenus,
} from "@/lib/skyText";
import { fractionalIndex, nearestFrame } from "@/components/EpochSlider";
import { IDENTIFICATION_CONFIDENCE } from "@/lib/claims";
import { objectView, skyObjects } from "@/lib/astromyth";
import type { ReferencePlaceSky, Tradition } from "@/lib/astromythTypes";

const EM_DASH = "—";

describe("sky projection", () => {
  it("measures angles on the sphere", () => {
    // Betelgeuse to Rigel, J2000 (BSC5): about 18.6 degrees.
    expect(separation([88.7929, 7.4071], [78.6346, -8.2017])).toBeCloseTo(18.6, 1);
    expect(separation([10, 20], [10, 20])).toBe(0);
  });

  it("puts the centre at the middle and east on the left", () => {
    const project = projector([90, 0], 20, 200, 200, 175);
    expect(project(90, 0)).toEqual({ x: 200, y: 200 });
    // Larger right ascension is further east, which on a chart of the sky seen from
    // below is to the left.
    expect(project(95, 0)!.x).toBeLessThan(200);
    expect(project(90, 5)!.y).toBeLessThan(200);
    // The view radius lands on the drawing radius.
    expect(200 - project(110, 0)!.x).toBeCloseTo(175, 6);
  });

  it("drops points on the far side of the sky", () => {
    expect(projector([0, 0], 20, 200, 200, 175)(180, 0)).toBeNull();
  });

  it("draws a great circle 90 degrees from its pole", () => {
    const pole: [number, number] = [192.8595, 27.1283];
    for (const point of circleAroundPole(pole, 0, 30)) {
      expect(separation(pole, point)).toBeCloseTo(90, 6);
    }
  });

  it("finds the middle of a set of stars", () => {
    const [ra, dec] = centroid([
      [10, 0],
      [20, 0],
    ]);
    expect(ra).toBeCloseTo(15, 6);
    expect(dec).toBeCloseTo(0, 6);
  });

  it("sizes stars by magnitude with a floor", () => {
    expect(starRadius(-1.46)).toBeGreaterThan(starRadius(1.0));
    expect(starRadius(6)).toBe(2.4);
  });
});

describe("sky text", () => {
  it("formats engine dates and angles", () => {
    expect(dayAndMonth("-0999-06-12")).toBe("12 June");
    expect(dayAndMonth("0700-06-06")).toBe("6 June");
    expect(degrees(-8.11)).toBe("−8.1°");
    expect(degrees(27.13)).toBe("+27.1°");
  });

  it("labels reference epochs in BCE and says when one is contested", () => {
    const base = {
      key: "x",
      label: "X",
      home: { name: "H", latitude: 0, longitude: 0 },
      epoch_reason: "",
      epoch_contested: false,
      reference_epoch_range: null,
    };
    expect(epochLabel({ ...base, reference_epoch: -1000, reference_year: -999 } as Tradition)).toBe(
      "1000 BCE",
    );
    expect(
      epochLabel({
        ...base,
        reference_epoch: -800,
        reference_year: -799,
        reference_epoch_range: [-1000, -500],
        epoch_contested: true,
      } as Tradition),
    ).toBe("800 BCE (contested: 1000 to 500 BCE)");
  });

  const sky = (over: Partial<ReferencePlaceSky>): ReferencePlaceSky => ({
    reference_star: 1903,
    reference_dec_deg: -8.1,
    circumpolar: false,
    never_rises: false,
    heliacal: {
      rises_with_sun: { julian: "-0999-06-12", gregorian: "-0999-06-03", sun_depression_deg: 1 },
      sets_with_sun: null,
      first_visibility: null,
      last_visibility: null,
      blocker: "no sourced arcus visionis for this object",
      arcus_visionis: null,
    },
    ...over,
  });

  it("reports the gap rather than a date when there is no sourced visibility value", () => {
    const text = riseSentences(sky({}), -999, "Orion", "Alnilam", "Babylon", null);
    expect(text[0]).toBe(
      "Orion rises together with the Sun around 12 June (Julian). Computed for Alnilam.",
    );
    expect(text[1]).toBe(NO_VISIBILITY_VALUE);
  });

  it("never gives a rising date for a star that does not rise or set", () => {
    const always = riseSentences(sky({ circumpolar: true }), -999, "The Big Dipper", "Dubhe", "Babylon", null);
    expect(always.join(" ")).toMatch(/never sets/);
    expect(always.join(" ")).not.toMatch(/rises together/);
    const never = riseSentences(sky({ never_rises: true }), -999, "X", "Y", "Z", null);
    expect(never.join(" ")).toMatch(/never rises/);
  });

  it("names the sources of a visibility value it uses", () => {
    const withAv = sky({
      heliacal: {
        ...sky({}).heliacal,
        blocker: null,
        arcus_visionis: { low_deg: 9, high_deg: 11, source_keys: ["gautschy-2011"] },
        first_visibility: {
          earliest: { julian: "0139-07-18", gregorian: "0139-07-17", sun_depression_deg: 9 },
          nominal: { julian: "0139-07-20", gregorian: "0139-07-19", sun_depression_deg: 10 },
          latest: { julian: "0139-07-21", gregorian: "0139-07-20", sun_depression_deg: 11 },
        },
      },
    });
    const text = riseSentences(withAv, 139, "Sirius", "Sirius", "Memphis", "Gautschy 2011");
    expect(text[1]).toBe(
      "First dawn appearance around 20 July (Julian), between 18 July and 21 July, for the Sun 9° to 11° below the horizon (Gautschy 2011).",
    );
  });

  it("summarises the Venus cycle from its samples", () => {
    const summary = summariseVenus([
      { day: 0, elongation_deg: -10 },
      { day: 8, elongation_deg: 20 },
      { day: 16, elongation_deg: 46 },
      { day: 24, elongation_deg: -45 },
    ]);
    expect(summary).toEqual({ eveningDays: 16, morningDays: 8, greatestEast: 46, greatestWest: 45 });
  });

  it("says when no star is near the pole", () => {
    expect(poleStarText(null)).toBe("None within 10° of the pole");
    expect(poleStarText({ name: "Polaris", distance_from_pole_deg: 0.74 })).toBe(
      "Polaris, 0.7° from the pole",
    );
  });

  it("shows identification confidence as a word, never colour alone", () => {
    for (const tag of Object.values(IDENTIFICATION_CONFIDENCE)) {
      expect(tag.label).toMatch(/^[A-Z ]+$/);
    }
  });
});

describe("epoch slider", () => {
  const years = [-2999, -2749, -249, 1, 250, 2000];
  it("places ticks between frames and starts at the nearest one", () => {
    expect(fractionalIndex(years, -2999)).toBe(0);
    expect(fractionalIndex(years, 2000)).toBe(5);
    expect(fractionalIndex(years, -2874)).toBeCloseTo(0.5, 6);
    expect(nearestFrame(years, -999)).toBe(2);
  });
});

describe("the exported data, as the pages see it", () => {
  it("has eight objects, each with six traditions", () => {
    const objects = skyObjects();
    expect(objects).toHaveLength(8);
    for (const o of objects) {
      const view = objectView(o.slug)!;
      expect(view.panels).toHaveLength(6);
      expect(view.frames.length).toBeGreaterThan(10);
    }
  });

  it("puts every figure line's stars in the chart", () => {
    for (const o of skyObjects()) {
      const view = objectView(o.slug)!;
      for (const panel of view.panels) {
        if (panel.entry.status !== "attested") continue;
        for (const [a, b] of panel.entry.figure_lines) {
          expect(view.stars[String(a)], `${o.slug} ${a}`).toBeDefined();
          expect(view.stars[String(b)], `${o.slug} ${b}`).toBeDefined();
        }
      }
    }
  });

  it("resolves every source and leaves no em dash in the page text", () => {
    for (const o of skyObjects()) {
      const view = objectView(o.slug)!;
      for (const panel of view.panels) {
        for (const source of panel.sources) {
          expect(source.text).not.toMatch(/^Unresolved source key/);
        }
        expect(JSON.stringify(panel.entry)).not.toContain(EM_DASH);
      }
    }
  });

  it("computes Orion's calculation box at each tradition's own epoch", () => {
    const orion = objectView("orion")!;
    const babylon = orion.panels.find((p) => p.tradition.key === "babylonian")!;
    expect(babylon.tradition.reference_year).toBe(-999);
    // The plan's preview: Alnilam rises with the Sun at Babylon on 12 June (Julian) in
    // 1000 BCE. Part 1's engine gives the same day.
    expect(babylon.sky!.heliacal.rises_with_sun!.julian).toBe("-0999-06-12");
  });
});
