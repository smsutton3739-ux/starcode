"""The two agents of the "Find the sky myths" analysis mode.

``AstromythologyAgent`` is deterministic. It reads the sky objects the lexicon already
found in the text, looks each one up in the curated grid (``knowledge/astromyth.py``) and
emits what the grid says, typed exactly as the grid types it: an identification is a
``scholarly_interpretation`` carrying its bibliography, an account is a
``traditional_interpretation``. It adds nothing the grid does not hold, and an empty cell
stays empty.

It computes sky events only when the run already has a date or an era, from the calendar
agent or from the corpus work the text was identified as. Without one it computes
nothing and says so, for the same reason the astronomy agent declines to correlate
eclipse imagery with an arbitrary eclipse: over a wide enough span every star rises on
some date that can be made to fit.

``AstromythSynthesisAgent`` is the one model call the mode adds. It may observe what the
text says about an object and offer at most five hypotheses linking a passage to a
tradition, each tied to curated entry ids it was given. The contract downgrades anything
it types as evidence (``ASTROMYTH_AGENT_NAMES`` in ``contracts.py``). Offline it refuses,
and the section reports the gap while everything above it still renders.
"""

from __future__ import annotations

from typing import Any

from app.agents.base import SHARED_SYSTEM_RULES, AgentResult, AnalysisContext, BaseAgent
from app.agents.contracts import CitationDraft, ClaimDraft, ClaimType, Section
from app.astronomy import service as astro
from app.astronomy import visibility
from app.astronomy.coordinates import VONDRAK_2011
from app.astronomy.dating_search import year_label
from app.astronomy.stars import BRIGHT_STARS
from app.core.config import settings
from app.core.logging import get_logger
from app.knowledge import astromyth
from app.knowledge.corpus import HISTORICAL_SOURCES

logger = get_logger(__name__)

#: Lexicon canonical names (``agents/lexicon.py``) that stand for a curated sky object.
#:
#: Zodiac signs are deliberately absent. The lexicon matches "the bull" and "the
#: scorpion" as the signs, and a sacrificial bull is not the Hyades; Taurus and Scorpius
#: reach the grid through their named stars (Aldebaran, the Hyades, Antares) instead.
TERM_TO_SKY_OBJECT: dict[str, str] = {
    "Pleiades": "pleiades",
    "Orion": "orion",
    "Sirius": "sirius",
    "Ursa Major": "big-dipper",
    "Hyades": "taurus-hyades",
    "Aldebaran": "taurus-hyades",
    "Antares": "scorpius-antares",
    "Milky Way": "milky-way",
    "Venus": "venus",
}

#: Categories of a detected reference that name a thing in the sky, as opposed to an
#: event (an eclipse, a phase). Only these count as "found, but not in the grid".
_OBJECT_CATEGORIES = frozenset(
    {"star", "constellation", "planet", "astronomical_object", "zodiac_sign"}
)

#: How much a grid confidence label is worth as a claim confidence. These describe the
#: identification's standing in the cited literature, not the story's truth.
CONFIDENCE_BY_LABEL: dict[str, float] = {"secure": 0.85, "probable": 0.65, "disputed": 0.4}

#: The cited sources for the computation itself, named on every computed claim.
ALGORITHM_REFERENCE = (
    f"Precession: {VONDRAK_2011}. Heliacal criterion: {visibility.CRITERION_SOURCES[0]}."
)

NO_ERA_REASON = (
    "No sky positions computed. The report found no date or era for this text, and the "
    "engine does not guess one."
)

_CORPUS_TITLES = {s["slug"]: s["title"] for s in HISTORICAL_SOURCES}

#: The six traditions, keyed by the corpus's own tradition value, so a text identified
#: as, say, the Dresden Codex computes only the Maya sky.
_TRADITION_BY_SOURCE = {t["source_tradition"]: t["key"] for t in astromyth.TRADITIONS}


