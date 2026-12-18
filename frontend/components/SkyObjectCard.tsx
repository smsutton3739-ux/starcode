import Link from "next/link";
import { objectView, skyObjects } from "@/lib/astromyth";
import type { ObjectView } from "@/lib/astromythTypes";
import { StarFigure, VenusCycleFigure } from "./StarFigure";

/**
 * One sky object as a card: a mini figure, its name, and how many traditions name it.
 *
 * A server component, shared by the Sky Myths index and the front page. It reads the
 * full view on the server and hands the client figure only the one frame it draws, so a
 * page of eight cards ships eight frames rather than the 168 the data file holds.
 */

// The mini figures show the sky of 2000 CE: the one a reader can go outside and check.
const CARD_YEAR = 2000;

/** Every object's view, in the data file's order. Server only. */
export function skyObjectCards(): ObjectView[] {
  return skyObjects()
    .map((o) => objectView(o.slug))
    .filter((v): v is ObjectView => v !== null);
}

export function SkyObjectCard({
  view,
  headingLevel = 2,
}: {
  view: ObjectView;
  headingLevel?: 2 | 3;
}) {
  const Heading = headingLevel === 2 ? "h2" : "h3";
  const frame = view.frames.find((f) => f.year === CARD_YEAR) ?? view.frames.at(-1)!;
  // Only the one frame and none of the text reach the client component.
  const slim: ObjectView = { ...view, frames: [frame], panels: [] };
  const firstFigure = view.panels.find(
    (p) => p.entry.status === "attested" && p.entry.figure_lines.length > 0,
  );
  const attested = view.panels.filter((p) => p.entry.status === "attested");
  const names = attested
    .slice(0, 3)
    .map((p) => (p.entry.status === "attested" ? p.entry.native_name : ""));

  return (
    <Link
      href={`/sky-myths/${view.slug}`}
      className="card group block h-full p-3 transition-colors hover:border-gold-600 dark:hover:border-gold-300"
    >
      <div aria-hidden="true">
        {view.kind === "planet" ? (
          frame.venus && <VenusCycleFigure samples={frame.venus} year={frame.year} compact />
        ) : (
          <StarFigure
            view={slim}
            frame={frame}
            compact
            figure={{
              lines:
                firstFigure?.entry.status === "attested" ? firstFigure.entry.figure_lines : [],
              rings: [],
              warmNebula: false,
              traditionLabel: firstFigure?.tradition.label ?? "",
            }}
          />
        )}
      </div>
      <Heading className="mt-3 font-display text-2xl font-normal group-hover:underline">
        {view.label}
      </Heading>
      <p className="mt-1 text-sm text-ink-600 dark:text-ink-300">
        Named in {attested.length} of {view.panels.length} traditions
      </p>
      <p className="mt-1 font-body text-sm italic text-ink-700 dark:text-ink-200">
        {names.join(", ")}
      </p>
    </Link>
  );
}
