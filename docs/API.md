# API reference

Base URL: `http://localhost:8000/api/v1`

Interactive documentation is served at `/docs` (Swagger) and `/redoc`. The OpenAPI
schema is at `/openapi.json`.

---

## Authentication

Two credentials exist, and they are not interchangeable.

**Bearer token** — for a signed-in account.

```http
Authorization: Bearer <access_token>
```

**Anonymous analysis token** — returned once when an unauthenticated visitor submits an
analysis, and the only way to retrieve it afterwards.

```http
X-Analysis-Token: <anonymous_token>
```

There is no server-side recovery for an anonymous token. That is the price of not
requiring a signup, and clients should say so before a user relies on it.

The same header also accepts a **share token**, so a shared report and an owned one are
fetched identically.

---

## Analyses

### `POST /analyses`

Submit something for analysis. Exactly one source field is required.

```json
{
  "text": "And the moon became as blood. In 587 BC Jerusalem fell.",
  "title": "Optional title",
  "options": {
    "detail_level": "standard",
    "astronomical_search_window_years": 5,
    "maya_correlation": 584283
  }
}
```

| Field | Type | Notes |
| --- | --- | --- |
| `text` | string | Up to `MAX_TEXT_CHARS` (400,000 by default) |
| `url` | string | Fetched server-side; see the SSRF protections below |
| `document_id` | string | From a previous upload |
| `upload_id` | string | From a previous upload |
| `title` | string | Optional |
| `project_id` | string | Optional |
| `options` | object | All fields optional and defaulted |

Options that select a mode:

| Option | Type | Notes |
| --- | --- | --- |
| `mode` | string | `analyze` (default), `date`, `rectification`, `eschatological`, `historicizing`. Anything but `analyze` runs an astronomical dating search — see below |
| `date_range_start` | int | Astronomical year number bounding a dating search. Year 0 is 1 BCE |
| `date_range_end` | int | Send both or neither. A *narrowing* option: the span is clamped to your plan's limit, so a wider range gives a smaller search rather than an error |

**`202 Accepted`**

```json
{
  "id": "a64cb7e1-...",
  "status": "queued",
  "progress": 0.0,
  "poll_url": "/api/v1/analyses/a64cb7e1-.../status",
  "anonymous_token": "kR3n...",
  "message": "Analysis started. Poll the status endpoint for progress. Keep the anonymous_token: without an account it is the only way to reach this analysis again."
}
```

`anonymous_token` is `null` for authenticated requests.

Errors: `400` (a URL could not be fetched, or a document is unusable), `422`
(no source, or more than one), `429` (rate limited — the body says when to retry).

### Astronomical dating

`mode` turns the same endpoint into a search in the opposite direction: instead of
"here is a date, what was in the sky", it answers "here is a described sky, which dates
fit". It is metered and needs an account.

| Rule | Value |
| --- | --- |
| Anonymous requests | `401` — the allowance is per account, so there is no anonymous path |
| Free tier | 5 searches **for the life of the account**; there is no reset. `402` after that |
| Free tier search span | 500 years, clamped server-side |
| Paid tier | Unlimited searches, 5,000-year span |
| `rectification`, `eschatological`, `historicizing` | Paid only, no free allowance — `402` otherwise |
| Administrators | Bypass the quota and every paid-mode gate, on any tier, and are not metered |

Results arrive as `astronomical_dating_candidate` claims in a `dating_candidates`
section. Each claim's `payload` carries `matched_criteria` and `unmatched_criteria` —
required by the epistemic contract, because a proposed date with no misses shown cannot
be argued with — plus the fit score, the engine, and the search's coverage.

A search over a very wide span reports the window each scan actually covered rather than
implying it read the whole range: eclipse and conjunction scans are separately budgeted,
and a bounded search that hides its bounds turns a budget into a finding.

### Sky myths mode

`"mode": "astromythology"` reads the text against the curated sky-myth grid (the data
behind `/sky-myths`). It is gated exactly like the default `analyze` mode: anonymous
requests are accepted, there is no quota, and on the free plan interpretive claims are
locked the same way.

The report gains a `sky_myths` section, placed after `astronomical_references`; reports
from every other mode omit it. Its claims:

