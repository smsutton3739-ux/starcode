"use client";

import { useState } from "react";
import Link from "next/link";
import { claimStyle, confidenceBand, confidenceColor } from "@/lib/claims";
import type { Claim } from "@/lib/types";

/**
 * One claim.
 *
 * The claim type badge is always visible and never optional. Reasoning, provenance and
 * citations sit behind a disclosure, because most readers want the statement and its
 * label; the ones who want to check the working can open it.
 */
export function ClaimCard({
  claim,
  variant = "full",
  eyebrow,
  title,
  related = [],
}: {
  claim: Claim;
  /**
   * `compact` is the Sky Myths report's per-tradition card: a label, a confidence tag,
   * a name, one line, and a pill per claim it holds. Same type styling, same locking
   * rule, same colour-is-never-the-only-signal badges; only the density differs.
   */
  variant?: "full" | "compact";
  eyebrow?: string;
  title?: string;
  /** Claims shown with this one in a compact card, such as the stories under a name. */
  related?: Claim[];
}) {
  if (variant === "compact") {
    return <CompactClaimCard claim={claim} eyebrow={eyebrow} title={title} related={related} />;
  }
  return <FullClaimCard claim={claim} />;
}

function FullClaimCard({ claim }: { claim: Claim }) {
  const [open, setOpen] = useState(false);
  const style = claimStyle(claim.claim_type);

  // Claims reach this component from two places — the API's ClaimOut and the claim
  // dicts embedded in a stored report — so the array is read defensively. A missing
  // citation list should render an empty section, never white-screen the report.
  const references = claim.references ?? [];

  // A withheld claim keeps its type, confidence and citations — only the readable
  // fields were replaced — so it renders as a real card with the content masked rather
  // than disappearing. A shorter report would misrepresent what the analysis found.
  const locked = claim.locked === true;

  // Locked claims keep their citations, and the inner sections already guard on the
  // fields that were cleared, so the disclosure opens onto the sources alone.
  const hasDetail =
    Boolean(claim.reasoning) ||
    Boolean(claim.confidence_basis) ||
    Boolean(claim.engine) ||
    references.length > 0;

  return (
    <article
      className={`rounded-lg border border-l-4 border-ink-200 bg-ink-50 p-4 dark:border-ink-800 dark:bg-ink-900 ${style.border}`}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className={`badge ${style.badge}`} title={style.description}>
          <span aria-hidden="true">{style.icon}</span>
          {style.label}
        </span>

        <span className="flex items-center gap-1.5 text-xs text-ink-500 dark:text-ink-400">
          <span
            className="h-1.5 w-16 overflow-hidden rounded-full bg-ink-200 dark:bg-ink-700"
            role="img"
            aria-label={`Confidence ${Math.round(claim.confidence * 100)} percent, ${confidenceBand(claim.confidence)}`}
          >
            <span
              className={`block h-full ${confidenceColor(claim.confidence)}`}
              style={{ width: `${Math.round(claim.confidence * 100)}%` }}
            />
          </span>
          {Math.round(claim.confidence * 100)}% · {confidenceBand(claim.confidence)}
        </span>

        {!style.isEvidence && (
          <span className="text-xs italic text-ink-500 dark:text-ink-400">
            not evidence
          </span>
        )}
      </div>

      {locked ? (
        <div className="mt-3 rounded-lg border border-dashed border-gold-400 bg-gold-50/60 p-4 dark:border-gold-600 dark:bg-gold-950/30">
          <p className="flex items-center gap-2 font-display text-sm text-gold-900 dark:text-gold-200">
            {/* Icon and text together: the accessibility suite checks that meaning
                survives with colour stripped out, so the lock is never the only signal. */}
            <span aria-hidden="true">🔒</span>
            <span className="font-semibold">Interpretation locked</span>
          </p>
          <p className="mt-2 text-sm text-ink-700 dark:text-ink-300">
            This {style.label.toLowerCase()} was produced by the analysis and is included
            in your report — the text is held back on the free plan.
            {references.length > 0 && (
              <>
                {" "}
                It cites {references.length}{" "}
                {references.length === 1 ? "source" : "sources"}, listed below.
              </>
            )}
          </p>
          <Link
            href="/pricing"
            className="mt-3 inline-block rounded-md bg-lapis-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-lapis-700 dark:bg-lapis-500 dark:hover:bg-lapis-400"
          >
            Unlock interpretations
          </Link>
        </div>
      ) : (
        <p className="prose-report mt-3 whitespace-pre-wrap">{claim.statement}</p>
      )}

      {!locked && claim.quoted_text && claim.claim_type === "source_text" && (
        <blockquote className="mt-3 border-l-2 border-ink-300 pl-4 font-serif text-ink-700 dark:border-ink-600 dark:text-ink-300">
          {claim.quoted_text}
        </blockquote>
      )}

      {hasDetail && (
        <>
          <button
            type="button"
            onClick={() => setOpen((value) => !value)}
            aria-expanded={open}
            className="mt-3 text-xs font-medium text-lapis-700 underline-offset-4 hover:underline dark:text-lapis-400"
          >
            {open ? "Hide the reasoning" : "Why this, and how sure?"}
          </button>

          {open && (
            <div className="mt-3 animate-fade-in space-y-3 rounded-lg bg-ink-50 p-4 text-sm dark:bg-ink-800/60">
              {claim.reasoning && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-ink-500 dark:text-ink-400">
                    Reasoning
                  </p>
                  <p className="mt-1 text-ink-700 dark:text-ink-300">{claim.reasoning}</p>
                </div>
              )}

              {claim.confidence_basis && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-ink-500 dark:text-ink-400">
                    What the confidence is based on
                  </p>
                  <p className="mt-1 text-ink-700 dark:text-ink-300">
                    {claim.confidence_basis}
                  </p>
                </div>
              )}

              {claim.engine && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-ink-500 dark:text-ink-400">
                    Computed by
                  </p>
                  <p className="mt-1 font-mono text-xs text-ink-700 dark:text-ink-300">
                    {claim.engine}
                    {claim.algorithm_reference && (
                      <span className="block font-sans not-italic">
                        {claim.algorithm_reference}
                      </span>
                    )}
                  </p>
                </div>
              )}

              {references.length > 0 && (
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-ink-500 dark:text-ink-400">
                    Sources
                  </p>
                  <ul className="mt-1 space-y-1.5">
                    {references.map((reference, index) => (
                      <li key={reference.id ?? index} className="text-ink-700 dark:text-ink-300">
                        {reference.url ? (
                          <a
                            href={reference.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="underline underline-offset-2"
                          >
                            {reference.citation_text}
                          </a>
                        ) : (
                          reference.citation_text
                        )}
                        {!reference.verified && (
                          // A model-supplied citation must never look like a checked one.
                          <span className="ml-2 badge border-terra-300 bg-terra-50 text-terra-900 dark:border-terra-700 dark:bg-terra-950 dark:text-terra-200">
                            unverified — check before citing
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <p className="border-t border-ink-200 pt-2 text-xs text-ink-500 dark:border-ink-700 dark:text-ink-400">
                Produced by the <span className="font-mono">{claim.produced_by}</span> step.
              </p>
            </div>
          )}
        </>
      )}
    </article>
  );
}

/** The first sentence, so a compact card stays one line of reading. */
function firstSentence(text: string): string {
  const match = text.match(/^.*?[.!?](?=\s|$)/);
  return match ? match[0] : text;
}

function CompactClaimCard({
  claim,
  eyebrow,
  title,
  related,
}: {
  claim: Claim;
  eyebrow?: string;
  title?: string;
  related: Claim[];
}) {
  const style = claimStyle(claim.claim_type);
  const all = [claim, ...related];
  const locked = all.some((item) => item.locked === true);
  // The story is the more readable line when there is one; the identification sentence
  // otherwise. Either way it is a claim's own statement, never text composed here.
  const lead = related.find((item) => !item.locked) ?? (claim.locked ? null : claim);
  const label = claim.payload?.confidence_label;
  const tag =
    typeof label === "string"
      ? label
      : `${Math.round(claim.confidence * 100)}% · ${confidenceBand(claim.confidence)}`;
  const types = Array.from(new Set(all.map((item) => item.claim_type)));
  const unreviewed = claim.payload?.reviewed === false;
  const sources = Array.from(
    new Set(all.flatMap((item) => (item.references ?? []).map((ref) => ref.citation_text))),
  );

  return (
    <article
      className={`flex h-full flex-col rounded-lg border border-l-4 border-ink-200 bg-ink-50 p-4 dark:border-ink-800 dark:bg-ink-900 ${style.border}`}
    >
      <div className="flex items-start justify-between gap-3">
        {eyebrow && (
          <p className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
            {eyebrow}
          </p>
        )}
        <span
          className="ml-auto shrink-0 rounded-sm border border-ink-300 px-1.5 py-0.5 font-mono text-[11px] text-ink-700 dark:border-ink-600 dark:text-ink-300"
          aria-label={
            typeof label === "string"
              ? `Identification rated ${label} in the cited sources`
              : `Confidence ${Math.round(claim.confidence * 100)} percent`
          }
        >
          {tag}
        </span>
      </div>

      {title && (
        <p className="mt-1 font-display text-[22px] leading-tight text-ink-900 dark:text-ink-50">
          {title}
        </p>
      )}

      {lead ? (
        <p className="mt-2 text-sm text-ink-700 dark:text-ink-300">
          {firstSentence(lead.statement)}
        </p>
      ) : (
        <p className="mt-2 flex items-center gap-1.5 text-sm text-ink-700 dark:text-ink-300">
          <span aria-hidden="true">🔒</span>
          <span>
            Held back on the free plan.{" "}
            <Link href="/pricing" className="underline underline-offset-2">
              See plans
            </Link>
          </span>
        </p>
      )}

      <div className="mt-auto flex flex-wrap gap-1.5 pt-3">
        {types.map((type) => {
          const pill = claimStyle(type);
          return (
            <span key={type} className={`badge ${pill.badge}`} title={pill.description}>
              <span aria-hidden="true">{pill.icon}</span>
              {pill.label}
            </span>
          );
        })}
        {locked && lead && (
          <span className="text-xs italic text-ink-500 dark:text-ink-400">
            some of this card is held back on the free plan
          </span>
        )}
      </div>

      {sources.length > 0 && (
        // Kept for a locked card too: a citation is bibliography, not the reading, and
        // showing it is what makes the lock honest (see services/entitlements.py).
        <details className="mt-2 text-xs text-ink-600 dark:text-ink-400">
          <summary className="cursor-pointer text-lapis-700 underline-offset-2 hover:underline dark:text-lapis-300">
            {sources.length === 1 ? "1 source" : `${sources.length} sources`}
          </summary>
          <ul className="mt-1 space-y-1">
            {sources.map((source) => (
              <li key={source}>{source}</li>
            ))}
          </ul>
        </details>
      )}

      {unreviewed && (
        <p className="mt-2 text-xs italic text-ink-500 dark:text-ink-400">
          Not yet checked against its source by a person.
        </p>
      )}
    </article>
  );
}