def citation(key: str) -> CitationDraft:
    """A closed-bibliography key (or seed-corpus slug) as a verified citation.

    ``verified=True`` means "this work exists and is in our bibliography" (decision D3),
    which is true of every key the grid uses; ``test_astromyth_data.py`` checks that each
    one resolves. Whether a person has checked the summary against the work is the
    separate ``reviewed`` flag, carried in each claim's payload.
    """
    book = astromyth.BIBLIOGRAPHY.get(key)
    if book is None:
        return CitationDraft(
            citation_text=_CORPUS_TITLES.get(key, key),
            title=_CORPUS_TITLES.get(key),
            reference_kind="primary",
            verified=True,
        )
    return CitationDraft(
        citation_text=book["citation_text"],
        authors=list(book.get("authors") or []),
        publication=book.get("publication"),
        year=book.get("year"),
        url=book.get("url"),
        reference_kind="primary" if book["kind"] == "primary_translation" else "secondary",
        verified=True,
    )


def detected_objects(references: list[dict]) -> tuple[dict[str, list[str]], list[str]]:
    """Sky-object slugs the text names, with the words it used, plus what had no entry.

    Returned in grid order rather than text order, so two texts naming the same objects
    produce the same report layout.
    """
    surfaces: dict[str, list[str]] = {}
    uncurated: list[str] = []
    for reference in references:
        slug = TERM_TO_SKY_OBJECT.get(reference.get("term", ""))
        if slug is not None:
            words = surfaces.setdefault(slug, [])
            if reference["surface"] not in words:
                words.append(reference["surface"])
        elif reference.get("category") in _OBJECT_CATEGORIES:
            term = reference.get("term")
            if term and term not in uncurated:
                uncurated.append(term)
    ordered = {slug: surfaces[slug] for slug in astromyth.SKY_OBJECT_SLUGS if slug in surfaces}
    return ordered, uncurated


def era_years(ctx: AnalysisContext) -> tuple[list[int], str] | None:
    """The years to compute for, and where they came from, or None.

    Dates the text itself gives come first; failing those, the composition window of the
    corpus work the text was identified as (a strong identification only: the closest
    weak match is not this text). Both ends of a range are computed, because a star's
    rising drifts by about a day every 70 years and a reader comparing a tradition's
    calendar with the sky needs to see the drift across the era, not one point in it.
    """
    dated = sorted(
        {
            int(c["astronomical_year"])
            for c in ctx.calendar.get("conversions", [])
            if isinstance(c.get("astronomical_year"), int)
            and -3000 <= c["astronomical_year"] <= 3000
        }
    )
    if dated:
        ends = sorted({dated[0], dated[-1]})
        return ends, "the date the text itself gives" if len(ends) == 1 else (
            "the earliest and latest dates the text itself gives"
        )

    source = ctx.source_identification or {}
    meta = source.get("metadata") or {}
    earliest, latest = meta.get("composition_earliest_year"), meta.get("composition_latest_year")
    if source.get("identified") and isinstance(earliest, int) and isinstance(latest, int):
        ends = sorted({max(-3000, earliest), min(3000, latest)})
        return ends, f"the composition window of {source.get('title', 'the identified work')}"
    return None


def _event_text(event: dict | None) -> str | None:
    """'12 June 1000 BCE (Julian)' before 1582, '3 June 1990' after."""
    if not event:
        return None
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]  # fmt: skip
    if event["gregorian"]["year"] >= 1583:
        g = event["gregorian"]
        return f"{g['day']} {months[g['month'] - 1]} {year_label(g['year'])}"
    j = event["julian"]
    return f"{j['day']} {months[j['month'] - 1]} {year_label(j['year'])} (Julian)"


