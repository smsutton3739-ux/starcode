import type { ReactNode } from "react";
import type { ObjectView, TraditionPanel } from "@/lib/astromythTypes";
import { claimStyle, IDENTIFICATION_CONFIDENCE } from "@/lib/claims";
import type { ClaimType } from "@/lib/types";
import {
  epochLabel,
  MILKY_WAY_SENTENCE,
  riseSentences,
  venusSentences,
} from "@/lib/skyText";

/**
 * One tradition's tab: its name for the object, the identification (a scholarly claim),
 * the accounts (traditional claims) and the computed sky at its home (a calculation).
 *
 * Each box is typed through lib/claims.ts, so the explainer cannot show a story with the
 * weight of a calculation (decision D1). A cell with no attested entry still renders,
 * and says so: absence in our sources is information, not an error.
 *
 * A server component: it is rendered into the static HTML and passed to the tabs.
 */
export function SkyMythPanel({
  view,
  panel,
  reviewedNote,
}: {
  view: ObjectView;
  panel: TraditionPanel;
  reviewedNote: string;
}) {
  const { tradition, entry, sources } = panel;
  const attested = entry.status === "attested";

  return (
    <div className="card p-5 sm:p-6">
      <p className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
        {tradition.label} name
      </p>

      {attested ? (
        <>
          <h2 className="mt-2 font-display text-3xl font-normal leading-tight sm:text-4xl">
            {entry.native_name}
          </h2>
          {entry.transliteration && entry.transliteration !== entry.native_name && (
            <p className="mt-1 font-mono text-sm text-ink-600 dark:text-ink-300">
              {entry.transliteration}
            </p>
          )}
          {entry.meaning && (
            <p className="mt-1 font-body text-lg italic text-ink-700 dark:text-ink-200">
              {entry.meaning}
            </p>
          )}
          {entry.period && (
            <p className="mt-1 text-sm text-ink-600 dark:text-ink-300">Period: {entry.period}</p>
          )}

          <ClaimBox type="scholarly_interpretation">
            <p className="font-mono text-sm">
              Identification:{" "}
              <ConfidenceTag level={entry.identification.confidence} />
            </p>
            <p className="mt-2">{entry.identification.note}</p>
          </ClaimBox>

          {entry.accounts.map((account, index) => (
            <ClaimBox key={index} type="traditional_interpretation">
              <p>{account.summary}</p>
              <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
                    Earliest source
                  </dt>
                  <dd className="mt-1">{account.earliest_attestation ?? "Not stated in our sources"}</dd>
                </div>
                <div>
                  <dt className="font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
                    Later tellings
                  </dt>
                  <dd className="mt-1">{account.later_tellings ?? "None recorded here"}</dd>
                </div>
              </dl>
              {account.period && (
                <p className="mt-2 text-sm text-ink-600 dark:text-ink-300">Period: {account.period}</p>
              )}
            </ClaimBox>
          ))}

          {entry.quote && (
            <figure className="mt-4 border-l-2 border-ink-300 pl-4 dark:border-ink-600">
              <blockquote className="font-body italic">{entry.quote.text}</blockquote>
              <figcaption className="mt-1 text-sm text-ink-600 dark:text-ink-300">
                {entry.quote.locator},{" "}
                {sources.find((s) => s.key === entry.quote!.source)?.text ?? entry.quote.source}
              </figcaption>
            </figure>
          )}
        </>
      ) : (
        <>
          <h2 className="mt-2 font-display text-3xl font-normal leading-tight sm:text-4xl">
            No entry
          </h2>
          <p className="mt-2 font-mono text-sm">
            Identification: <ConfidenceTag level="none" />
          </p>
          <p className="mt-2">{entry.note}</p>
        </>
      )}

      <ClaimBox type="astronomical_calculation" heading={`${tradition.home.name}, ${epochLabel(tradition)}`}>
        {calculation(view, panel).map((sentence) => (
          <p key={sentence} className="mt-2 first:mt-0">
            {sentence}
          </p>
        ))}
        <p className="mt-2 text-sm text-ink-600 dark:text-ink-300">{tradition.epoch_reason}</p>
      </ClaimBox>

      {sources.length > 0 && (
        <p className="mt-4 text-sm">
          <span className="font-medium">Sources: </span>
          {sources.map((source, index) => (
            <span key={source.key}>
              {index > 0 && "; "}
              {source.url ? (
                <a
                  href={source.url}
                  className="text-lapis-700 underline underline-offset-2 dark:text-lapis-200"
                  rel="noopener noreferrer"
                >
                  {trimStop(source.text)}
                </a>
              ) : (
                trimStop(source.text)
              )}
            </span>
          ))}
          .
        </p>
      )}

      {!entry.reviewed && (
        <p className="mt-3 text-sm italic text-ink-600 dark:text-ink-300">{reviewedNote}</p>
      )}
    </div>
  );
}

/** Corpus citations end in a full stop; the list supplies its own punctuation. */
function trimStop(text: string): string {
  return text.replace(/\.$/, "");
}

function calculation(view: ObjectView, panel: TraditionPanel): string[] {
  const year = panel.tradition.reference_year;
  if (view.kind === "planet") {
    return panel.venus ? venusSentences(panel.venus, year) : [];
  }
  if (view.kind === "band" || !panel.sky || !view.referenceStar) {
    return [MILKY_WAY_SENTENCE];
  }
  return riseSentences(
    panel.sky,
    year,
    view.label,
    view.referenceStar.name,
    panel.tradition.home.name,
    panel.arcusSources,
  );
}

function ClaimBox({
  type,
  heading,
  children,
}: {
  type: ClaimType;
  heading?: string;
  children: ReactNode;
}) {
  const style = claimStyle(type);
  return (
    <section className={`mt-4 rounded-[10px] border p-4 ${style.box}`}>
      <div className="flex flex-wrap items-center gap-3">
        <span className={`badge font-mono ${style.badge}`} title={style.description}>
          <span aria-hidden="true">{style.icon}</span>
          {style.label}
        </span>
        {heading && <h3 className="font-mono text-sm">{heading}</h3>}
      </div>
      <div className="mt-3 font-body text-[16px] leading-relaxed">{children}</div>
    </section>
  );
}

function ConfidenceTag({ level }: { level: keyof typeof IDENTIFICATION_CONFIDENCE }) {
  const tag = IDENTIFICATION_CONFIDENCE[level];
  return (
    <span className={`font-mono font-medium tracking-wider ${tag.text}`} title={tag.description}>
      {tag.label}
    </span>
  );
}
