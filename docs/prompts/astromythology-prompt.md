# Astromythology for Starcode: Claude Code build prompt

**How to run this.** Commit this file to the repo as `docs/prompts/astromythology-prompt.md`
first, so every session can read it. Then run one part per Claude Code session:

> Read `docs/prompts/astromythology-prompt.md` and do Part 1.

Do the parts in order. Don't start a part until the previous one is merged or green on CI.

---

## 0. Read first, ground rules

- Read `CLAUDE.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPER.md` and
  `backend/tests/test_contracts.py` before touching anything. Everything in them still
  applies: the epistemic contract, "uncertainty is data", tests against external sources,
  pure engines, thin routers, no mocked API in e2e, the a11y target.
- Branch: `claude/astromythology` (CI runs on `claude/**`). Do not open a pull request
  unless asked. Never commit credentials.
- **Do not invent citations, page numbers, or star identifications.** The
  "Bibliography" section below is a closed list. If something you want to say isn't supported by an entry in it,
  leave it out and record the gap. An empty cell that says so is a correct result.
- Public-facing copy on every new page: plain sentences, **no em dashes**, no "delve",
  no "tapestry", no "it's not X, it's Y". (A past Reddit launch was dismissed as AI slop
  partly over em dashes.) Code comments follow the existing CLAUDE.md style.
- Year handling: astronomical year numbering internally (0 = 1 BCE, -1 = 2 BCE), as
  everywhere else. Display BCE/CE.

## 1. What we're building

Three features and a new front page, on one shared foundation. Six traditions in v1: **Babylonian,
Greco-Roman, Egyptian, Vedic, Chinese, Maya**.

| # | Feature | Model calls | Who can use it |
|---|---|---|---|
| A | **Sky Myths explainer** at `/sky-myths`: one static page per sky object, showing how each tradition named the same stars and what it told about them, with the real stars drawn and a slider showing how the sky shifted from 3000 BCE to 2000 CE | none | everyone, no login |
| B | **Birth Sky** at `/birth-sky`: enter a birth date (time optional). For each tradition, compute what an observer in that tradition's home city would have seen on that date, and attach that tradition's names and stories to it | none | Babylonian panel free; other five paid |
| C | **Astromythology analysis mode**: a third button beside "Analyze" and "Date this text". Finds sky objects in a pasted text and lays out what each tradition said about them, plus computed sky facts when the text's era is known | 5 per run | same as `analyze` |
| D | **New front page**: the homepage opens with Birth Sky, then a Sky Myths strip. Every section already on the homepage stays, unchanged, below them | none | everyone |

Run order and why:

1. **Part 1** Engine: stars, precession, horizon, heliacal events (everything depends on it)
2. **Part 2** Curated data + JSON export
3. **Part 3** Explainer (A): zero per-visit cost, crawlable, goes after the traffic problem first
4. **Part 4** Birth Sky (B): zero model cost, the consumer hook
5. **Part 4B** Front page (D): right after Part 4, because it reuses Birth Sky's components
6. **Part 5** Analysis mode (C): adds model cost per run, so it goes last

The "Design reference" section below describes the approved visual preview. Every part
that builds UI follows it.

## 2. Confirmed context

### Code facts: checked against `main` at `bf2e0d7` (31 Aug 2026)

**Facts (from reading the code):**

- Modes: `Literal["analyze", "date", "rectification", "eschatological", "historicizing"]`
  in `backend/app/schemas/analysis.py` line 28; `PIPELINES_BY_MODE` and `pipeline_for()`
  in `backend/app/agents/orchestrator.py`; `AnalysisMode` in `frontend/lib/types.ts`;
  the mode buttons in `frontend/components/AnalyzeBox.tsx`.
- Entitlements: `backend/app/services/entitlements.py` is the only place the paid
  question is answered (`unlocks_interpretation()`, `is_dating_mode()`, the locking
  helpers). `require_paid_tier`, `OptionalUser`, `CurrentUser` and `rate_limiter(bucket)`
  are in `backend/app/api/deps.py`. Admins bypass paid checks per request.
- Contract: `Section`, `SECTION_ORDER`, `SECTION_TITLES`, `ClaimDraft`, `CitationDraft`,
  `coerce_claim()` and the agent-name scoping pattern `DATING_AGENT_NAMES` all live in
  `backend/app/agents/contracts.py`. `CitationDraft.verified` is `True` only for curated
  sources. `EMPTY_SECTION_REASONS` is in `backend/app/agents/report.py`.
- `SHARED_SYSTEM_RULES` is in `backend/app/agents/base.py` (no prose-style rule in it).
- The engine **has**: Sun, Moon and planet ecliptic positions of date
  (`astronomy/ephemeris.py`), ΔT and its uncertainty (`astronomy/timescales.py`),
  eclipses, phases, seasons, conjunctions (`astronomy/events.py`), meteor showers,
  comets, supernovae and `ECLIPTIC_CONSTELLATIONS` / `ecliptic_constellation()`
  (`astronomy/catalogs.py`), the facade in `astronomy/service.py`, public endpoints in
  `backend/app/api/v1/routers/reference.py`.
- The engine does **not** have (grep-confirmed): a fixed-star catalogue, precession,
  sidereal time, equatorial/horizontal transforms, refraction, heliacal rising or
  setting. `AstroEventType.HELIACAL_RISING` in `backend/app/db/models/knowledge.py` is a
  label only.
- The lexicon (`backend/app/agents/lexicon.py`) already knows Sirius, Pleiades, Orion
  (aliases `kesil`, `sah`), Aldebaran, Antares, Regulus, Spica, Polaris, Ursa Major,
  Draco, Cygnus, Milky Way.
- The corpus (`backend/app/knowledge/corpus.py`) already has these slugs. Reuse them,
  don't duplicate: `enuma-anu-enlil`, `venus-tablet-ammisaduqa`, `dresden-codex`,
  `shiji-tianguan-shu`, `surya-siddhanta`, `ptolemy-almagest`.
- `SourceTradition` has `mesopotamian`, `egyptian`, `greek`, `roman`, `hindu`,
  `chinese`, `mayan`.
- `frontend/app` has no `sitemap.ts` or `robots.ts`.
- The homepage, `frontend/app/page.tsx` (97 lines), is a `max-w-3xl` column: `<Logo />`,
  the eyebrow "Ancient text & sky analysis", the page's only `<h1>` ("Paste the text. /
  Read the *sky* behind it."), a lede, `<AnalyzeBox />`, then the sections "How it reads"
  (`#how-it-reads`) and "What you get back" (`#what-you-get`). Its docstring says the
  AnalyzeBox stays immediately below the headline.
- Header nav items in `frontend/components/SiteHeader.tsx`: My analyses, Explore,
  How it works, Pricing.
