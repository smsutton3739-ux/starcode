import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { objectView, skyObjects } from "@/lib/astromyth";
import { SkyMythExplorer } from "@/components/SkyMythExplorer";
import { SkyMythPanel } from "@/components/SkyMythPanel";
import type { FigureSpec } from "@/components/StarFigure";

/**
 * One sky object seen by six traditions. Generated at build time from
 * data/astromyth.json (decision D4): no API call, so a sleeping backend never delays it
 * and a crawler gets every tradition's text in the HTML.
 */

// Only the eight objects in the export exist; any other slug is a 404 at the edge rather
// than a request that tries to render at runtime.
export const dynamicParams = false;

export function generateStaticParams() {
  return skyObjects().map((o) => ({ slug: o.slug }));
}

type Params = Promise<{ slug: string }>;

// The approved preview's lede is for Orion; the other kinds of object get the same
// sentence shape with the noun that is true of them.
const LEDES: Record<string, string> = {
  asterism:
    "One pattern of stars, seen six ways. Pick a tradition to see its name, its story and its figure drawn on the real stars.",
  star: "One star, seen six ways. Pick a tradition to see its name and its story, with the star drawn where it really stood.",
  band: "One band of light, seen six ways. Pick a tradition to see its name and its story, with the stars it placed beside the band.",
  planet:
    "One planet, seen six ways. Pick a tradition to see its name and its story, beside the cycle that makes Venus a morning star and an evening star.",
};

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { slug } = await params;
  const view = objectView(slug);
  if (!view) return {};
  const names = view.panels
    .filter((p) => p.entry.status === "attested")
    .map((p) => p.tradition.label);
  return {
    title: `${view.label} in six sky traditions`,
    description: `What ${names.join(", ")} sources called ${view.label}, what they told about it, and where it stood in the real sky from 3000 BCE to 2000 CE.`,
    alternates: { canonical: `/sky-myths/${slug}` },
  };
}

export default async function SkyObjectPage({ params }: { params: Params }) {
  const { slug } = await params;
  const view = objectView(slug);
  if (!view) notFound();

  const figures: FigureSpec[] = view.panels.map((p) => {
    const attested = p.entry.status === "attested" ? p.entry : null;
    return {
      lines: attested?.figure_lines ?? [],
      rings: attested?.highlight_stars ?? [],
      // The Maya hearth: the nebula between the three hearthstones is the fire.
      warmNebula: slug === "orion" && p.tradition.key === "maya",
      traditionLabel: p.tradition.label,
    };
  });
  const figureBases = view.panels.map((p) =>
    p.entry.status === "attested" ? p.entry.figure_basis : null,
  );

  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <nav aria-label="Breadcrumb" className="font-mono text-xs text-ink-600 dark:text-ink-300">
        <ol className="flex gap-2">
          <li>
            <Link href="/sky-myths" className="underline underline-offset-2 hover:text-ink-900 dark:hover:text-ink-100">
              Sky myths
            </Link>
          </li>
          <li aria-hidden="true">/</li>
          <li aria-current="page">{view.label}</li>
        </ol>
      </nav>
      <h1 className="mt-3 font-display text-5xl font-normal tracking-tight sm:text-6xl">
        {view.label}
      </h1>
      <p className="mt-4 max-w-[640px] font-body text-[19px] leading-relaxed text-ink-700 dark:text-ink-200">
        {LEDES[view.kind]}
      </p>

      <SkyMythExplorer
        view={view}
        figures={figures}
        figureBases={figureBases}
        initialYear={view.panels[0]!.tradition.reference_year}
        panels={view.panels.map((panel) => (
          <SkyMythPanel
            key={panel.tradition.key}
            view={view}
            panel={panel}
            reviewedNote={view.notes.reviewed}
          />
        ))}
      />
    </div>
  );
}