class AstromythologyAgent(BaseAgent):
    name = "astromythology"
    description = "sky myths from the curated grid"

    def run(self, ctx: AnalysisContext) -> AgentResult:
        result = AgentResult(
            agent_name=self.name, provider="deterministic", model="starcode-astromyth/1.0"
        )
        references = ctx.astronomy.get("references") or []
        found, uncurated = detected_objects(references)
        era = era_years(ctx)

        objects: list[dict[str, Any]] = []
        computed_any = False
        for slug, words in found.items():
            obj = astromyth.sky_object(slug)
            assert obj is not None
            cells = []
            for record in astromyth.entries_for(slug):
                cells.append(self._cell(record))
                if record["status"] == "attested":
                    result.claims.extend(self._entry_claims(record, obj))
            computed = self._computed_claims(obj, found_cells=cells, era=era, ctx=ctx)
            computed_any = computed_any or bool(computed)
            result.claims.extend(computed)
            objects.append({"slug": slug, "label": obj["label"], "surfaces": words, "cells": cells})

        for ordering, claim in enumerate(result.claims):
            claim.ordering = ordering

        computation_note = self._computation_note(found, era, computed_any)
        ctx.astromyth = {
            "objects": objects,
            "uncurated": uncurated,
            "era": {"years": era[0], "basis": era[1]} if era else None,
            "computed": computed_any,
            "computation_note": computation_note,
            "entry_ids": [
                c["entry_id"] for o in objects for c in o["cells"] if c["status"] == "attested"
            ],
        }
        result.data = dict(ctx.astromyth)
        result.reasoning_summary = self._summary(found, uncurated, era, computed_any)
        return result

    # ---- grid -----------------------------------------------------------------------

    @staticmethod
    def _cell(record: dict) -> dict[str, Any]:
        """The structure the report lays its cards out by.

        The native name is carried here, outside the gated claims, on purpose: it is the
        same name the free, public Sky Myths page for this object shows every visitor, so
        withholding it here would lock nothing. What the entry *says* (the identification
        and the stories) stays in claims and is gated like every other interpretation.
        """
        tradition = astromyth.tradition(record["tradition"])
        assert tradition is not None
        cell: dict[str, Any] = {
            "entry_id": record["id"],
            "tradition": record["tradition"],
            "tradition_label": tradition["label"],
            "status": record["status"],
            "reviewed": record["reviewed"],
        }
        if record["status"] == "attested":
            cell["native_name"] = record["native_name"]
            cell["transliteration"] = record["transliteration"]
            cell["confidence_label"] = record["identification"]["confidence"]
        else:
            cell["note"] = record["note"]
        return cell

    def _entry_claims(self, record: dict, obj: dict) -> list[ClaimDraft]:
        tradition = astromyth.tradition(record["tradition"])
        assert tradition is not None
        ident = record["identification"]
        label = ident["confidence"]
        payload = {
            "sky_object": obj["slug"],
            "tradition": record["tradition"],
            "entry_id": record["id"],
            "confidence_label": label,
            "reviewed": record["reviewed"],
        }
        name = record["native_name"]
        translit = record.get("transliteration")
        if translit and not translit.startswith(name):
            name = f"{name} ({translit})"
        meaning = f": {record['meaning']}" if record.get("meaning") else ""
        claims = [
            self.make_claim(
                section=Section.SKY_MYTHS,
                claim_type=ClaimType.SCHOLARLY_INTERPRETATION,
                statement=(f"The {tradition['label']} name for {_the(obj)} is {name}{meaning}."),
                reasoning=ident["note"],
                confidence=CONFIDENCE_BY_LABEL[label],
                confidence_basis=(
                    f"The cited sources rate this identification {label}. "
                    + ("" if record["reviewed"] else astromyth.REVIEWED_NOTE)
                ).strip(),
                citations=[citation(k) for k in dict.fromkeys(ident["citations"])],
                payload={**payload, "kind": "identification"},
            )
        ]
        for index, account in enumerate(record["accounts"]):
            when = "; ".join(
                part
                for part in (
                    f"Earliest attestation: {account['earliest_attestation']}."
                    if account.get("earliest_attestation")
                    else "",
                    f"Later tellings: {account['later_tellings']}."
                    if account.get("later_tellings")
                    else "",
                )
                if part
            )
            claims.append(
                self.make_claim(
                    section=Section.SKY_MYTHS,
                    claim_type=ClaimType.TRADITIONAL_INTERPRETATION,
                    statement=account["summary"],
                    reasoning=(
                        f"What the {tradition['label']} sources tell about {obj['label']}. "
                        "Reported as the tradition's account, not as a fact about the sky. " + when
                    ).strip(),
                    confidence=CONFIDENCE_BY_LABEL[label],
                    confidence_basis=(
                        "Confidence that the cited sources tell this, not that it is true. "
                        + ("" if record["reviewed"] else astromyth.REVIEWED_NOTE)
                    ).strip(),
                    citations=[citation(k) for k in dict.fromkeys(account["citations"])],
                    payload={**payload, "kind": "account", "account_index": index},
                )
            )
        return claims

    # ---- computation -----------------------------------------------------------------

    def _computed_claims(
        self,
        obj: dict,
        *,
        found_cells: list[dict],
        era: tuple[list[int], str] | None,
        ctx: AnalysisContext,
    ) -> list[ClaimDraft]:
        """Heliacal events of the object's reference star at each relevant home place.

        Only with an era. "Relevant" means the traditions with an attested entry for the
        object, narrowed to one when the text was identified as a work of one of the six
        traditions: a Maya codex has no business computing the sky over Athens.
        """
        if era is None or obj["reference_star"] is None:
            return []
        traditions = [c["tradition"] for c in found_cells if c["status"] == "attested"]
        source = ctx.source_identification or {}
        own = _TRADITION_BY_SOURCE.get(source.get("tradition") or "")
        if source.get("identified") and own in traditions:
            traditions = [own]

        star = BRIGHT_STARS[obj["reference_star"]]
        years, basis = era
        claims: list[ClaimDraft] = []
        for key in traditions:
            tradition = astromyth.tradition(key)
            assert tradition is not None
            home = tradition["home"]
            for year in years:
                try:
                    events = astro.heliacal_events(
                        star.key, year, home["latitude"], home["longitude"]
                    )
                except astro.AstronomyError as exc:
                    logger.info("astromyth.heliacal_skipped", star=star.key, error=str(exc))
                    continue
                claim = self._heliacal_claim(obj, star.name, tradition, year, basis, events)
                if claim is not None:
                    claims.append(claim)
        return claims

    def _heliacal_claim(
        self,
        obj: dict,
        star_name: str,
        tradition: dict,
        year: int,
        basis: str,
        events: dict,
    ) -> ClaimDraft | None:
        place = tradition["home"]["name"]
        who = star_name if obj["kind"] == "star" else f"{star_name}, the star used for {_the(obj)},"
        where = f"At {place} in {year_label(year)}"
        av = events.get("arcus_visionis")
        first = (events.get("first_visibility") or {}).get("nominal")
        rises = _event_text(events.get("rises_with_sun"))
        sets = _event_text(events.get("sets_with_sun"))

        if first and av:
            earliest = _event_text(events["first_visibility"].get("earliest"))
            latest = _event_text(events["first_visibility"].get("latest"))
            statement = (
                f"{where}, {who} first became visible before dawn on about "
                f"{_event_text(first)}, between {earliest} and {latest} for an arcus "
                f"visionis of {av['low_deg']:g} to {av['high_deg']:g} degrees."
            )
            source_note = f"Arcus visionis from {'; '.join(av['sources'])}. {av['note']}"
        elif rises:
            statement = f"{where}, {who} rose together with the Sun on {rises}" + (
                f" and set together with it on {sets}." if sets else "."
            )
            source_note = (
                "Its first visibility before dawn is not dated: "
                f"{events.get('blocker') or visibility.NO_AV_BLOCKER}."
            )
        elif events.get("blocker"):
            statement = f"{where}, {who} had no heliacal rising: {events['blocker']}"
            statement = statement.rstrip(".") + "."
            source_note = ""
        else:
            return None

        return self.make_claim(
            section=Section.SKY_MYTHS,
            claim_type=ClaimType.ASTRONOMICAL_CALCULATION,
            statement=statement,
            reasoning=(
                f"Computed for {tradition['label']} at its home place, {place}, for "
                f"{year_label(year)}, a year taken from {basis}. This establishes what the "
                "sky did; it does not establish that the text or the tradition refers to "
                f"it. {source_note} {events.get('uncertainty_note') or ''}"
            ).strip(),
            confidence=0.85 if first and av else 0.9,
            confidence_basis=events.get("calendar_note"),
            engine=astro.ENGINE_NAME,
            algorithm_reference=ALGORITHM_REFERENCE,
            payload={
                "sky_object": obj["slug"],
                "tradition": tradition["key"],
                "kind": "heliacal",
                "year": year,
                "place": tradition["home"],
                "events": events,
                "arcus_visionis_source_keys": (av or {}).get("source_keys", []),
            },
        )

    # ---- prose ------------------------------------------------------------------------

    @staticmethod
    def _computation_note(found: dict, era: tuple | None, computed: bool) -> str:
        if not found:
            return "No sky objects from the curated grid were found, so nothing was computed."
        if era is None:
            return NO_ERA_REASON
        if not computed:
            return (
                "The text has an era, but none of the objects it names has a single star "
                "the engine can rise and set (the Milky Way is a band and Venus a planet), "
                "so nothing was computed."
            )
        return (
            f"Sky events computed for {' and '.join(year_label(y) for y in era[0])}, from {era[1]}."
        )

    @staticmethod
    def _summary(found: dict, uncurated: list[str], era: tuple | None, computed: bool) -> str:
        if not found:
            names = (
                f" It names {', '.join(uncurated)}, which the grid does not cover."
                if uncurated
                else ""
            )
            return (
                "Looked up every sky object the lexicon detected in the curated grid of eight "
                f"objects across six traditions and found none of them.{names} The grid is "
                "small by design; absence here means nothing about the text."
            )
        labels = ", ".join(astromyth.sky_object(s)["label"] for s in found)  # type: ignore[index]
        parts = [
            f"Reported the curated entries for {labels}: one cited identification per "
            "tradition that attests the object, and each account those sources give, typed "
            "as the grid types them. Empty cells are left empty, not filled.",
        ]
        if uncurated:
            parts.append(f"Also named, with no curated entries: {', '.join(uncurated)}.")
        if era is None:
            parts.append(
                "The text supplied no date and was not identified with a dated work, so no "
                "risings were computed: with no era, a rising can be matched to whatever "
                "date suits, which proves nothing."
            )
        elif computed:
            parts.append(
                f"Computed heliacal events at each tradition's home place for "
                f"{' and '.join(year_label(y) for y in era[0])} ({era[1]}). First "
                "visibility is dated only where a sourced arcus visionis exists."
            )
        return " ".join(parts)