- The site has light and dark themes (`dark:` variants throughout, `lib/claims.ts`
  carries both).
- `RequestContextMiddleware` logs method and path only, not query strings or bodies.
  Hosting platforms may still log full URLs.
- Render free tier sleeps after ~15 minutes; the next request waits 30–60 s.

**Inferred (verify before relying on it):**

- Adding a `Section` value may need a migration if `claims.section` has a length or
  check constraint. Run `alembic check` and `tests/test_schema_widths.py`.
- `ClaimCard` may assume an analysis-claim shape. Check before reusing it for curated
  explainer content (Part 3).

### Bibliography (closed list)

Every entry below was checked to exist on 7 Dec 2026. **Page and section locators were
not checked** unless given here. Don't add locators from memory. Copyrighted works may be
cited and paraphrased, never quoted. Quotations only from entries marked PD.

| Key | Citation | PD | Notes |
|---|---|---|---|
| `hunger-steele-2019` | Hunger, H. & Steele, J. M., *The Babylonian Astronomical Compendium MUL.APIN*, Routledge, 2019 (some catalogues date the first printing 2018) | no | Primary authority for Babylonian identifications. Composed before the 8th c. BCE. |
| `white-2014` | White, G., *Babylonian Star-lore*, 3rd ed., Solaria Publications, 2014 | no | Independent author, not peer reviewed. Use for figure shapes and myth links; prefer `hunger-steele-2019` for identifications. |
| `hard-2015` | Hard, R. (trans.), *Eratosthenes and Hyginus: Constellation Myths, with Aratus's Phaenomena*, Oxford World's Classics, 2015 | no | Greek catasterisms. |
| `evelyn-white-1914` | Hesiod, *Works and Days*, trans. H. G. Evelyn-White, Loeb, 1914 | yes | Pleiades rising/setting as farming markers (Works and Days 383 ff.). |
| `mair-1921` | Aratus, *Phaenomena*, trans. G. R. Mair, Loeb, 1921 | yes | |
| `quack-2018` | Quack, J. F., "Astronomy in Ancient Egypt", 2018. Author's copy: https://archiv.ub.uni-heidelberg.de/propylaeumdok/5336/ | no | Orion = Osiris, Sirius = Isis, Big Dipper = Seth. Fill in the volume details from the PDF's first page. |
| `aea-db` | *Ancient Egyptian Astronomy* database, https://aea.mcmaster.ca (companion to Neugebauer & Parker, *Egyptian Astronomical Texts*, 1960–69) | n/a | |
| `allen-2005` | Allen, J. P., *The Ancient Egyptian Pyramid Texts*, SBL, 2005 | no | |
| `gautschy-2011` | Gautschy, R., "Der Stern Sirius im Alten Ägypten", *ZÄS* 138 (2011), from p. 116 | no | Arcus visionis of Sirius about 10°, plausible 9–11°. |
| `dejong-2006` | de Jong, T., "The Heliacal Rising of Sirius", in Hornung, Krauss & Warburton (eds.), *Ancient Egyptian Chronology*, Brill, 2006, pp. 432–438 | no | Ptolemy's implied value for Sirius about 11°. |
| `censorinus` | Censorinus, *De Die Natali* (238 CE), chs. 18 and 21 | yes (Latin) | Sirius rising on 1 Thoth in 139 CE (20 or 21 July Julian, depending on the reading). |
| `schoch-1924` | Schoch, C., "The 'Arcus Visionis' of the Planets in the Babylonian Observations", *MNRAS* 84 (1924) 731. ADS `1924MNRAS..84..731S` (free) | n/a | Source for planetary arcus visionis values. |
| `schaefer-ae25` | Schaefer, B. E., "Heliacal Rising: Definitions, Calculations, and Some Specific Cases", *Archaeoastronomy & Ethnoastronomy News* 25. https://terpconnect.umd.edu/~tlaloc/archastro/ae25.html | n/a | Definitions. |
| `robinson-ucl` | Robinson, M., "Ardua et Astra: On the Calculation of the Dates of the Rising and Setting of Stars", *Classical Philology* (accepted 2007). Author's copy: https://discovery-pp.ucl.ac.uk/4840/1/4840.pdf | n/a | Terminology table; may give per-magnitude values. |
| `vondrak-2011` | Vondrák, J., Capitaine, N. & Wallace, P., "New precession expressions, valid for long time intervals", *A&A* 534 (2011) A22 | n/a | Precession model to implement. |
| `bsc5` | Hoffleit, D. & Warren, W. H., *The Bright Star Catalogue, 5th Revised Ed.*, 1991. VizieR `V/50`; NASA HEASARC `bsc5p` lists it as public access | n/a | Star positions and proper motions. |
| `keith-1920` | Keith, A. B. (trans.), *Rigveda Brahmanas: The Aitareya and Kauṣītaki Brāhmaṇas*, Harvard Oriental Series 25, 1920 | yes (US) | Aitareya Brāhmaṇa 3.33: Prajāpati as a stag pierced by an archer. |
| `eggeling-1882` | Eggeling, J. (trans.), *The Śatapatha-Brāhmaṇa, Part I*, Sacred Books of the East 12, 1882 | yes | ŚB 2.1.2: Kṛttikās "do not swerve from the east"; Mṛgaśiras as Prajāpati's head; the three-jointed arrow. |
| `witzel-1999` | Witzel, M., "The Pleiades and the Bears viewed from inside the Vedic texts", *Electronic Journal of Vedic Studies* 5(2) (1999) 17–26. doi:10.11588/ejvs.1999.2.1513 | no (free) | |
| `macdonell-keith-1912` | Macdonell, A. A. & Keith, A. B., *Vedic Index of Names and Subjects*, 1912, s.v. *nakṣatra* | yes | |
| `sun-kistemaker-1997` | Sun Xiaochun & Kistemaker, J., *The Chinese Sky during the Han: Constellating Stars and Society*, Brill (Sinica Leidensia 38), 1997 | no | Lodges and determinative stars; maps drawn for 100 BCE. |
| `pankenier-2013` | Pankenier, D. W., *Astrology and Cosmology in Early China: Conforming Earth to Heaven*, CUP, 2013 | no | Appendix translates the *Tianguan shu*; ch. 13 "The sky river and cosmography". |
| `pankenier-2023` | Pankenier, D. W., "A Legendary Sibling Rivalry and Competing Astral Traditions in Early China", *Asia Major* 3rd ser. 36.1 (2023) 137–193 | no | Shen and Shang. |
| `legge-1871` | Legge, J. (trans.), *The She King*, The Chinese Classics vol. IV, 1871 | yes | Mao 203 "Da Dong": the Weaving Maid and the Ox, with no love story. |
| `milbrath-1999` | Milbrath, S., *Star Gods of the Maya: Astronomy in Art, Folklore, and Calendars*, University of Texas Press, 1999 | no | Standard reference. Ch. 7 covers stars and the Milky Way. |
| `tedlock-1996` | Tedlock, D. (trans.), *Popol Vuh*, rev. ed., Simon & Schuster, 1996 | no | Seven Macaw = Big Dipper (modern K'iche'); hearthstones in Orion. |
| `freidel-schele-parker-1993` | Freidel, D., Schele, L. & Parker, J., *Maya Cosmos*, William Morrow, 1993 | no | |
| `schele-villela` | Schele, L. & Villela, K. D., "Creation, Cosmos, and the Imagery of Palenque and Copan", PARI. https://mesoweb.org/pari/publications/RT10/Creation.pdf | no (free) | Traces the hearthstone identification to D. Tedlock (1985) and K'iche' usage. |

