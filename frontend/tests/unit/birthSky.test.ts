import { describe, expect, it } from "vitest";
import { timeZones, utcOffsetMinutes } from "@/lib/birthSky";

/**
 * The offset must be the one in force on the date entered, not today's. These cases are
 * the published rules of each zone (UK and US summer time, India's fixed +05:30).
 */
describe("utcOffsetMinutes", () => {
  it("uses summer time in a summer month", () => {
    expect(utcOffsetMinutes("1990-07-04", "12:00", "Europe/London")).toBe(60);
    expect(utcOffsetMinutes("1990-07-04", "12:00", "America/New_York")).toBe(-240);
  });

  it("uses standard time in a winter month", () => {
    expect(utcOffsetMinutes("1990-01-04", "12:00", "Europe/London")).toBe(0);
    expect(utcOffsetMinutes("1990-01-04", "12:00", "America/New_York")).toBe(-300);
  });

  it("handles half-hour zones and no time at all", () => {
    expect(utcOffsetMinutes("2001-03-15", null, "Asia/Kolkata")).toBe(330);
  });

  it("is zero in UTC, even far from today", () => {
    expect(utcOffsetMinutes("1066-10-14", "09:00", "UTC")).toBe(0);
    expect(utcOffsetMinutes("2999-12-31", null, "UTC")).toBe(0);
  });

  it("settles on the far side of a clock change", () => {
    // US clocks went forward at 02:00 on 9 March 2025; 03:30 that day is daylight time.
    expect(utcOffsetMinutes("2025-03-09", "03:30", "America/New_York")).toBe(-240);
    expect(utcOffsetMinutes("2025-03-09", "01:30", "America/New_York")).toBe(-300);
  });
});

describe("timeZones", () => {
  it("puts the visitor's own zone first, then UTC, without repeats", () => {
    const zones = timeZones("Europe/Paris");
    expect(zones[0]).toBe("Europe/Paris");
    expect(zones[1]).toBe("UTC");
    expect(new Set(zones).size).toBe(zones.length);
  });
});
