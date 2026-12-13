import type { Metadata } from "next";
import Link from "next/link";
import { AnalyzeBox } from "@/components/AnalyzeBox";
import { BirthSkyForm } from "@/components/BirthSkyForm";
import { Logo } from "@/components/Logo";
import { SkyObjectCard, skyObjectCards } from "@/components/SkyObjectCard";

export const metadata: Metadata = {
  title: {
    absolute:
      "Starcode: your birth sky, and ancient texts read against the sky",
  },
  description:
    "See the real sky on your birth date as six ancient traditions named it, or paste an ancient text and get a sourced report that keeps evidence apart from interpretation.",
  alternates: { canonical: "/" },
};

/**
 * The homepage, top to bottom:
 *
 * 1. Birth Sky. The hook: anyone has a birth date, and almost nobody arrives holding
 *    an ancient text. The form and its results are the same client components as
 *    /birth-sky, and the results render in place under the form: no navigation, nothing
 *    in the URL, nothing in storage, because a birth date is personal and the page has
 *    no reason to keep it anywhere.
 * 2. Sky Myths: one card per sky object, leading from "what did they call these stars"
 *    to the explainer pages. Server-rendered; each card ships one frame, not 21.
 * 3. The analysis tool, exactly as it was (its headline is now an h2, because the page
 *    has one h1 and it belongs to the hook). For a visitor with a text in hand this is
 *    still one scroll away, and everything below the headline is unchanged: paste,
 *    press, wait.
 *
 * The hero form wakes the API on first focus. The free hosting tier sleeps, and a
 * minute's cold start on the first thing a visitor tries would read as a broken site.
 */
export default function HomePage() {
  const objects = skyObjectCards();
  return (
    <>
      <section
        aria-labelledby="hero-heading"
        className="mx-auto max-w-6xl px-4 pt-10 sm:pt-16"
      >
        <div className="text-center">
          <Logo className="mx-auto h-20 w-20 sm:h-24 sm:w-24" />
          <p className="eyebrow mt-5">Six ancient skies</p>
          <h1
            id="hero-heading"
            className="mt-3 font-display text-5xl font-normal tracking-tight sm:text-6xl"
          >
            Your birthday, under six ancient skies.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl font-body text-lg text-ink-600 dark:text-ink-300">
            Enter your birth date. See what a scribe in Babylon, a priest in
            Memphis and four other ancient sky-watchers saw that day, and the
            names they gave those stars.
          </p>
        </div>
        <div className="mt-8">
          <BirthSkyForm warmUp />
        </div>
      </section>

      <section
        aria-labelledby="sky-myths-strip"
        className="mx-auto max-w-6xl px-4 pt-20"
      >
        <h2 id="sky-myths-strip" className="font-display text-3xl font-normal">
          One sky, six traditions
        </h2>
        <ul
          aria-label="Sky objects"
          className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4"
        >
          {objects.map((view) => (
            <li key={view.slug}>
              <SkyObjectCard view={view} headingLevel={3} />
            </li>
          ))}
        </ul>
        <p className="mt-6">
          <Link
            href="/sky-myths"
            className="text-lapis-700 underline underline-offset-2 dark:text-lapis-200"
          >
            All sky myths
          </Link>
        </p>
      </section>

      <div className="mx-auto max-w-3xl px-4 pb-24 pt-20">
        <div className="animate-fade-in text-center">
          <p className="eyebrow">Ancient text &amp; sky analysis</p>
          <h2 className="mt-3 text-5xl font-normal tracking-tight sm:text-6xl">
            Paste the text.
            <br />
            Read the <em className="italic text-gold-600 dark:text-gold-400">sky</em> behind it.
          </h2>
          <p className="mx-auto mt-5 max-w-xl text-lg text-ink-600 dark:text-ink-300">
            Any ancient text, manuscript, prophecy, or historical document — analysed and
            returned as a report you can check, not one you have to take on faith.
          </p>
        </div>

        <AnalyzeBox />

        <section className="mt-20" aria-labelledby="how-it-reads">
          <h2 id="how-it-reads" className="eyebrow text-center">
            How a finding reads
          </h2>
          <p className="mx-auto mt-3 max-w-lg text-center text-sm text-ink-600 dark:text-ink-400">
            Every result is split the same way: what the text or the sky actually shows,
            and what that has been read to mean.
          </p>

          <div
            className="tablet mt-6"
            role="img"
            aria-label="Example split between an established fact and its interpretation"
          >
            <div className="tablet-half">
              <span className="eyebrow !text-ink-500 dark:!text-ink-400">Established</span>
              <p className="mt-2 font-display text-xl leading-snug sm:text-2xl">
                A total lunar eclipse occurred on 15 June 763 BCE, computed from the Meeus
                lunar algorithm.
              </p>
            </div>
            <div className="tablet-wedge" aria-hidden="true" />
            <div className="tablet-half">
              <span className="eyebrow !text-ink-500 dark:!text-ink-400">Interpreted</span>
              <p className="mt-2 font-display text-xl leading-snug sm:text-2xl">
                Assyriology has long associated this eclipse with the Bur-Sagale revolt
                recorded in the Assyrian eponym canon.
              </p>
            </div>
          </div>
        </section>

        <section
          className="mt-16 border-t border-ink-200 pt-10 dark:border-ink-800"
          aria-labelledby="what-you-get"
        >
          <h2 id="what-you-get" className="eyebrow text-center">
            What you get back
          </h2>
          <div className="mt-6 grid gap-5 sm:grid-cols-3">
            {[
              {
                title: "Everything is labelled",
                body: "Each finding is marked as source text, a calculation, verified history, a tradition's reading, scholarship, or an AI hypothesis. Speculation is never dressed up as fact.",
              },
              {
                title: "Real astronomy",
                body: "Eclipses, moon phases, planetary positions and conjunctions are computed from published algorithms, with the accuracy of each result stated alongside it.",
              },
              {
                title: "Dates you can check",
                body: "Twelve calendar systems convert to Gregorian dates. Where an exact conversion is impossible, the report says so and explains exactly what is blocking it.",
              },
            ].map((item) => (
              <div key={item.title} className="card p-5">
                <h3 className="font-display text-lg font-normal">{item.title}</h3>
                <p className="mt-2 text-sm text-ink-600 dark:text-ink-400">{item.body}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