# ======================================================================================
# The model call
# ======================================================================================

MAX_HYPOTHESES = 5


class AstromythSynthesisAgent(BaseAgent):
    name = "astromyth_synthesis"
    description = "what the text says about its sky objects"
    max_tokens = 4000

    SYSTEM = (
        SHARED_SYSTEM_RULES
        + """
You read a text against a small curated grid of what six traditions (Babylonian,
Greco-Roman, Egyptian, Vedic, Chinese, Maya) called certain sky objects. You are given
the ids of the grid entries that match objects the text names.

Two outputs, nothing else:

  1. text_notes: observations about what THIS text says about each object: wording,
     translation choices, what the object does in the passage. Typed textual_analysis.
  2. hypotheses: at most five possible links between a passage of the text and one of
     the traditions, each naming the grid entry ids it rests on. These are conjectures
     and are stored as ai_hypothesis whatever you call them.

Never identify a star with a name yourself, never date anything, and never present a
computed sky event: the platform computes those deterministically and will downgrade any
such claim from you. Do not cite works; the grid already carries its citations.
"""
    )

    def run(self, ctx: AnalysisContext) -> AgentResult:
        result = AgentResult(agent_name=self.name)
        found = getattr(ctx, "astromyth", None) or {}
        entry_ids: list[str] = list(found.get("entry_ids") or [])
        if not entry_ids:
            result.provider, result.model = "deterministic", "none"
            result.status = "skipped"
            result.reasoning_summary = (
                "No curated entries matched this text, so there was nothing to read it "
                "against and no model was called."
            )
            return result

        catalogue = "\n".join(f"- {entry_id}" for entry_id in entry_ids)
        data, response = self.ask(
            self.SYSTEM,
            f"""<task>astromyth_synthesis</task>
Read this text against the curated entries listed below.

<text>
{ctx.excerpt(8000)}
</text>

Curated entry ids (sky-object:tradition):
{catalogue}

Reply with JSON:
{
                _json(
                    {
                        "text_notes": [
                            {"sky_object": "", "statement": "", "claim_type": "textual_analysis"}
                        ],
                        "hypotheses": [
                            {
                                "statement": "",
                                "entry_ids": [""],
                                "reasoning": "",
                                "confidence": 0.0,
                            }
                        ],
                        "reasoning": "",
                    }
                )
            }""",
        )
        result.provider, result.model = response.provider, response.model
        if self.unavailable(data):
            declined = self.offline_result(data, "")
            declined.reasoning_summary = (
                "Reading what the text itself says about these objects needs a language "
                "model, and this analysis ran without one. The curated entries and any "
                "computed risings in this section are complete without it."
            )
            return declined

        known = set(entry_ids)
        slugs = {entry_id.split(":")[0] for entry_id in entry_ids}
        for item in (data.get("text_notes") or [])[:12]:
            statement = str(item.get("statement") or "").strip()
            slug = item.get("sky_object")
            if not statement or slug not in slugs:
                continue
            result.claims.append(
                self.make_claim(
                    section=Section.SKY_MYTHS,
                    claim_type=_claim_type(item.get("claim_type"), ClaimType.TEXTUAL_ANALYSIS),
                    statement=statement,
                    confidence=0.6,
                    confidence_basis="An observation about the text, by a language model.",
                    payload={"sky_object": slug, "kind": "text_note"},
                )
            )

        dropped = 0
        kept = 0
        for item in data.get("hypotheses") or []:
            ids = [i for i in (item.get("entry_ids") or []) if i in known]
            statement = str(item.get("statement") or "").strip()
            if not ids or not statement:
                # A hypothesis that rests on nothing in the grid is exactly what this mode
                # must not publish: the point of tying it to entry ids is that a reader
                # can open the entry and judge the link.
                dropped += 1
                continue
            if kept == MAX_HYPOTHESES:
                dropped += 1
                continue
            kept += 1
            result.claims.append(
                self.make_claim(
                    section=Section.SKY_MYTHS,
                    claim_type=_claim_type(item.get("claim_type"), ClaimType.AI_HYPOTHESIS),
                    statement=statement,
                    reasoning=str(item.get("reasoning") or "") or None,
                    confidence=_number(item.get("confidence"), 0.3),
                    confidence_basis=(
                        "A model's conjecture linking the text to a tradition, capped by "
                        f"policy at {settings.AI_HYPOTHESIS_CONFIDENCE_CAP:.0%}."
                    ),
                    payload={
                        "kind": "hypothesis",
                        "entry_ids": ids,
                        "sky_object": ids[0].split(":")[0],
                    },
                )
            )

        result.data = {"dropped_hypotheses": dropped}
        result.reasoning_summary = (
            f"Read the text against {len(entry_ids)} curated entries. "
            + (str(data.get("reasoning")).strip() + " " if data.get("reasoning") else "")
            + f"Kept {kept} hypothesis(es) tied to grid entries"
            + (
                f"; dropped {dropped} that cited no listed entry or exceeded five."
                if dropped
                else "."
            )
        )
        return result


_TAKES_THE = frozenset({"pleiades", "big-dipper", "milky-way"})


def _the(obj: dict) -> str:
    """'the Pleiades', but 'Orion': the labels are display titles, not noun phrases."""
    return f"the {obj['label']}" if obj["slug"] in _TAKES_THE else obj["label"]


def _json(shape: dict) -> str:
    import json

    return json.dumps(shape, indent=2, ensure_ascii=False)


def _claim_type(value: Any, default: ClaimType) -> ClaimType:
    """The model's own label when it is a real type, else the default.

    Taken at its word on purpose, so the contract sees what the model claimed: an
    evidence type from this agent is downgraded visibly by ``coerce_claim`` rather than
    silently relabelled here, where the record of the attempt would be lost.
    """
    try:
        return ClaimType(value)
    except ValueError:
        return default


def _number(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


__all__ = [
    "AstromythologyAgent",
    "AstromythSynthesisAgent",
    "TERM_TO_SKY_OBJECT",
    "NO_ERA_REASON",
    "detected_objects",
    "era_years",
]
