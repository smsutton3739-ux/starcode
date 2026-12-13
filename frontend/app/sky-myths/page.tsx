import type { Metadata } from "next";
import Link from "next/link";
import { loadAstromyth, objectView } from "@/lib/astromyth";
import { StarFigure, VenusCycleFigure } from "@/components/StarFigure";
import type { ObjectView } from "@/lib/astromythTypes";

export const metadata: Metadata = {
  title: "Sky myths",
  description:
    "Eight sky objects as six traditions named them: Babylonian, Greco-Roman, Egyptian, Vedic, Chinese and Maya. Each drawn on the real stars, with its sources.",
  alternates: { canonical: "/sky-myths" },
};

// The mini figures show the sky of 2000 CE: the one a reader can go outside and check.
const CARD_YEAR = 2000;

/**
 * The Sky Myths index: one card per object. Static, like the object pages (decision D4).
 */
export default function SkyMythsIndex() {
  const data = loadAstromyth();
  const views = data.objects
    .map((o) => objectView(o.slug))
    .filter((v): v is ObjectView => v !== null);

  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <p className="eyebrow">Astromythology</p>
      <h1 className="mt-3 font-display text-5xl font-normal tracking-tight sm:text-6xl">
        Sky myths
      </h1>
      <p className="mt-4 max-w-[640px] font-body text-[19px] leading-relaxed text-ink-700 dark:text-ink-200">
        The same stars, named by six traditions: Babylonian, Greco-Roman, Egyptian, Vedic,
        Chinese and Maya. Each page draws the real sky, says what each tradition called it
        and what it told about it, and names the sources. Where our sources record nothing,
        the page says so.
      </p>

      <ul aria-label="Sky objects" className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        {views.map((view) => (
          <li key={view.slug}>
            <ObjectCard view={view} />
          </li>
        ))}
      </ul>
    </div>
  );
}

function ObjectCard({ view }: { view: ObjectView }) {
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
      <h2 className="mt-3 font-display text-2xl font-normal group-hover:underline">
        {view.label}
      </h2>
      <p className="mt-1 text-sm text-ink-600 dark:text-ink-300">
        Named in {attested.length} of {view.panels.length} traditions
      </p>
      <p className="mt-1 font-body text-sm italic text-ink-700 dark:text-ink-200">
        {names.join(", ")}
      </p>
    </Link>
  );
}
