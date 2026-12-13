import type { Metadata } from "next";
import { SkyObjectCard, skyObjectCards } from "@/components/SkyObjectCard";

export const metadata: Metadata = {
  title: "Sky myths",
  description:
    "Eight sky objects as six traditions named them: Babylonian, Greco-Roman, Egyptian, Vedic, Chinese and Maya. Each drawn on the real stars, with its sources.",
  alternates: { canonical: "/sky-myths" },
};

/**
 * The Sky Myths index: one card per object. Static, like the object pages (decision D4).
 */
export default function SkyMythsIndex() {
  const views = skyObjectCards();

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
            <SkyObjectCard view={view} />
          </li>
        ))}
      </ul>
    </div>
  );
}