Plus the existing corpus slugs listed under "Code facts".

**Fringe positions.** Bauval's Orion correlation, *Hamlet's Mill* (de Santillana & von
Dechend), and Tilak's *The Orion* (Vedic dating from precession) are out of scope for
v1. They are never stored as identifications. If the Part 5 model raises one, it can
only appear as an attributed `ai_hypothesis`.

## 3. Decisions already made

Sachel: change any of these before running. Claude Code: treat them as settled.

- **D1. No new `ClaimType`.** Star-to-name identifications are `scholarly_interpretation`
  (citation required). Myths are `traditional_interpretation`. Positions and risings are
  `astronomical_calculation`. Anything linking a myth to a date or an epoch is
  `ai_hypothesis`. The existing types already say this exactly; a new type would mean
  touching the presentation contract, five exporters and a migration for nothing.
- **D2. Curated data is code, not database rows.** A pure module like `astronomy/`: no
  I/O, no config, testable.
- **D3. Two separate honesty flags.** `CitationDraft.verified=True` means "this work
  exists and is in our bibliography." A separate per-entry `reviewed: bool` (default
  `False`) means "Sachel has checked this summary against the source." Unreviewed
  entries render with a visible note. Claude Code never sets `reviewed=True`.
- **D4. The explainer is static.** Pages are generated at build time from a JSON export
  of the curated data and precomputed sky frames, so the Render cold start never touches
  them and crawlers get full HTML.
- **D5. Birth Sky computes from each tradition's home city**, not the user's location.
  The concept: "on your birthday, here's what a scribe in Babylon, a priest in Memphis,
  a farmer in Greece, a Vedic ritualist, a Han astronomer and a Maya daykeeper would
  have seen." No geocoding, no location input. Date required, time optional.
- **D6. Birth Sky gating:** Babylonian panel free (the "scribe reading" opener), other
  five panels paid/admin. Decided in a new function in `entitlements.py`, nowhere else.
- **D7. Birth Sky privacy:** `POST` body (not a query string), nothing written to the
  database, no audit row, no share link in v1.
- **D8. Birth Sky framing:** reports what each tradition called those stars and the
  stories attached to them. It does not tell the user what the sky means about them.
- **D9. Analysis mode gating:** same as `analyze`. Anonymous allowed, no quota, the
  existing interpretive-claim locking applies unchanged.
- **D10. No Stellarium sky-culture data.** Licences vary by culture and several are
  NonCommercial or NoDerivatives, which is incompatible with an MIT repo and a paid
  product. Every figure line is authored here from the bibliography.
- **D11. Astromythology is the front page.** The homepage opens with the Birth Sky form
  (results render in place) and a Sky Myths strip. Nothing already on the homepage is
  removed or reworded: the existing block, from the "Paste the text" headline through
  "What you get back", follows in its current order. The only change to it is that its
  headline becomes an `<h2>` (same words, same styling), because a page has one `<h1>`.
- **D12. The preview is the visual reference.** The "Design reference" section
  describes the approved preview. Match its layout, hierarchy, copy and states. Where it conflicts with an
  existing component or token, the existing component wins and you say so in the part's
  report.

---

## Design reference (from the approved preview)

