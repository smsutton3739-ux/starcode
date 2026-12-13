import type { Metadata } from "next";
import { BirthSkyForm } from "@/components/BirthSkyForm";

export const metadata: Metadata = {
  title: "Your birth sky",
  description:
    "The real sky on your birth date, read through six traditions: Babylonian, Greco-Roman, Egyptian, Vedic, Chinese and Maya, each from its own home city.",
  alternates: { canonical: "/birth-sky" },
};

/**
 * Birth Sky. The page is a frame; the form and the results are client components so
 * the front page can reuse them unchanged (Part 4B).
 *
 * The results are computed for each tradition's home city, not for where the visitor
 * was born, and the lede says so: the panels show what a sky-watcher in Babylon or Tikal
 * would have seen on that date, which is a different and more interesting thing than a
 * horoscope, and the copy should not let it be mistaken for one.
 */
export default function BirthSkyPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <p className="eyebrow">Six ancient skies</p>
      <h1 className="mt-3 font-display text-5xl font-normal tracking-tight sm:text-6xl">
        Your birth sky
      </h1>
      <p className="mt-4 max-w-[640px] font-body text-[19px] leading-relaxed text-ink-700 dark:text-ink-200">
        The real sky on your date, read through six traditions. Each panel shows what someone
        in that tradition&apos;s home city would have seen, and the names and stories they gave
        those stars.
      </p>
      <div className="mt-8">
        <BirthSkyForm />
      </div>
    </div>
  );
}
