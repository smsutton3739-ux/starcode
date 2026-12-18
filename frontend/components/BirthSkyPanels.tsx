"use client";

import Link from "next/link";
import { forwardRef } from "react";
import { claimStyle } from "@/lib/claims";
import type { BirthSkyItem, BirthSkyPanel, BirthSkyResult, PanelStatus } from "@/lib/birthSky";

/**
 * The six tradition panels for one date.
 *
 * What a reader may see is decided by the server (`birth_sky_panels_unlocked()`), never
 * here: a locked panel arrives with its name, home city and place in the order but no
 * items, and this component only draws what came back. There is no preview switch, so
 * the page cannot show something the account has not unlocked.
 *
 * Every sentence is typed through lib/claims.ts, the same as every other surface: a
 * computed position reads as a Calculation, a story as Tradition holds, and the two can
 * never be mistaken for one another.
 *
 * The heading takes a ref so the form can move focus to it when results arrive; the
 * heading level is a prop because the front page nests this one level deeper.
 */
export const BirthSkyPanels = forwardRef<
  HTMLHeadingElement,
  { result: BirthSkyResult; headingLevel?: 2 | 3 }
>(function BirthSkyPanels({ result, headingLevel = 2 }, headingRef) {
  const Heading = headingLevel === 2 ? "h2" : "h3";
  return (
    <section aria-labelledby="birth-sky-result" className="mt-10">
      <Heading
        id="birth-sky-result"
        ref={headingRef}
        tabIndex={-1}
        className="scroll-mt-24 font-display text-3xl font-normal leading-tight focus:outline-none"
      >
        {result.heading}
      </Heading>
      {result.time_note && (
        <p className="mt-2 text-sm text-ink-600 dark:text-ink-300">{result.time_note}</p>
      )}

      <ul className="mt-6 flex flex-wrap gap-5" aria-label="Six traditions">
        {result.panels.map((panel) => (
          <li key={panel.key} className="flex" style={{ flex: "1 1 340px" }}>
            <Panel panel={panel} level={headingLevel + 1} />
          </li>
        ))}
      </ul>

      <p className="mt-6 text-sm text-ink-600 dark:text-ink-300">
        {result.footer}
        {result.reviewed_note && <span className="italic"> {result.reviewed_note}</span>}
      </p>
    </section>
  );
});

const STATUS: Record<PanelStatus, { label: string; className: string }> = {
  free: {
    label: "FREE",
    className:
      "border-verdigris-700 text-verdigris-800 dark:border-verdigris-200 dark:text-verdigris-200",
  },
  paid: {
    label: "PAID",
    className: "border-gold-700 text-gold-800 dark:border-gold-300 dark:text-gold-300",
  },
  locked: {
    label: "LOCKED",
    className: "border-gold-700 text-gold-800 dark:border-gold-300 dark:text-gold-300",
  },
};

function Panel({ panel, level }: { panel: BirthSkyPanel; level: number }) {
  const Heading = level === 3 ? "h3" : "h4";
  const status = STATUS[panel.status];
  const calculations = panel.items.filter((i) => i.claim_type === "astronomical_calculation");
  const stories = panel.items.filter((i) => i.claim_type === "traditional_interpretation");

  return (
    <article
      className="card flex w-full flex-col p-5"
      data-testid="birth-sky-panel"
      data-panel={panel.key}
      data-locked={panel.locked ? "true" : "false"}
    >
      <div className="flex items-start justify-between gap-3">
        <Heading className="font-display text-[26px] font-normal leading-tight">
          {panel.label}
        </Heading>
        <span className={`rounded-sm border px-2 py-0.5 font-mono text-xs ${status.className}`}>
          {status.label}
        </span>
      </div>
      <p className="mt-1 font-mono text-xs uppercase tracking-wider text-ink-600 dark:text-ink-300">
        Seen from {panel.home}
      </p>

      {panel.locked ? (
        <Locked />
      ) : (
        <>
          {calculations.length > 0 && (
            <ClaimGroup type="astronomical_calculation">
              {calculations.map((item, index) => (
                <Sentence key={index} item={item} />
              ))}
            </ClaimGroup>
          )}
          {stories.map((item, index) => (
            <ClaimGroup key={index} type="traditional_interpretation">
              <Story item={item} />
            </ClaimGroup>
          ))}
        </>
      )}
    </article>
  );
}

function ClaimGroup({
  type,
  children,
}: {
  type: BirthSkyItem["claim_type"];
  children: React.ReactNode;
}) {
  const style = claimStyle(type);
  return (
    <div className="mt-4">
      <span className={`badge font-mono ${style.badge}`} title={style.description}>
        <span aria-hidden="true">{style.icon}</span>
        {style.label}
      </span>
      <div className="mt-2 space-y-2 font-body text-[15px] leading-relaxed">{children}</div>
    </div>
  );
}

function Sentence({ item }: { item: BirthSkyItem }) {
  return (
    <p>
      {item.text}
      {item.links.length > 0 && (
        <>
          {" "}
          <span className="text-sm text-ink-600 dark:text-ink-300">
            See{" "}
            {item.links.map((link, index) => (
              <span key={link.slug}>
                {index > 0 && (index === item.links.length - 1 ? " and " : ", ")}
                <SkyMythLink link={link} />
              </span>
            ))}
            .
          </span>
        </>
      )}
    </p>
  );
}

function Story({ item }: { item: BirthSkyItem }) {
  return (
    <>
      <p>
        {item.sky_object && (
          <>
            <SkyMythLink link={item.sky_object} />
            {item.native_name && <span className="italic">, {item.native_name}</span>}.{" "}
          </>
        )}
        {item.text}
      </p>
      {item.citation_text && (
        <p className="text-sm text-ink-600 dark:text-ink-300">Source: {item.citation_text}.</p>
      )}
    </>
  );
}

function SkyMythLink({ link }: { link: { slug: string; label: string } }) {
  return (
    <Link
      href={`/sky-myths/${link.slug}`}
      className="text-lapis-700 underline underline-offset-2 dark:text-lapis-200"
    >
      {link.label}
    </Link>
  );
}

function Locked() {
  return (
    <div className="mt-4 flex flex-col items-start gap-3 rounded-sm border border-dashed border-ink-600 p-4">
      <p className="flex items-center gap-2 font-body text-[15px]">
        <svg
          aria-hidden="true"
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <rect x="4" y="10" width="16" height="11" rx="1.5" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3" />
        </svg>
        This sky is part of the paid plan.
      </p>
      <Link
        href="/pricing"
        className="btn border border-gold-700 text-gold-800 hover:bg-gold-50 dark:border-gold-300 dark:text-gold-300 dark:hover:bg-ink-800"
      >
        See plans
      </Link>
    </div>
  );
}