Sachel approved a visual preview (a private design canvas, "Starcode astromythology
preview", that Claude Code can't open). This section describes it fully. Its sky numbers
came from a quick script, and its myth text was a draft: **take all content from Part 2
data and all numbers from the engine**, never from this section, except where a part
says to use the copy here.

### Design: look and tokens

Existing tokens only. The preview shows the **dark theme**; build both themes, taking
the light variants from `lib/claims.ts` and the existing pages.

| Role | Token (dark) |
|---|---|
| Page background | `ink-950` |
| Cards | `ink-900`, 1px `ink-800` border, 12px radius (claim boxes 10px) |
| Body text / secondary / meta / faint | `ink-50`–`ink-100` / `ink-200` / `ink-300` / `ink-400` |
| Control borders, dashed lock box | `ink-600` |
| Accent: selected tab, primary button, figure lines, slider, focus | `gold-300` |
| Links | `lapis-200` |

- Type: **Bodoni Moda** for the `<h1>` (56–64px), `<h2>` (30–40px) and native names
  (22–40px); **Spectral** body 16–17px, ledes 19–20px, meanings italic; **IBM Plex
  Mono** 11–13px for breadcrumbs, labels, status tags and badges.
- Claim badges are pills (999px radius, mono 12px, 1px border) with the `lib/claims.ts`
  labels: Calculation (lapis), Tradition holds (gold), Scholars argue (plum), Text
  analysis (reed), AI hypothesis (terra). A claim box is a card tinted in the same family
  (dark: `-950` fill, `-700` border, `-200` badge text). If `lib/claims.ts` lacks a pill
  or box variant, add it there. Never inline claim colours.
- Confidence tags, mono caps, always as text: SECURE (`verdigris-200`), PROBABLE
  (`gold-300`), DISPUTED (`terra-200`), NO ENTRY (`ink-300`).
- Star chart colours: stars `ink-50`; Betelgeuse `#F2B58A` and Rigel `#CFE0FF` (the only
  non-token colours in the preview: keep them as named constants in `StarFigure.tsx`,
  not in Tailwind); dashed celestial equator `ink-700`.
- Touch targets ≥44px. Tabs are pill buttons. No gradients, no emoji; the lock is a
  stroke SVG icon.

### Design: Sky myths object page (`/sky-myths/[slug]`), as previewed for Orion

- Mono breadcrumb "Sky myths / Orion"; `<h1>` object name; one-sentence lede
  (max ~640px): "One pattern of stars, seen six ways. Pick a tradition to see its name,
  its story and its figure drawn on the real stars."
- Two columns that wrap on phones: chart card (`flex: 1 1 400px`) and tab column
  (`flex: 999 1 560px`).
- **Chart card**: SVG with a dashed, labelled celestial equator; stars sized by
  magnitude (about `r = 7 − 1.6·V`, minimum 2.4px); mono 11px star names; figure lines in
  `gold-300`, 1.6px, 85% opacity. A tradition can ring stars it singles out (Vedic:
  Meissa and Betelgeuse; Maya: Alnitak, Saiph, Rigel). The Maya tab adds a warm glow at
  M42 (the fire); other tabs show M42 as a faint `lapis-300` haze. Caption: "Star
  positions from the Bright Star Catalogue (J2000). Lines show the {figure} figure."
- **Epoch slider** inside the chart card, under a divider: label "Sky in {year}", a
  44px-tall range input, tick labels 2800 BCE, 2350, 1000, 1 CE, 2000 (the slider itself
  snaps to the 250-year frames from Part 2.3), then a two-column definition list:
  "Pole star" (name and distance from the pole) and the object's reference star with
  its declination.
- **Tabs**: the six traditions as pills, selected = `gold-300` fill with `ink-950` text.
  Default to the first tab.
- **Tab panel card**, top to bottom: mono "{Tradition} name"; native name; italic
  meaning; a Scholars argue box ("Identification: {confidence}" + one sentence); a
  Tradition holds box (the summary, then a two-column "Earliest source" / "Later
  tellings"); a Calculation box headed "{home city}, {reference epoch}" with the cosmical
  rising sentence ("{object} rises together with the Sun around {date} (Julian)") and,
  when there is no sourced AV, "First dawn appearance: not computed. No published
  visibility value exists for these stars in our sources yet, so the engine reports the
  gap instead of guessing."; a "Sources:" line; the `reviewed=false` note in italic.

### Design: Birth Sky (`/birth-sky`, and the front-page hero)

- `<h1>` "Your birth sky" (on the front page the hero headline replaces it, Part 4B);
  lede: "The real sky on your date, read through six traditions. Each panel shows what
  someone in that tradition's home city would have seen, and the names and stories they
  gave those stars."
- **Form card**, one wrapping row: Birth date (required), Time (optional), Time zone
  (defaults to the browser's), primary button "Show my sky", and on the right in mono
  12px "Nothing you enter is stored."
- **Result heading**: the date and time as entered, e.g. "4 October 1990, 12:00 UT".
- **Six panels** in a wrapping grid (`flex: 1 1 340px`, three across on desktop, one on
  phones), in the order Babylonian, Greco-Roman, Egyptian, Vedic, Chinese, Maya. Each:
  tradition name (Bodoni 26px) with a mono status tag at top right (FREE in
  `verdigris-200` on the free panel; PAID or LOCKED in `gold-300` on the others); mono
  "Seen from {city}"; a Calculation pill and two or three computed sentences; a
  Tradition holds pill and one story sentence. Sky objects link to their
  `/sky-myths/{slug}` page.
- **Locked panel**: the same header, then a dashed `ink-600` box with the lock icon,
  "This sky is part of the paid plan." and an outlined `gold-300` button "See plans"
  linking to `/pricing`.
- Footer line in `ink-300`: "Positions from Starcode's astronomy engine. Each
  tradition's stars are read from its own home city." plus the unreviewed note when any
  story shown is unreviewed.
- The preview had a "Preview as Free / Paid" switch. **Don't build it**: what a visitor
  sees comes from `birth_sky_panels_unlocked()`.

### Design: analysis report, Sky Myths section

- Next to the report title, a gold mode chip: "Mode: Find the sky myths".
- Section `<h2>` "Sky Myths"; one sentence counting the objects found and naming any
  without curated entries; then a wrapping row of two boxes: Text analysis (translation
  notes, e.g. the KJV "Arcturus" for Hebrew ʿAsh, which the RSV renders "the Bear") and
  Calculation (the computed facts, or "No sky positions computed. The report found no
  date or era for this text, and the engine does not guess one.").
- Per sky object: `<h3>` name with a link "Open the {object} page"; six compact cards
  (`flex: 1 1 340px`): mono tradition label, confidence tag at top right, native name
  (Bodoni 22px), a one-line summary, then the claim pills. A ∅ cell is a "No entry" card
  with the not-attested sentence.
- AI hypothesis box after the objects, when there is one.
- Footer line on free-account locking, matching the existing reports' wording.
- Build these cards as a compact variant of `ClaimCard`, not a new component.

### Design: preview numbers to cross-check (not tests)

From the preview script: pyerfa long-term precession, Starcode's own Sun/Moon/planet
routines and ΔT, ERFA sidereal time, Schoch-style AV, apparent rising at −0.5667°. Once
your engine exists, compare. More than 1 day or 0.5° apart: investigate and report. Never
tune the engine to match these.

- Sirius first dawn appearance, Memphis, 139: **20 July (Julian)** at AV 10°;
  Elephantine 6 days earlier. (Already Part 1 tests 3 and 4.)
- Orion's belt (Alnilam) cosmical rising, all Julian: Memphis −2349 6 June; Babylon −999
  12 June; Kurukshetra −799 9 June; Athens −299 18 June; Chang'an −99 15 June; Tikal 700
  6 June.
- Distance from the north celestial pole: Thuban 0.1° (−2799), 2.5° (−2349); Kochab 6.5°
  (−999), 8.3° (1); Polaris 0.7° (2000). Alnilam declination: −16.3°, −14.0°, −8.1°,
  −4.7°, −1.2° at the same five years.
- 4 Oct 1990, 12:00 UT: full Moon at ecliptic longitude 11.0°, Sun 191.0°, Jupiter 129°.
  Moon in lodge Bì 壁, Sun in Zhěn 軫, Jupiter in Liǔ 柳 (by right ascension). Moon 2.0°
  from γ Peg (Uttara Bhādrapadā's junction star). Sirius first dawn appearance that year:
  Memphis about 4 Aug (3–5), Athens about 11 Aug (10–13). Venus superior conjunction 28
  days later. Alnilam 57° high at civil dawn at Memphis. Pleiades rise at Tikal about 2
  hours after nautical dusk. Engine calendars: 12 Mechir; 12.18.17.8.6, 2 Cimi 19 Chen.

---

## Part 1. Engine: stars, precession, horizon, heliacal events

All new astronomy code is **pure** (no DB, network or config), like the rest of
`astronomy/`.

### 1.1 Star subset: `backend/app/astronomy/stars.py`

- `Star` dataclass: `hr`, `name`, `bayer`, `ra_j2000_deg`, `dec_j2000_deg`,
  `pm_ra_arcsec_yr`, `pm_dec_arcsec_yr` (as BSC5 gives them), `vmag`.
- `BRIGHT_STARS`: every star used by a Part 2 figure or belt, plus every star brighter
  than V = 1.5.
- Build it with a committed, reproducible script, `backend/scripts/build_star_subset.py`,
  that reads BSC5 `catalog.gz` from CDS (`cdsarc` `V/50`) and writes the Python table.
  Never fetch at runtime. Header comment: source, `bsc5` key, download date, and the
  HEASARC public-access note.

### 1.2 Coordinates: `backend/app/astronomy/coordinates.py`

- Proper motion: linear from J2000. Comment why that's adequate at our stated accuracy,
  and note that high proper motion stars (Arcturus) really do move degrees over five
  millennia, which we apply.
- Precession J2000 → date with **Vondrák et al. 2011** (`vondrak-2011`). Don't use the
  Meeus ch. 21 / IAU 1976 polynomials: they're built for use near J2000 and this engine
  goes to 3000 BCE. Comment that choice.
- Obliquity of date and equatorial ↔ ecliptic (Meeus ch. 22 and 13; long-term obliquity
  from Vondrák 2011 if you implement its ecliptic expressions).
- Greenwich mean sidereal time from UT (Meeus ch. 12), using the existing
  `timescales.tt_to_ut` and ΔT.
- Horizontal coordinates (Meeus ch. 13), refraction (Meeus ch. 16, Sæmundsson), rising
  and setting (Meeus ch. 15).

### 1.3 Visibility: `backend/app/astronomy/visibility.py`

- `heliacal_rising(target, year, lat, lon, av_range=None)` (first morning visibility)
  and `heliacal_setting(...)` (last evening visibility). `target` is a star key or
  `"Venus"`, `"Jupiter"`, etc.
- Criterion: **arcus visionis**, Schoch's definition: the Sun's depression below the
  horizon at the moment the object rises (or sets). Authors define AV differently;
  record the definition in the docstring and return it in a `criterion` field.
- AV values **only from sources**:
  - Sirius: 10°, range 9–11° (`gautschy-2011`; `dejong-2006` for Ptolemy's ~11°).
  - Planets: transcribe from `schoch-1924` (free on ADS), with the page in a comment.
  - Other stars: look in `schoch-1924`, `schaefer-ae25` and `robinson-ucl`. If none
    gives a usable value for that star or its magnitude, **do not invent one.** Return
    `first_visibility=None` with `blocker="no sourced arcus visionis for this object"`,
    and still return the cosmical rising date (rising with the Sun), which is pure
    geometry.
- Always return a **range**: the dates at the low and high AV, the latitude used, and an
  `uncertainty_note` (atmosphere dominates; ΔT is negligible at day resolution; say so).
- `pole_star(year)`: the brightest star within N° of the north celestial pole, and its
  distance.

### 1.4 Facade and endpoints

- `astronomy/service.py`: `star_position(key, year, month, day)`,
  `heliacal_events(target, year, lat, lon)`, `pole_star(year)`.
- `api/v1/routers/reference.py`, all public with `rate_limiter`:
  `GET /astronomy/stars/{key}/position`, `GET /astronomy/heliacal`,
  `GET /astronomy/pole`. Year range −3000..3000, matching the planets.
- Update `GET /astronomy/engine` capabilities and accuracy notes.

### 1.5 Tests: `backend/tests/test_stars_and_visibility.py`

Against external sources, per CLAUDE.md:

1. **Precession vs ERFA.** Add `pyerfa` to the `dev` extra only (test oracle, not a
   runtime dependency). Compare our J2000 → date precession with ERFA's long-term
   precession functions (`erfa.ltp` / `erfa.ltpb`, which implement Vondrák 2011) at
   −3000, −1000, 0, +1000, +2000 for Sirius, Polaris, Thuban, Spica. Tolerance 1″.
2. **Thuban.** Within 1° of the north celestial pole in −2799 (2800 BCE), and closer
   than Polaris was then.
3. **Censorinus.** Sirius heliacal rising, year 139, Memphis (29.85°N, 31.25°E),
   AV 9–11°: the returned range overlaps 18–23 July (Julian). Source: `censorinus`
   via `gautschy-2011`.
4. **Latitude effect.** Same year, Elephantine (24.09°N, 32.89°E) rises 5–11 days
   earlier than Memphis (sources put Aswan about 8 days ahead of Cairo).
5. Ruff, format, mypy as usual. Note the new capabilities in `README.md` ("The astronomy
   is real") and the heliacal ±days caveat under "What this cannot do".

---

## Part 2. Curated data: `backend/app/knowledge/astromyth.py`

Pure module. Structures:

- `BIBLIOGRAPHY: dict[str, dict]`: exactly the Bibliography table. Fields: `citation_text`,
  `authors`, `year`, `publication`, `url`, `public_domain`, `kind`
  (`primary_translation` / `scholarly` / `reference_db`), `note`.
- `TRADITIONS`: key, label, `source_tradition` (existing enum value), home place, and a
  reference epoch with its reason:

  | Key | Home place | Lat, Lon | Ref. epoch | Why |
  |---|---|---|---|---|
  | `babylonian` | Babylon | 32.54, 44.42 | −1000 | MUL.APIN compiled before the 8th c. BCE |
  | `greco_roman` | Athens | 37.97, 23.72 | −300 | Aratus c. 275 BCE (note Hesiod c. 700 BCE) |
  | `egyptian` | Memphis | 29.85, 31.25 | −2350 | Pyramid Texts of Unas |
  | `vedic` | Kurukshetra | 29.97, 76.85 | −800 | Brāhmaṇa period. **Contested**: show range −1000 to −500 and say so |
  | `chinese` | Chang'an (Xi'an) | 34.26, 108.94 | −100 | `sun-kistemaker-1997` maps are for 100 BCE |
  | `maya` | Tikal | 17.22, −89.62 | 700 | Classic period (note Popol Vuh written c. 1554–58) |

- `SKY_OBJECTS`: `slug`, `label`, `kind` (`asterism` / `star` / `planet` / `band`),
  member stars by HR number. v1 set: `pleiades`, `orion`, `sirius`, `big-dipper`,
  `taurus-hyades`, `scorpius-antares`, `milky-way`, `venus`.
- `ENTRIES`: one per (sky object, tradition). Fields: `native_name`, `transliteration`,
  `meaning`, `identification` {`stars`, `confidence`: `secure` / `probable` /
  `disputed`, `citations`}, `accounts` [{`summary` (your own words, ≤120 words),
  `earliest_attestation`, `later_tellings`, `period`, `citations`}], `figure_lines`
  (pairs of HR numbers), optional `quote` (PD sources only), `reviewed=False`. Or
  `status="none_attested"` with a one-line note.
- `ECLIPTIC_BELTS` (needed by Part 4): name, meaning and identifying stars only, no
  myth accounts:
  - Babylonian "path of the Moon" constellations from `hunger-steele-2019`
  - Vedic nakṣatras with junction stars. Label honestly: the junction-star
    identifications follow the later Sūrya Siddhānta (`surya-siddhanta`) and
    `macdonell-keith-1912`, not the Vedic texts themselves.
  - Chinese 28 lodges with determinative stars from `sun-kistemaker-1997`. Lodges are
    defined in right ascension.

### 2.1 The v1 grid

Fill each cell from the listed keys only. **∅ = leave empty** with a "none securely
attested in our sources" note. Confidence is the identification's, not the story's.

| | Babylonian | Greco-Roman | Egyptian | Vedic | Chinese | Maya |
|---|---|---|---|---|---|---|
| **Pleiades** | MUL.MUL "the Stars". secure. `hunger-steele-2019` | Pleiades, daughters of Atlas; Hesiod's harvest and ploughing markers. secure. `hard-2015`, `evelyn-white-1914` | ∅ | Kṛttikā; "do not swerve from the east" (ŚB 2.1.2); wives of the Seven Ṛṣis. secure. `witzel-1999`, `eggeling-1882` | Mǎo 昴 lodge, White Tiger of the West. secure. `sun-kistemaker-1997` | K'iche' Motz "handful"; Yucatec tzab "rattle"; Popol Vuh's 400 boys. probable. `milbrath-1999`, `tedlock-1996` |
| **Orion** | MUL.SIPA.ZI.AN.NA "True Shepherd of Anu". secure. `hunger-steele-2019`, `white-2014` | Orion the hunter, killed by the Scorpion and set opposite it. secure. `hard-2015` | Sah, linked with Osiris; the king joins Sah in the Pyramid Texts. secure. `quack-2018`, `allen-2005` | Mṛgaśiras "deer's head", Ārdrā (Betelgeuse, Rudra); Prajāpati as a stag (AB 3.33); three-jointed arrow, perhaps the belt. probable. `keith-1920`, `eggeling-1882` | Shēn 參 lodge; brothers Shen and Shang set so they never meet. secure. `pankenier-2013`, `pankenier-2023` | Three hearthstones (Alnitak, Saiph, Rigel), M42 the fire; Orion as turtle. probable. `tedlock-1996`, `schele-villela`, `freidel-schele-parker-1993`, `milbrath-1999` |
| **Sirius** | KAK.SI.SÁ "the Arrow". secure. `hunger-steele-2019` | Seirios, Orion's dog; the dog-days star. secure. `hard-2015` | Sopdet/Sothis, linked with Isis; its rising heralds the year and the flood. secure. `quack-2018`, `gautschy-2011`, `censorinus` | Mṛgavyādha "deer-hunter", the archer of the Prajāpati story. probable. `keith-1920` | Tiānláng 天狼 "Celestial Wolf", with the Bow and Arrow aimed at it. secure. `sun-kistemaker-1997`, `pankenier-2013` | ∅ |
| **Big Dipper** | MUL.MAR.GÍD.DA "the Wagon". secure. `hunger-steele-2019` | The Bear (Callisto); never bathes in Ocean. secure. `hard-2015` | Meskhetyu, the bull's foreleg; linked with Seth. secure. `quack-2018`, `aea-db` | The Ṛkṣas "Bears" / Seven Ṛṣis. secure. `witzel-1999` | Běidǒu 北斗 "Northern Dipper", the Thearch's carriage. secure. `pankenier-2013` | Wuqub' Kaqix "Seven Macaw", shot by the Hero Twins. probable. `tedlock-1996` |
| **Taurus / Hyades / Aldebaran** | GU4.AN.NA "Bull of Heaven". secure (link to Gilgamesh's bull is interpretation). `hunger-steele-2019`, `white-2014` | The Bull (Europa); the Hyades. secure. `hard-2015` | ∅ | Rohiṇī (Aldebaran). secure. `witzel-1999`, `macdonell-keith-1912` | Bì 畢 "the Net" lodge (Hyades). secure. `sun-kistemaker-1997` | ∅ |
| **Scorpius / Antares** | MUL.GÍR.TAB "the Scorpion". secure. `hunger-steele-2019` | The Scorpion that killed Orion. secure. `hard-2015` | ∅ | Jyeṣṭhā "eldest" (Antares), with Anurādhā and Mūla. secure. `macdonell-keith-1912` | Xīn 心 "Heart" lodge in the Azure Dragon; Antares is Dàhuǒ 大火 "Great Fire", the Shang of the Shen/Shang story. secure. `pankenier-2013`, `pankenier-2023` | Scorpion in the Paris Codex "zodiac". disputed. `milbrath-1999` |
| **Milky Way** | ∅ | Galaxias, milk from Hera. secure. `hard-2015` | ∅ (Nut link is argued; no bibliography source yet) | ∅ for the Vedic period | Tiānhé 天河 / Yúnhàn 雲漢 "Sky River"; Weaving Maid (Vega) and Ox (Altair). Earliest mention (Mao 203) has no love story; the romance is later. secure. `legge-1871`, `pankenier-2013` | Sak beh "white road"; road to Xibalba. probable. `milbrath-1999`, `tedlock-1996`, `freidel-schele-parker-1993` |
| **Venus** | Dilbat, Ištar; the Venus Tablet records first and last visibilities. secure. `venus-tablet-ammisaduqa`, `white-2014` | Phosphoros (morning) and Hesperos (evening), one star. secure. `hard-2015` | Fill only if `quack-2018` supports it, else ∅ | Śukra. Post-Vedic (Jyotiṣa): label the period. `surya-siddhanta` | Tàibái 太白 "Great White"; military omens. secure. `pankenier-2013`, `shiji-tianguan-shu` | Dresden Codex Venus table; first morning appearance as a dangerous time. secure. `dresden-codex`, `milbrath-1999` |

Every `accounts` entry separates **what the earliest source says** from **later
tellings**. Mao 203 is the model case: the earliest text names the Weaving Maid and the
Ox; the romance comes centuries later.

### 2.2 Lexicon

Add native names to `agents/lexicon.py` as aliases of the canonical entities (Part 5
uses them): MUL.MUL, Krittika/Kṛttikā, Kimah (Hebrew Pleiades: Job 9:9, 38:31,
Amos 5:8), Sopdet, Sothis, Seirios, KAK.SI.SÁ, Meskhetyu, Saptarishi / Seven Rishis,
Seven Macaw / Wuqub' Kaqix, Rohini, Dilbat, Taibai, Galaxias, Tianhe / Sky River,
Tianlang, Beidou. **Short romanised Chinese names** (Mao, Shen, Bi, Xin) collide with
ordinary words and names: match them only as CJK characters (昴, 參, 畢, 心) or with
"lodge"/"xiu"/"star" adjacent. Test that "Mao Zedong" does not detect the Pleiades.

### 2.3 Export: `backend/scripts/export_astromyth.py`

Writes `frontend/data/astromyth.json`: traditions, objects, entries, bibliography, and
precomputed **frames** every 250 years from −3000 to +2000. Each frame: RA/Dec of date
for every figure star, each object's declination, whether it's circumpolar at each home
latitude, its heliacal events at each home place (or `null` + blocker), and the pole
star. `--check` exits non-zero if the committed JSON is stale; add it to the CI
`backend` job.

### 2.4 Tests: `backend/tests/test_astromyth_data.py`

Every citation key resolves; every non-∅ cell has ≥1 citation; confidence is one of the
three values; every `figure_lines` HR exists in `BRIGHT_STARS`; every `quote` comes from
a `public_domain=True` source; summaries ≤120 words and contain no em dash; no URL
appears that isn't in `BIBLIOGRAPHY`; every `reviewed` is `False`; home coordinates and
epochs are in range; the export `--check` passes.

---

## Part 3. Sky Myths explainer (`/sky-myths`)

- Routes: `frontend/app/sky-myths/page.tsx` (index: 8 cards, each with a mini figure)
  and `frontend/app/sky-myths/[slug]/page.tsx` with `generateStaticParams` and
  `generateMetadata`. Server components reading `frontend/data/astromyth.json`. No API
  calls.
- Client components: `components/StarFigure.tsx` (SVG, stereographic projection centred
  on the object, star radius by magnitude, the selected tradition's lines),
  `components/TraditionTabs.tsx`, `components/EpochSlider.tsx` (snaps to the 250-year
  frames, label in BCE/CE).
- Two objects have no star figure. **Venus**: draw its morning-star / evening-star cycle
  (about 584-day synodic period) from engine positions for the frame year. **Milky Way**:
  draw a schematic band along galactic latitude 0, using the IAU J2000 north galactic
  pole (RA 192.8595°, Dec +27.1283°), plus the named stars a tradition places beside it
  (Vega and Altair for the Chinese tab).
- Each tradition tab shows: native name and meaning; identification with a confidence
  badge (icon + text, never colour alone); earliest attestation vs later tellings;
  sources; computed facts for the selected epoch (e.g. "around 1000 BCE at Babylon,
  first visible before dawn in late May to early June", or the blocker). Type badges go
  through `lib/claims.ts` (identification → `scholarly_interpretation`, story →
  `traditional_interpretation`, computed → `astronomical_calculation`). Don't inline
  claim styling.
- ∅ cells render, not hide: "No securely attested Egyptian name for these stars in the
  sources we use." Absence is information.
- `reviewed=false` note: "This summary hasn't been checked against its source yet."
- Links: header nav item "Sky myths"; a link from `/explore`; add `app/sitemap.ts` and
  `app/robots.ts`.
- Tests: a11y suite covers both pages in both themes (tabs follow the ARIA tabs pattern;
  slider labelled with the current year; SVG has `<title>`/`<desc>` naming the stars).
  e2e: index shows 8 cards; switching tabs changes the native name; moving the slider
  changes the year label and the pole star.
- Copy rules from section 0 apply.

---

## Part 4. Birth Sky (`/birth-sky`)

### 4.1 Backend

- Router `backend/app/api/v1/routers/birth_sky.py` (thin): `POST /api/v1/birth-sky`,
  `OptionalUser`, `rate_limiter("birth_sky")`.
- Body: `{ "date": "YYYY-MM-DD" (Gregorian, 1000–3000 CE), "local_time": "HH:MM" | null,
  "utc_offset_minutes": int }`. The frontend gets the offset from `Intl` for that date
  and zone, so the backend needs no timezone database.
- Service `backend/app/services/birth_sky.py`. Each panel is computed **for the
  tradition's home city** (D5) and returns typed items: computed facts
  (`astronomical_calculation`, engine named) and names/stories (from Part 2, typed and
  cited).

  | Panel | Computed for the date |
  |---|---|
  | Babylonian | Sun, Moon and visible planets placed among the path-of-the-Moon constellations; Moon phase |
  | Greco-Roman | Sun's and Moon's constellation (existing `ecliptic_constellation()`, with the existing sign-vs-constellation note); Hesiod-calendar status at Athens for Pleiades and Sirius (sourced AV only) |
  | Egyptian | Egyptian civil date (existing calendar engine); days before/after Sirius's heliacal rising at Memphis that year; Sah at dawn or dusk. Decans out of scope (identifications contested) |
  | Vedic | Moon's and Sun's nakṣatra by **nearest junction star in ecliptic longitude of date**. No ayanāṃśa needed; say so |
  | Chinese | Moon's, Sun's and Jupiter's lodge by **right ascension of date**; sexagenary day and year (existing calendar engine) |
  | Maya | Tzolk'in and Haab (existing engine); Venus phase (morning/evening/hidden) and days since its last heliacal rising (Schoch AV); Pleiades at dusk at Tikal |

- No time given: compute the Moon at the start and end of the local day. If it crosses
  a boundary, show both, typed as a range.
- Gating: add `birth_sky_panels_unlocked(user) -> frozenset[str]` to `entitlements.py`
  with a docstring. `{"babylonian"}` for anonymous and free; all six for paid and admin.
  Locked panels keep their keys, tradition label and ordering; only the readable fields
  are withheld ("locking is not deletion").
- Privacy (D7): nothing written to the DB; no audit record; don't log the body.
- No model calls.

### 4.2 Frontend

- `frontend/app/birth-sky/page.tsx`: date (required), time (optional), timezone
  (defaults to the browser's). Six panels; locked ones show an upgrade link to
  `/pricing`. Every sky object links to its `/sky-myths/[slug]` page.
- Intro copy (D8) states plainly what this is: the real sky on your date, read through
  six traditions' names and stories.
- Build the form and the results as reusable client components,
  `components/BirthSkyForm.tsx` and `components/BirthSkyPanels.tsx`, laid out as in
  "Design: Birth Sky". Part 4B puts the same components on the front page.

### 4.3 Tests

- External anchors: 21 Dec 2012 → 13.0.0.0.0, 4 Ajaw 3 K'ank'in. For the nakṣatra and
  lodge logic, find a published lunar occultation date of Aldebaran, Regulus, Spica or
  Antares (IOTA or USNO list; cite it in the test) and assert the Moon lands in Rohiṇī,
  Maghā, Citrā or Jyeṣṭhā and the matching lodge.
- Gating in the `tests/test_billing.py` style: anonymous, free, paid, admin, each path
  asserted independently.
- Nothing persisted: row counts unchanged after a request.
- a11y and e2e: free user sees one open panel and five locked ones; admin sees six.

---

## Part 4B. Front page (D11)

The homepage, `frontend/app/page.tsx`, gets two new sections **above** everything it
has now. **Delete nothing, reword nothing** in the existing content.

New page order, top to bottom:

1. **Hero: Birth Sky** (wider container, `max-w-6xl`):
   - The existing `<Logo />` moves up to here.
   - Mono eyebrow "Six ancient skies".
   - The page's only `<h1>`: "Your birthday, under six ancient skies."
   - Lede: "Enter your birth date. See what a scribe in Babylon, a priest in Memphis and
     four other ancient sky-watchers saw that day, and the names they gave those stars."
   - `<BirthSkyForm />`. Results render **in place** with `<BirthSkyPanels />`, under
     the form: no navigation, no birth date in the URL, nothing in storage (D7). On
     results, move focus to the result heading and scroll it into view.
2. **Sky Myths strip**: `<h2>` "One sky, six traditions"; the 8 sky objects as cards
   (mini star figure, name, how many traditions have an entry) linking to
   `/sky-myths/{slug}`; a link "All sky myths". Server-rendered from a slim index of
   `astromyth.json` (names, slugs, figure stars only), so the homepage doesn't ship the
   precomputed frames.
3. **Everything that's there now, unchanged, in its current order** (`max-w-3xl`): the
   eyebrow "Ancient text & sky analysis", the "Paste the text. Read the sky behind it."
   headline (now an `<h2>`, same words and classes), its lede, `<AnalyzeBox />`, "How it
   reads", "What you get back".

Also:

- Rewrite the docstring at the top of `page.tsx` to describe the new order and why
  (Birth Sky is the hook; the analysis tool follows for visitors with a text in hand).
- Header nav (`SiteHeader.tsx`): add "Sky myths" (`/sky-myths`, if Part 3 hasn't) and
  "Birth sky" (`/birth-sky`) after Explore. Keep every existing item.
- Homepage metadata: a title and description that name both the birth sky and the
  ancient-text analysis.
- **Cold start.** Render's free tier sleeps, and this form is now the first thing a
  visitor uses. When the hero form first gets focus, send one warm-up request to the
  existing liveness route, `GET /health/live` in `api/v1/routers/health.py` (it touches
  no dependencies). While a request is pending past 3 seconds, show "Waking the sky
  engine. The first request can take up to a minute." Never a bare spinner.
- Tests: e2e: the hero form is the first form on the page; submitting a date as an
  anonymous visitor shows the Babylonian panel open and five locked; the AnalyzeBox and
  both existing sections are still present. The existing homepage e2e and keyboard tests
  keep passing: if one selects the old headline as an `<h1>`, update the selector, never
  delete the test. a11y: exactly one `<h1>`, in both themes.

---

## Part 5. Astromythology analysis mode

### 5.1 Wiring

- Add `"astromythology"` to the `Literal` in `schemas/analysis.py` and to
  `AnalysisMode` in `frontend/lib/types.ts`. `is_dating_mode("astromythology")` stays
  `False` (test it).
- `orchestrator.py`: `ASTROMYTH_PIPELINE` = Language, SourceIdentification, Entity,
  Calendar, Astronomy, **AstromythologyAgent**, **AstromythSynthesisAgent**, Evidence.
  Drops HistoricalContext and Interpretation, so 5 model calls instead of 6. Register in
  `PIPELINES_BY_MODE`.
- `contracts.py`: `Section.SKY_MYTHS = "sky_myths"` after `ASTRONOMICAL_REFERENCES`,
  with a title and an `EMPTY_SECTION_REASONS` entry. Check `alembic check`.

### 5.2 `AstromythologyAgent` (`name="astromythology"`, deterministic, no model)

For each sky object the lexicon detected that has curated entries:

- One `scholarly_interpretation` identification claim per non-∅ cell, citations from
  `BIBLIOGRAPHY` with `verified=True`, payload `{sky_object, tradition, confidence_label,
  reviewed}`.
- One `traditional_interpretation` claim per account, same payload.
- **Only if the run has a date or an era** (calendar agent dates, or the identified
  source's composition range): heliacal events and visibility at the relevant
  tradition's home place, at both ends of the era, as `astronomical_calculation`
  claims naming the engine and `vondrak-2011` plus the AV source.
- No date and no era: compute nothing, and say why in `reasoning_summary`. Same
  restraint as the astronomy agent. Add this to CLAUDE.md's invariants.

### 5.3 `AstromythSynthesisAgent` (`name="astromyth_synthesis"`, model)

- Prompt tagged `<task>astromyth_synthesis</task>`. Input: the excerpt plus the curated
  entry ids found. Output: `textual_analysis` (what the text says about the object) and
  at most 5 `ai_hypothesis` claims linking a passage to a tradition, each referencing
  curated entry ids.
- `offline_engine.py`: explicit refusal handler. The section reports unavailable and the
  rest renders.
- `contracts.py`: `ASTROMYTH_AGENT_NAMES = frozenset({"astromyth_synthesis"})`. In
  `coerce_claim()`, claims from these agents typed `verified_history` or
  `astronomical_calculation` are downgraded to `ai_hypothesis`, visibly, in every mode.
  Mirrors the dating-agent rule. Tests in `test_contracts.py`.

### 5.4 Frontend

- `AnalyzeBox.tsx`: third button "Find the sky myths", secondary style, anonymous OK.
- `ReportView.tsx`: render `sky_myths` grouped by sky object, one row per tradition,
  via `ClaimCard`; each object links to `/sky-myths/[slug]`.

### 5.5 Tests

- `test_agents.py`: pipeline selection; offline refusal leaves other sections intact;
  no computed claims without a date or era.
- `test_api.py`: mode accepted; anonymous allowed; free users get the same interpretive
  locking as `analyze`.
- e2e: paste KJV Job 9:9, "Which maketh Arcturus, Orion, and Pleiades, and the chambers
  of the south." Sky Myths shows Orion and Pleiades rows.

### 5.6 Docs

`CLAUDE.md`: pipeline table, modes paragraph, the new invariant, testing map, and the
cost section (this mode: 5 calls per run). `README.md` features. `docs/API.md` for every
new endpoint. `docs/USER_GUIDE.md` for the three features.

---

## Out of scope (v1)

Egyptian decans; other traditions (Norse, Aboriginal Australian, Polynesian, Andean);
user location or geocoding; Birth Sky share links; personality or fortune readings;
fringe theories as identifications; Stellarium data; artwork images.

## Done means (each part)

`pytest -q`, `ruff check`, `ruff format --check`, `npm test`, `npm run typecheck`,
`npm run lint`, `npm run build`, Playwright e2e + a11y all green; docs updated; CI
green on `claude/astromythology`. Finish each part with a short report: what shipped,
which cells were left ∅ and why, and which AV values had no source.
