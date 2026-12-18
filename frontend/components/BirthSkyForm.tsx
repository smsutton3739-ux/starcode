"use client";

import { useEffect, useRef, useState } from "react";
import { ApiRequestError, birthSky, warmUpApi } from "@/lib/api";
import {
  browserTimeZone,
  MAX_YEAR,
  MIN_YEAR,
  timeZones,
  utcOffsetMinutes,
  type BirthSkyResult,
} from "@/lib/birthSky";
import { BirthSkyPanels } from "./BirthSkyPanels";

/** How long a request may run before the page explains a slow first answer. */
const SLOW_AFTER_MS = 3000;

/**
 * The birth-date form, with its results rendered in place underneath.
 *
 * Nothing the visitor types leaves this component except in the one request that
 * answers it: no URL parameter, no localStorage, no analytics event. The server keeps
 * nothing either. The form says so next to the button, because a birth date is the kind
 * of thing people reasonably hesitate to type into a website.
 *
 * When the results arrive, focus moves to their heading and the heading scrolls into
 * view, so a keyboard or screen reader user lands on what changed rather than being
 * left on the button.
 */
export function BirthSkyForm({
  resultHeadingLevel = 2,
  warmUp = false,
}: {
  resultHeadingLevel?: 2 | 3;
  /** Send one request to wake the API the first time the form takes focus. */
  warmUp?: boolean;
}) {
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [zone, setZone] = useState("UTC");
  const [zones, setZones] = useState<string[]>(["UTC"]);
  const [busy, setBusy] = useState(false);
  const [slow, setSlow] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<BirthSkyResult | null>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const focused = useRef(false);

  // The browser's zone is only known in the browser, so it is read after mount. The
  // server render shows UTC, which is also the honest default if this never runs.
  useEffect(() => {
    const own = browserTimeZone();
    setZone(own);
    setZones(timeZones(own));
  }, []);

  useEffect(() => {
    if (result && headingRef.current) {
      headingRef.current.focus();
      headingRef.current.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }, [result]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    const year = Number(date.slice(0, 4));
    if (!date || year < MIN_YEAR || year > MAX_YEAR) {
      setError(`Enter a birth date between the years ${MIN_YEAR} and ${MAX_YEAR}.`);
      return;
    }
    const localTime = time || null;
    setBusy(true);
    setSlow(false);
    const timer = window.setTimeout(() => setSlow(true), SLOW_AFTER_MS);
    try {
      setResult(
        await birthSky({
          date,
          local_time: localTime,
          utc_offset_minutes: utcOffsetMinutes(date, localTime, zone),
        }),
      );
    } catch (caught) {
      setError(
        caught instanceof ApiRequestError
          ? caught.message
          : "Something went wrong while reading the sky. Try again in a moment.",
      );
    } finally {
      window.clearTimeout(timer);
      setBusy(false);
      setSlow(false);
    }
  }

  function firstFocus() {
    if (focused.current) return;
    focused.current = true;
    if (warmUp) warmUpApi();
  }

  return (
    <div>
      <form
        onSubmit={submit}
        onFocus={firstFocus}
        className="card flex flex-wrap items-end gap-4 p-5"
        aria-label="Find your birth sky"
        noValidate
      >
        <label className="block text-sm">
          <span className="font-medium">Birth date</span>
          <input
            type="date"
            required
            min={`${MIN_YEAR}-01-01`}
            max={`${MAX_YEAR}-12-31`}
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="input mt-1 h-11"
            aria-describedby={error ? "birth-sky-error" : undefined}
          />
        </label>
        <label className="block text-sm">
          <span className="font-medium">Time (optional)</span>
          <input
            type="time"
            value={time}
            onChange={(e) => setTime(e.target.value)}
            className="input mt-1 h-11"
          />
        </label>
        <label className="block min-w-[12rem] text-sm">
          <span className="font-medium">Time zone</span>
          <select
            value={zone}
            onChange={(e) => setZone(e.target.value)}
            className="input mt-1 h-11"
          >
            {zones.map((z) => (
              <option key={z} value={z}>
                {z.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className="btn-primary h-11" disabled={busy}>
          {busy ? "Reading the sky" : "Show my sky"}
        </button>
        <p className="ml-auto self-center font-mono text-xs text-ink-600 dark:text-ink-300">
          Nothing you enter is stored.
        </p>
      </form>

      <div aria-live="polite" className="mt-3 text-sm text-ink-700 dark:text-ink-200">
        {busy && slow && "Waking the sky engine. The first request can take up to a minute."}
      </div>

      {error && (
        <div
          id="birth-sky-error"
          role="alert"
          className="mt-3 rounded-lg border border-crimson-300 bg-crimson-50 p-4 text-sm text-crimson-900 dark:border-crimson-800 dark:bg-crimson-950 dark:text-crimson-200"
        >
          {error}
        </div>
      )}

      {result && (
        <BirthSkyPanels ref={headingRef} result={result} headingLevel={resultHeadingLevel} />
      )}
    </div>
  );
}