| Claim | Type | `payload` |
| --- | --- | --- |
| A tradition's name for a sky object | `scholarly_interpretation`, cited from the closed bibliography | `kind: "identification"`, `sky_object`, `tradition`, `entry_id`, `confidence_label` (`secure` / `probable` / `disputed`), `reviewed` |
| An account the sources give | `traditional_interpretation`, cited | the same, `kind: "account"` |
| A rising at a tradition's home city | `astronomical_calculation`, naming the engine and Vondrák et al. 2011 | `kind: "heliacal"`, `year`, `place`, `events`, `arcus_visionis_source_keys` |
| A note on the text's wording (model) | `textual_analysis` | `kind: "text_note"`, `sky_object` |
| A possible link to a tradition (model, at most 5) | `ai_hypothesis` | `kind: "hypothesis"`, `entry_ids` |

Risings are computed only when the text gives a date or was strongly identified as a
dated corpus work. The section's `data` holds the layout: `objects` (each with its six
`cells`, an empty one as `status: "none_attested"` with a `note`), `uncurated` (sky terms
found with no grid entry), `era`, `computed`, `computation_note` and `synthesis` (the
model step's status, and why it did not run when it did not).

### `GET /analyses/dating-quota`

What is left of the account's dating allowance. Requires authentication.

```json
{ "used": 2, "limit": 5, "remaining": 3, "unlimited": false, "paid_modes_available": false }
```

`limit` and `remaining` are `null` when the account has no limit. Read this before
submitting so a user sees the allowance while they still have a choice.

### `GET /analyses/{id}/status`

Poll while it runs. Cheap; safe to call every few hundred milliseconds.

```json
{
  "id": "a64cb7e1-...",
  "status": "running",
  "progress": 0.52,
  "current_stage": "astronomy",
  "stage_label": "Checking the sky for those dates",
  "failed_stages": []
}
```

`status` is one of `queued`, `running`, `completed`, `partial`, `failed`, `cancelled`.

**`partial` is a success, not a failure**: at least one stage did not finish, the rest
did, and `failed_stages` names the gaps. Clients should render the report and say which
sections are missing.

### `GET /analyses/{id}`

The full analysis: claims, entities, the report, and the agent trace.

```json
{
  "id": "a64cb7e1-...",
  "title": "And the moon became as blood…",
  "status": "completed",
  "overall_confidence": 0.878,
  "confidence_rationale": "14 evidence-grade claims against 3 AI hypotheses. Confidence is weighted toward the verifiable material.",
  "detected_language": "en",
  "failed_stages": [],
  "claims": [
    {
      "id": "…",
      "section": "calendar_conversion",
      "claim_type": "astronomical_calculation",
      "statement": "“587 BC” converts to 26 December 588 BCE – 25 December 587 BCE.",
      "reasoning": "A bare year converts to a range rather than a date…",
      "confidence": 0.85,
      "confidence_basis": "Only a year was given, so the result is the Gregorian span…",
      "produced_by": "calendar",
      "engine": "starcode-calendars/1.0",
      "algorithm_reference": "Dershowitz & Reingold, Calendrical Calculations (4th ed., CUP, 2018)",
      "references": [],
      "presentation": {
        "label": "Astronomical calculation",
        "short": "Calculated",
        "description": "Computed by the platform's ephemeris and calendar engines…",
        "tone": "calculated"
      }
    }
  ],
  "entities": [...],
  "report": { "executive_summary": "...", "sections": [...], "timeline": [...] },
  "agent_runs": [...]
}
```

**Every claim ships with its `presentation` block.** Clients should render from it rather
than hard-coding labels, so the display can never drift from the enforcement.

`404` is returned both for an analysis that does not exist and for one you may not read.
This is deliberate: a `403` would confirm the id is real and leak the existence of other
users' work.

### `GET /analyses`

List your own analyses. Requires authentication.

Query: `limit` (1–100, default 20), `offset`, `status`, `favorites_only`, `project_id`,
`tag`, `q` (title substring).

### `PATCH /analyses/{id}`

```json
{ "title": "New title", "is_favorite": true, "tags": ["prophecy", "Revelation"] }
```

### `DELETE /analyses/{id}`

### `POST /analyses/{id}/rerun`

Re-analyse the same text as a **new** analysis with an incremented version. The original
is untouched — reports are dated artefacts, and overwriting one would silently invalidate
anything already shared or cited.

### `GET /analyses/{id}/trace`

The explainability trace: which agent produced what, on which model, how long it took,
and its own account of how it reached its conclusions.

```json
{
  "analysis_id": "…",
  "duration_ms": 98,
  "steps": [
    {
      "sequence": 4,
      "agent": "astronomy",
      "status": "succeeded",
      "provider": "deterministic",
      "model": "starcode-astronomy/1.0 (Meeus + JPL Keplerian)",
      "duration_ms": 2,
      "reasoning": "Detected 5 astronomical references. Computed the sky for 1 candidate year…",
      "claims_produced": 11
    }
  ],
  "claim_type_totals": [...]
}
```

---

## Uploads

### `POST /uploads`

`multipart/form-data` with a `file` field. Accepts PDF, DOCX, plain text, Markdown, and
PNG/JPEG/TIFF/WebP images (OCR'd automatically).

```json
{
  "upload": { "id": "…", "original_filename": "manuscript.pdf", "status": "ready" },
  "document_id": "…",
  "extracted_characters": 4821,
  "ocr_applied": true,
  "ocr_confidence": 78.4,
  "warnings": [
    "This PDF contained little or no embedded text, so OCR was used. OCR of historical documents makes systematic errors…"
  ],
  "preview": "And I beheld when he had opened…"
}
```

Pass `document_id` to `POST /analyses` to analyse it.

**Safety.** Files are identified by content, not by extension or by the declared MIME
type. HTML and script payloads are refused outright whatever they are named. Executable
extensions are refused. Filenames containing path separators or null bytes are refused.
Stored files are content-addressed, so a user's filename never touches a filesystem path.

### `POST /uploads/url`

```json
{ "url": "https://example.org/text" }
```

The fetcher resolves the hostname itself and refuses private, loopback, link-local and
cloud-metadata addresses, **re-checking after every redirect** — a public host can
redirect to `169.254.169.254`. Only `http` and `https` are accepted, size and time are
capped, and only extracted text is returned, never raw HTML.

### `GET /uploads/limits`

What this server accepts, for client-side validation.

---

## Exports

### `GET /analyses/{id}/export/{format}`

`format` is `pdf`, `docx`, `csv`, `markdown` or `json`.

Returns the file with `Content-Disposition: attachment`. Because the request needs an
`Authorization` or `X-Analysis-Token` header, a plain anchor will not work — fetch it and
save the blob.

Every format preserves the claim-type labelling. In the CSV it is a column, alongside an
`is_evidence` flag.

### `GET /analyses/{id}/export`

Lists available formats and whether the analysis is ready.

---

## Astronomy

Useful on their own — no analysis required. All are rate-limited but public.

### `GET /astronomy/sky`

`year` (−3000…3000, astronomical numbering: 0 = 1 BCE), `month`, `day`, `hour_ut`.

Returns positions for Sun, Moon and the five naked-eye planets, with **both** the
tropical zodiac sign and the IAU constellation, the moon phase, active meteor showers,
and the ΔT uncertainty for that epoch.

### `GET /astronomy/eclipses`

`start_year`, `end_year`, `kind` (`both`|`solar`|`lunar`). Capped at 200 years.

```json
{
  "count": 2,
  "events": [{
    "label": "Total solar eclipse",
    "gregorian_label": "21 August 2017 CE",
    "hour_ut": 18.4,
    "details": { "eclipse_kind": "total", "magnitude": 1.0, "gamma": 0.4364,
                 "visibility_uncertainty": "…" },
    "accuracy_note": "Computed from the Moon's argument of latitude at syzygy (Meeus ch. 54)…"
  }]
}
```

### `GET /astronomy/stars/{key}/position`

`key` is a star's proper name (`sirius`, `kaus-australis`) or its HR number (`hr2491`).
`year`, `month`, `day`, `hour_ut`, and `calendar` (`gregorian`, the default, or `julian`,
for dates as ancient sources publish them).

Returns the catalogue entry (Bright Star Catalogue, 5th ed.), the J2000 position moved by
proper motion, the mean RA/Dec of date (Vondrák et al. 2011 precession), the ecliptic
longitude and latitude of date, and the obliquity. A name not in the catalogue subset is
a 404. Nutation and aberration are not applied, and the response says so.

### `GET /astronomy/heliacal`

`target` (a star key as above, or `Mercury`…`Saturn`), `year`, `lat` (−66…66, north
positive), `lon` (east positive).

```json
{
  "target": { "key": "sirius", "label": "Sirius" },
  "criterion": "Arcus visionis (Schoch): the Sun's depression below the horizon at the moment the object rises…",
  "arcus_visionis": { "nominal_deg": 10, "low_deg": 9, "high_deg": 11, "source_keys": ["gautschy-2011", "dejong-2006"] },
  "rises_with_sun":   { "julian": { "iso": "0139-07-09" }, "gregorian": { "iso": "0139-07-08" } },
  "first_visibility": { "earliest": { "julian": { "iso": "0139-07-18" } },
                        "nominal":  { "julian": { "iso": "0139-07-20" } },
                        "latest":   { "julian": { "iso": "0139-07-21" } } },
  "last_visibility":  { "…": "same shape" },
  "sets_with_sun":    { "…": "same shape" },
  "blocker": null,
  "uncertainty_note": "The atmosphere dominates…"
}
```

`first_visibility` and `last_visibility` are only computed for objects with a **published**
arcus visionis (currently Sirius). For anything else they are `null` and `blocker` reads
`"no sourced arcus visionis for this object"`; the dates the object rises and sets with
the Sun are still returned, since they are geometry. A circumpolar star returns a
blocker saying so. The year is read as Julian before 1582 and Gregorian from 1582, and
every date is given in both calendars.

### `GET /astronomy/pole`

`year`, `within_degrees` (default 10). The brightest catalogue star within that distance
of the north celestial pole, and separately the star nearest to it, each with its
distance. Thuban in 2800 BCE, Polaris today.

### Also available

| Endpoint | Returns |
| --- | --- |
| `GET /astronomy/eclipses/near` | Eclipses within a window of a date, nearest first |
| `GET /astronomy/moon-phases` | Phases across a year range |
| `GET /astronomy/moon` | The Moon on one date |
| `GET /astronomy/seasons` | Equinoxes and solstices |
| `GET /astronomy/conjunctions` | Close approaches, with timing uncertainty |
| `GET /astronomy/positions` | All bodies on one date |
| `GET /astronomy/catalogue` | Recorded comets, supernovae, meteor showers |
| `GET /astronomy/correlate` | Everything astronomical about a candidate date |
| `GET /astronomy/engine` | Models, accuracies and **stated limitations** |

`GET /astronomy/engine` is worth reading before trusting any figure: it lists what the
engine can and cannot do in its own words.

---

## Birth sky

### `POST /birth-sky`

The sky on one date, read through six traditions from their home cities. No account
needed; rate-limited (`birth_sky`). Nothing is stored or logged.

```json
{ "date": "1990-10-04", "local_time": "12:00", "utc_offset_minutes": 0 }
```

`date` is Gregorian, 1000 to 3000 CE. `local_time` is `HH:MM` or `null` (then the Moon is
read at the start and end of the local day). `utc_offset_minutes` is the offset in force
on that date; the browser works it out from its own time-zone data.

The response has six `panels`, always in the same order, each with `key`, `label`,
`home`, `status` (`free`, `paid` or `locked`), `locked` and `items`. A locked panel has
an empty `items` list and is otherwise complete. Each item carries a `claim_type`
(`astronomical_calculation` with its `engine`, or `traditional_interpretation` with
`citations` and `reviewed`), its `text`, and `links` to Sky myths pages. A visibility
value that has no published source is reported in `blocker`, never estimated.

---

## Calendars

| Endpoint | Purpose |
| --- | --- |
| `GET /calendars` | The twelve systems, with epochs and caveats |
| `GET /calendars/convert` | `system`, `year`, `month`, `day` → every other system |
| `GET /calendars/convert/maya` | Long Count, with a selectable correlation constant |
| `GET /calendars/year-span` | The Gregorian span one year of another calendar covers |

`year-span` exists because most ancient dates are known only to the year, and a lunisolar
or wandering year does not align with a Gregorian one. Returning the span is the
difference between "1446 AH" meaning "2024" and it meaning "part of 2024 and part of
2025".

Every conversion carries `is_exact` and, when inexact, an `uncertainty_note` explaining
why.

---

## Corpus and metadata

| Endpoint | Purpose |
| --- | --- |
| `GET /corpus/sources` | Curated sources, with a disclosure that it is a demonstration set |
| `GET /corpus/sources/{slug}` | One source, its passages and scholarly notes |
| `GET /corpus/events` | Astronomical events attested in documents |
| `GET /corpus/claim-types` | **The claim-type vocabulary and how to render it** |
| `GET /corpus/pipeline` | The eight agents and the active AI provider |

Clients should fetch `/corpus/claim-types` rather than hard-coding the vocabulary.

---

## Search

### `POST /search`

```json
{ "query": "the moon turned to blood", "mode": "semantic", "scope": "all", "limit": 20 }
```

`mode`: `semantic`, `keyword` or `hybrid`. `scope`: `analyses`, `corpus` or `all`.

Results below a relevance floor are **withheld**, not shown with a low score — a poor
match presented as a source manufactures a citation that looks authoritative. When
nothing clears the floor, `note` says so.

Searching `analyses` is scoped to the caller. This is an authorisation boundary, not a
filter convenience.

`GET /search/history`, `DELETE /search/history`, `GET /search/corpus/stats` are also
available.

---

## Auth

| Endpoint | Purpose |
| --- | --- |
| `POST /auth/register` | Minimum 12 characters; length is weighted over composition. **Disabled by default** — see below |
| `POST /auth/login` | |
| `POST /auth/refresh` | A refresh token is **not** accepted as an access token |
| `POST /auth/logout` | |
| `GET /auth/me` | |
| `GET/PATCH /auth/me/settings` | |
| `GET /auth/oauth/providers` | What sign-in methods this deployment offers |
| `GET /auth/oauth/{provider}/authorize` | Google or GitHub |

OAuth returns tokens in the URL **fragment**, which browsers do not send to servers and
which stays out of referrer headers and access logs.

### Password registration is off unless you turn it on

`ALLOW_PASSWORD_REGISTRATION` defaults to `false`, and `POST /auth/register` answers
`403` while it is. There is no password-reset flow, and a credential nobody can recover
is worse than no credential: a user who forgets it is locked out permanently with their
saved analyses inside. Anonymous analysis needs no account at all, and OAuth verifies the
address as a side effect of signing in.

Turn it on only alongside a real reset flow. Existing password accounts — including an
operator-created admin — can still sign in either way, so nobody is locked out by the
default.

`GET /auth/oauth/providers` reports the deployment's actual capabilities so a client
never renders a form the API would refuse:

```json
{
  "password_registration_enabled": false,
  "anonymous_analysis_enabled": true,
  "note": "Password accounts are disabled on this deployment: there is no password-reset flow, so an account could not be recovered.",
  "providers": [{ "name": "google", "configured": true, "authorize_url": "/api/v1/auth/oauth/google/authorize" }]
}
```

---

## Library

Projects, collections, tags, shares, notifications and a dashboard summary. All require
authentication.

`POST /analyses/{id}/share` returns a share token **once**. It is stored only as a keyed
hash and genuinely cannot be recovered — revoke and reissue instead.

---

## Admin

Requires the `admin` role (`/admin/audit` accepts `moderator`).

| Endpoint | Purpose |
| --- | --- |
| `GET /admin/users`, `PATCH /admin/users/{id}/role`, `.../active` | User management |
| `GET /admin/system` | Provider, corpus, job queue, stuck analyses |
| `GET /admin/usage` | Volume, durations, and the **evidence ratio** |
| `GET/POST /admin/prompts` | Versioned prompt overrides |
| `GET /admin/datasets`, `POST /admin/datasets/reseed` | Dataset management |
| `GET /admin/audit` | Append-only audit log |
| `GET /admin/jobs`, `POST /admin/jobs/{id}/retry` | Job queue |

The **evidence ratio** — the share of claims that are evidence-grade rather than
interpretation — is the number to watch. A falling ratio means the platform is producing
more conjecture relative to verifiable findings.

---

## Errors

```json
{
  "error": "validation_failed",
  "detail": "Some fields were not accepted.",
  "field_errors": { "text": ["The text is empty."] },
  "request_id": "29aaa7766fdb4d7d8611e647ab3c4184"
}
```

| Status | `error` | Meaning |
| --- | --- | --- |
| 400 | `bad_request` | Malformed input, unfetchable URL, unreadable file |
| 401 | `unauthenticated` | Missing or invalid token |
| 403 | `forbidden` | Authenticated but not permitted |
| 404 | `not_found` | Does not exist, **or** you may not read it |
| 409 | `conflict` | Already exists |
| 413 | `payload_too_large` | Over the upload limit |
| 422 | `validation_failed` | Field errors in `field_errors` |
| 429 | `rate_limited` | See `Retry-After` |
| 500 | `internal_error` | Quote the `request_id` when reporting |

Internal errors never include the exception text — stack traces leak schema and file
paths. The `request_id` is the bridge to the full log entry.

---

## Rate limits

| Caller | Default per hour |
| --- | --- |
| Anonymous | 10 |
| Authenticated | 120 |
| Moderator/admin | 1000 |

Every response carries `X-RateLimit-Limit`, `-Remaining` and `-Reset`; a 429 adds
`Retry-After`.

Limits are per bucket (`analyze`, `upload`, `search`, `export`, `auth`, `reference`), so
exhausting one does not block the others.
