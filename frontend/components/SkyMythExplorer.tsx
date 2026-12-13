"use client";

import { useState, type ReactNode } from "react";
import type { ObjectView } from "@/lib/astromythTypes";
import { formatYear } from "@/lib/claims";
import { degrees, poleStarText } from "@/lib/skyText";
import { EpochSlider, nearestFrame } from "./EpochSlider";
import { StarFigure, VenusCycleFigure, type FigureSpec } from "./StarFigure";
import { TraditionTabs } from "./TraditionTabs";

/**
 * The interactive half of a Sky Myths object page: the chart, the epoch slider and the
 * tradition tabs, which share two pieces of state (which tradition, which epoch).
 *
 * The tab panels' text is rendered on the server and passed in as `panels`, so it is in
 * the static HTML and never re-computed here. The slider is deliberately independent of
 * the tabs: switching tradition changes the figure, not the year, so a reader comparing
 * two traditions' figures is comparing them on the same sky.
 */
export function SkyMythExplorer({
  view,
  figures,
  figureBases,
  panels,
  initialYear,
}: {
  view: ObjectView;
  figures: FigureSpec[];
  figureBases: Array<string | null>;
  panels: ReactNode[];
  initialYear: number;
}) {
  const years = view.frames.map((f) => f.year);
  const [tab, setTab] = useState(0);
  const [frameIndex, setFrameIndex] = useState(() => nearestFrame(years, initialYear));
  const frame = view.frames[frameIndex]!;
  const figure = figures[tab]!;
  const yearText = formatYear(frame.year);

  let caption: string;
  if (view.kind === "planet") {
    caption = `Venus' angle from the Sun through one cycle from 1 January ${yearText}, computed by the astronomy engine.`;
  } else {
    const lines =
      figure.lines.length > 0
        ? `Lines show the ${figure.traditionLabel} figure.`
        : `No figure lines are drawn for the ${figure.traditionLabel} tab.`;
    caption = `Star positions from the Bright Star Catalogue (J2000), moved to ${yearText} for precession and proper motion. ${lines}`;
    if (view.kind === "band") {
      caption += " The band is schematic: about 20° wide, centred on galactic latitude 0.";
    }
  }
  const basis = figure.lines.length > 0 ? figureBases[tab] : null;

  return (
    <div className="mt-8 flex flex-wrap items-start gap-6">
      <section
        aria-label="Sky chart"
        className="card min-w-0 p-4"
        style={{ flex: "1 1 400px" }}
      >
        {view.kind === "planet" ? (
          frame.venus && <VenusCycleFigure samples={frame.venus} year={frame.year} />
        ) : (
          <StarFigure view={view} frame={frame} figure={figure} />
        )}
        <p className="mt-3 text-sm text-ink-600 dark:text-ink-300">{caption}</p>
        {basis && <p className="mt-1 text-sm text-ink-600 dark:text-ink-300">{basis}</p>}

        <div className="mt-4 border-t border-ink-200 pt-4 dark:border-ink-800">
          <EpochSlider years={years} index={frameIndex} onChange={setFrameIndex} />
          <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
            <div>
              <dt className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
                Pole star
              </dt>
              <dd className="mt-1" data-testid="pole-star">
                {poleStarText(frame.poleStar)}
              </dd>
            </div>
            {view.referenceStar && frame.referenceDec !== null && (
              <div>
                <dt className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
                  {view.referenceStar.name}
                </dt>
                <dd className="mt-1">Declination {degrees(frame.referenceDec)}</dd>
              </div>
            )}
            {view.kind === "band" && (
              <div>
                <dt className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
                  North galactic pole
                </dt>
                <dd className="mt-1">Declination {degrees(frame.galacticPole.dec_deg)}</dd>
              </div>
            )}
          </dl>
        </div>
      </section>

      <div className="min-w-0" style={{ flex: "999 1 560px" }}>
        <TraditionTabs
          idPrefix={view.slug}
          tabs={view.panels.map((p) => ({ key: p.tradition.key, label: p.tradition.label }))}
          panels={panels}
          selected={tab}
          onSelect={setTab}
        />
      </div>
    </div>
  );
}
