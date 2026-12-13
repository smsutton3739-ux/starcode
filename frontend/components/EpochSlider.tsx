"use client";

import { useId } from "react";
import { formatYear } from "@/lib/claims";

/**
 * Picks one of the precomputed 250-year sky frames. A native range input, so keyboard,
 * touch and screen readers get the platform's own behaviour; its label always names the
 * year shown, which is the one thing a reader needs from it.
 */

// Where the plan's preview put its tick labels: years a reader may recognise (the pole
// star changes and the Pyramid Texts), not frame boundaries.
const TICKS: Array<{ year: number; label: string }> = [
  { year: -2799, label: "2800 BCE" },
  { year: -2349, label: "2350" },
  { year: -999, label: "1000" },
  { year: 1, label: "1 CE" },
  { year: 2000, label: "2000" },
];

export function EpochSlider({
  years,
  index,
  onChange,
}: {
  years: number[];
  index: number;
  onChange: (index: number) => void;
}) {
  const id = useId();
  const label = `Sky in ${formatYear(years[index]!)}`;
  const last = years.length - 1;

  return (
    <div>
      <label htmlFor={id} className="block font-mono text-xs uppercase tracking-wider text-ink-700 dark:text-ink-200">
        {label}
      </label>
      <input
        id={id}
        type="range"
        min={0}
        max={last}
        step={1}
        value={index}
        onChange={(event) => onChange(Number(event.target.value))}
        aria-valuetext={label}
        className="mt-1 h-11 w-full cursor-pointer accent-gold-600 dark:accent-gold-300"
      />
      {/* Two rows: 2800 BCE and 2350 are 450 years apart, which on a phone-width slider
          is narrower than either label, so alternate ticks drop to the second row. */}
      <div aria-hidden="true" className="relative h-8 font-mono text-[11px] text-ink-600 dark:text-ink-300">
        {TICKS.map((tick, index) => {
          const at = fractionalIndex(years, tick.year) / last;
          const align =
            index === 0 ? "" : index === TICKS.length - 1 ? "-translate-x-full" : "-translate-x-1/2";
          return (
            <span
              key={tick.label}
              className={`absolute whitespace-nowrap ${align} ${index % 2 === 1 ? "top-4" : "top-0"}`}
              style={{ left: `${(at * 100).toFixed(2)}%` }}
            >
              {tick.label}
            </span>
          );
        })}
      </div>
    </div>
  );
}

/** Position of a year along the frame list, interpolating between frames. */
export function fractionalIndex(years: number[], year: number): number {
  if (year <= years[0]!) return 0;
  for (let i = 1; i < years.length; i += 1) {
    const hi = years[i]!;
    if (year <= hi) {
      const lo = years[i - 1]!;
      return i - 1 + (year - lo) / (hi - lo);
    }
  }
  return years.length - 1;
}

/** The frame nearest a year: where the slider starts for a tradition's epoch. */
export function nearestFrame(years: number[], year: number): number {
  let best = 0;
  years.forEach((y, i) => {
    if (Math.abs(y - year) < Math.abs(years[best]! - year)) best = i;
  });
  return best;
}
