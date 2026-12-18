import Link from "next/link";
import { ClaimCard } from "./ClaimCard";
import type { Claim, SkyMythCell, SkyMythsData } from "@/lib/types";

/**
 * The body of a report's Sky Myths section ("Find the sky myths" mode).
 *
 * Laid out by the section's data (which objects, which traditions, which cells are
 * empty) and filled from its claims. An empty cell is shown as "No entry" with the
 * grid's own sentence, never as a gap: absence in the grid is a result.
 */
export function SkyMythsReport({ data, claims }: { data: SkyMythsData; claims: Claim[] }) {
  const notes = claims.filter(
    (claim) => claim.payload?.kind === "text_note" && claim.claim_type !== "ai_hypothesis",
  );
  const calculations = claims.filter((claim) => claim.claim_type === "astronomical_calculation");
  const hypotheses = claims.filter(
    (claim) =>
      claim.claim_type === "ai_hypothesis" &&
      (claim.payload?.kind === "hypothesis" || claim.payload?.kind === "text_note"),
  );
  const anyLocked = claims.some((claim) => claim.locked === true);
  const synthesisNote =
    data.synthesis && data.synthesis.status !== "succeeded" ? data.synthesis.note : null;

  return (
    <div className="mt-3 space-y-8">
      <p className="text-ink-700 dark:text-ink-300">{countSentence(data)}</p>

      <div className="flex flex-wrap gap-4">
        <Box title="Text analysis">
          {notes.length > 0 ? (
            <div className="space-y-3">
              {notes.map((claim, index) => (
                <ClaimCard key={claim.id ?? `note-${index}`} claim={claim} />
              ))}
            </div>
          ) : (
            <p className="text-sm italic text-ink-600 dark:text-ink-400">
              {synthesisNote ?? "No notes on the text's own wording were produced."}
            </p>
          )}
        </Box>
        <Box title="Calculation">
          {calculations.length > 0 ? (
            <div className="space-y-3">
              {calculations.map((claim, index) => (
                <ClaimCard key={claim.id ?? `calc-${index}`} claim={claim} />
              ))}
            </div>
          ) : (
            <p className="text-sm italic text-ink-600 dark:text-ink-400">
              {data.computation_note}
            </p>
          )}
        </Box>
      </div>

      {data.objects.map((object) => (
        <div key={object.slug}>
          <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            <h3 className="font-display text-2xl">{object.label}</h3>
            <Link
              href={`/sky-myths/${object.slug}`}
              className="text-sm text-lapis-700 underline underline-offset-4 dark:text-lapis-300"
            >
              Open the {object.label} page
            </Link>
          </div>
          {object.surfaces.length > 0 && (
            <p className="mt-1 text-sm text-ink-600 dark:text-ink-400">
              Named in the text as {object.surfaces.map((s) => `“${s}”`).join(", ")}.
            </p>
          )}
          <ul
            className="mt-3 flex flex-wrap gap-3"
            aria-label={`${object.label} in six traditions`}
          >
            {object.cells.map((cell) => (
              <li key={cell.entry_id} className="flex" style={{ flex: "1 1 340px" }}>
                <Cell cell={cell} slug={object.slug} claims={claims} />
              </li>
            ))}
          </ul>
        </div>
      ))}

      {hypotheses.length > 0 && (
        <div className="rounded-lg border border-plum-300 p-4 dark:border-plum-700">
          <h3 className="font-display text-xl">AI hypotheses</h3>
          <p className="mt-1 text-sm text-ink-600 dark:text-ink-400">
            Possible links between this text and a tradition, proposed by a language model
            and tied to the entries above. Conjecture, not evidence.
          </p>
          <div className="mt-3 space-y-3">
            {hypotheses.map((claim, index) => (
              <ClaimCard key={claim.id ?? `hyp-${index}`} claim={claim} />
            ))}
          </div>
        </div>
      )}

      {anyLocked && (
        <p className="border-t border-ink-200 pt-3 text-sm text-ink-600 dark:border-ink-800 dark:text-ink-400">
          Interpretations are held back on the free plan. Their sources stay listed, and the
          calculations stay visible.{" "}
          <Link href="/pricing" className="underline underline-offset-2">
            See plans
          </Link>
        </p>
      )}
    </div>
  );
}

function Box({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section
      className="rounded-lg border border-ink-200 p-4 dark:border-ink-800"
      style={{ flex: "1 1 340px" }}
      aria-label={title}
    >
      <p className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
        {title}
      </p>
      <div className="mt-2">{children}</div>
    </section>
  );
}

function Cell({ cell, slug, claims }: { cell: SkyMythCell; slug: string; claims: Claim[] }) {
  if (cell.status !== "attested") {
    return (
      <article className="flex w-full flex-col rounded-lg border border-dashed border-ink-300 p-4 dark:border-ink-700">
        <p className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
          {cell.tradition_label}
        </p>
        <p className="mt-1 font-display text-[22px] leading-tight text-ink-600 dark:text-ink-400">
          No entry
        </p>
        <p className="mt-2 text-sm text-ink-600 dark:text-ink-400">{cell.note}</p>
      </article>
    );
  }

  const mine = claims.filter(
    (claim) => claim.payload?.sky_object === slug && claim.payload?.tradition === cell.tradition,
  );
  const identification = mine.find((claim) => claim.payload?.kind === "identification");
  const accounts = mine.filter((claim) => claim.payload?.kind === "account");
  const title =
    cell.transliteration && !cell.transliteration.startsWith(cell.native_name ?? "")
      ? `${cell.native_name} (${cell.transliteration})`
      : cell.native_name;

  if (!identification) {
    // The claim type is hidden by the report's filter. The name is still the grid's.
    return (
      <article className="flex w-full flex-col rounded-lg border border-ink-200 p-4 dark:border-ink-800">
        <p className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
          {cell.tradition_label}
        </p>
        <p className="mt-1 font-display text-[22px] leading-tight">{title}</p>
        <p className="mt-2 text-sm italic text-ink-500 dark:text-ink-400">
          Hidden by the current filter.
        </p>
      </article>
    );
  }

  return (
    <div className="w-full">
      <ClaimCard
        claim={identification}
        variant="compact"
        eyebrow={cell.tradition_label}
        title={title}
        related={accounts}
      />
    </div>
  );
}

function countSentence(data: SkyMythsData): string {
  const names = data.objects.map((object) => object.label);
  const found =
    names.length === 0
      ? "The text names none of the eight sky objects in the curated grid."
      : `The text names ${names.length} sky object${names.length === 1 ? "" : "s"} with curated entries: ${list(names)}.`;
  const missing =
    data.uncurated.length > 0
      ? ` It also names ${list(data.uncurated)}, with no curated entries yet.`
      : "";
  return found + missing;
}

function list(items: string[]): string {
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;
}
