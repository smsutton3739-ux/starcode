"""The astromythology data: the closed bibliography, the copy rules and the export.

Specification: Part 2.4 of ``docs/prompts/astromythology-prompt.md``. Most of these are
honesty checks rather than correctness checks, because the failure they guard against is
the one this product exists to prevent: a statement reaching a reader with more authority
than its source gives it (an uncited identification, an unchecked summary marked as
checked, a quotation from a copyrighted translation, an invented link).
"""

from __future__ import annotations

import importlib.util
import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from app.astronomy.stars import BRIGHT_STARS
from app.knowledge import astromyth
from app.knowledge.corpus import HISTORICAL_SOURCES

BACKEND = Path(__file__).resolve().parents[1]
EXPORT_SCRIPT = BACKEND / "scripts" / "export_astromyth.py"

ATTESTED = [e for e in astromyth.ENTRIES if e["status"] == "attested"]
URL = re.compile(r"https?://\S+")
EM_DASH = "—"


def _strings(value: Any) -> Iterator[str]:
    """Every string anywhere in a nested structure of dicts and lists."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list | tuple):
        for item in value:
            yield from _strings(item)


ALL_DATA = [
    astromyth.BIBLIOGRAPHY,
    astromyth.TRADITIONS,
    astromyth.SKY_OBJECTS,
    astromyth.ENTRIES,
    astromyth.ECLIPTIC_BELTS,
    astromyth.REVIEWED_NOTE,
    astromyth.MEMBER_STARS_BASIS,
]


def _load_export():
    spec = importlib.util.spec_from_file_location("export_astromyth", EXPORT_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------------------
# The grid
# --------------------------------------------------------------------------------------


def test_every_object_has_one_cell_per_tradition():
    cells = [(e["sky_object"], e["tradition"]) for e in astromyth.ENTRIES]
    assert len(cells) == len(set(cells)), "duplicate (object, tradition) cell"
    expected = {(o, t) for o in astromyth.SKY_OBJECT_SLUGS for t in astromyth.TRADITION_KEYS}
    assert set(cells) == expected
    assert len(cells) == 8 * 6


def test_none_attested_cells_say_why():
    for e in astromyth.ENTRIES:
        if e["status"] == "none_attested":
            assert e["note"].strip(), e["id"]
            # An empty cell must not smuggle in a name or a story.
            assert "identification" not in e and "accounts" not in e, e["id"]
        else:
            assert e["status"] == "attested", e["id"]


def test_lookups():
    assert astromyth.entry("pleiades", "babylonian")["native_name"] == "MUL.MUL"
    assert astromyth.entry("pleiades", "egyptian")["status"] == "none_attested"
    assert astromyth.entry("pleiades", "atlantis") is None
    assert [e["tradition"] for e in astromyth.entries_for("sirius")] == list(
        astromyth.TRADITION_KEYS
    )


# --------------------------------------------------------------------------------------
# Citations: a closed list
# --------------------------------------------------------------------------------------


def test_corpus_source_keys_exist_in_the_seed_corpus():
    slugs = {s["slug"] for s in HISTORICAL_SOURCES}
    missing = set(astromyth.CORPUS_SOURCE_KEYS) - slugs
    assert not missing, f"cited corpus slugs not in knowledge/corpus.py: {missing}"


def test_every_citation_key_resolves():
    known = set(astromyth.BIBLIOGRAPHY) | set(astromyth.CORPUS_SOURCE_KEYS)
    used: set[str] = set()
    for e in astromyth.ENTRIES:
        used |= astromyth.citation_keys(e)
    for belt in astromyth.ECLIPTIC_BELTS.values():
        used |= set(belt["citations"])
    unknown = used - known
    assert not unknown, f"citation keys outside the closed bibliography: {unknown}"


def test_every_attested_cell_is_cited():
    for e in ATTESTED:
        assert e["identification"]["citations"], f"{e['id']}: uncited identification"
        assert e["accounts"], f"{e['id']}: no account"
        for account in e["accounts"]:
            assert account["citations"], f"{e['id']}: uncited account"


def test_confidence_is_one_of_three_values():
    for e in ATTESTED:
        assert e["identification"]["confidence"] in {"secure", "probable", "disputed"}, e["id"]


def test_quotes_come_only_from_public_domain_sources():
    quoted = [e for e in ATTESTED if e.get("quote")]
    assert quoted, "expected at least the Hesiod quotation"
    for e in quoted:
        source = astromyth.BIBLIOGRAPHY.get(e["quote"]["source"])
        assert source is not None, f"{e['id']}: quote from an unknown source"
        assert source["public_domain"] is True, f"{e['id']}: quote from a copyrighted work"
        assert e["quote"]["locator"].strip(), f"{e['id']}: quote with no locator"


def test_no_url_outside_the_bibliography():
    allowed = {b["url"] for b in astromyth.BIBLIOGRAPHY.values() if b["url"]}
    for url in allowed:
        assert URL.fullmatch(url), url
    for text in _strings([d for d in ALL_DATA if d is not astromyth.BIBLIOGRAPHY]):
        assert not URL.search(text), f"URL outside the bibliography: {text!r}"
    for key, record in astromyth.BIBLIOGRAPHY.items():
        for field, value in record.items():
            if field != "url" and isinstance(value, str):
                assert not URL.search(value), f"{key}.{field} carries a URL: {value!r}"


# --------------------------------------------------------------------------------------
# Review status: only a person sets it
# --------------------------------------------------------------------------------------


def test_nothing_is_marked_reviewed():
    for e in astromyth.ENTRIES:
        assert e["reviewed"] is False, e["id"]
    for key, belt in astromyth.ECLIPTIC_BELTS.items():
        assert belt["reviewed"] is False, key
        assert belt["review_note"].strip(), key


# --------------------------------------------------------------------------------------
# Copy rules
# --------------------------------------------------------------------------------------


def test_summaries_are_short():
    for e in ATTESTED:
        for account in e["accounts"]:
            words = len(account["summary"].split())
            assert words <= 120, f"{e['id']}: summary is {words} words"


def test_no_em_dash_in_any_string():
    for text in _strings(ALL_DATA):
        assert EM_DASH not in text, f"em dash in {text!r}"


@pytest.mark.parametrize("word", ["delve", "tapestry"])
def test_banned_words(word):
    for text in _strings(ALL_DATA):
        assert word not in text.lower(), f"{word!r} in {text!r}"


# --------------------------------------------------------------------------------------
# Stars and places
# --------------------------------------------------------------------------------------


def test_every_referenced_star_is_in_the_catalogue():
    def check(hr: int, where: str) -> None:
        assert hr in BRIGHT_STARS, f"{where}: HR {hr} is not in BRIGHT_STARS"

    for e in ATTESTED:
        for a, b in e["figure_lines"]:
            check(a, e["id"])
            check(b, e["id"])
        for hr in e["identification"]["stars"] + e["highlight_stars"]:
            check(hr, e["id"])
        if e["figure_lines"]:
            assert e["figure_basis"], f"{e['id']}: lines with no stated basis"
    for o in astromyth.SKY_OBJECTS:
        for hr in o["member_stars"]:
            check(hr, o["slug"])
        if o["reference_star"] is not None:
            check(o["reference_star"], o["slug"])
    for key, belt in astromyth.ECLIPTIC_BELTS.items():
        for member in belt["members"]:
            for hr in member["stars"]:
                check(hr, f"{key}/{member['name']}")


def test_belt_sizes():
    assert len(astromyth.ECLIPTIC_BELTS["vedic"]["members"]) == 28
    assert len(astromyth.ECLIPTIC_BELTS["chinese"]["members"]) == 28


def test_homes_and_epochs_are_in_range():
    for t in astromyth.TRADITIONS:
        home = t["home"]
        assert -90 <= home["latitude"] <= 90, t["key"]
        assert -180 <= home["longitude"] <= 180, t["key"]
        # The heliacal endpoint and the export both refuse polar latitudes.
        assert abs(home["latitude"]) <= 66, t["key"]
        assert -3000 <= t["reference_epoch"] <= 2000, t["key"]
        if t["reference_epoch_range"] is not None:
            lo, hi = t["reference_epoch_range"]
            assert lo <= t["reference_epoch"] <= hi, t["key"]
        assert t["epoch_contested"] is (t["reference_epoch_range"] is not None), t["key"]


# --------------------------------------------------------------------------------------
# The export
# --------------------------------------------------------------------------------------


def test_committed_export_matches_the_data():
    """The committed JSON carries exactly the current curated data.

    Rebuilding every sky frame takes about 25 seconds, so this compares the curated part
    and two frames. CI's ``export_astromyth.py --check`` step compares the whole file
    byte for byte.
    """
    export = _load_export()
    committed = json.loads(export.OUTPUT.read_text(encoding="utf-8"))
    fresh = json.loads(export.render(_without_frames(export)))
    for key, value in fresh.items():
        assert committed[key] == value, f"{key} is stale: run scripts/export_astromyth.py"

    hrs = export._figure_star_hrs()
    by_year = {f["year"]: f for f in committed["frames"]}
    assert sorted(by_year) == export.FRAME_YEARS
    for year in (-2249, 1000):
        rebuilt = json.loads(json.dumps(export._frame(year, hrs), sort_keys=True))
        assert by_year[year] == rebuilt, f"frame {year} is stale"


def _without_frames(export) -> dict:
    original = export._frame
    export._frame = lambda year, hrs: None
    try:
        data = export.build()
    finally:
        export._frame = original
    data.pop("frames")
    return data


def test_export_frames_agree_with_the_engine():
    """Spot values from the plan's preview table (Part 1's verified numbers)."""
    committed = json.loads(_load_export().OUTPUT.read_text(encoding="utf-8"))
    by_year = {f["year"]: f for f in committed["frames"]}
    assert by_year[2000]["pole_star"]["name"] == "Polaris"
    assert by_year[-2999]["pole_star"]["name"] == "Thuban"
    sirius = by_year[250]["objects"]["sirius"]["places"]["egyptian"]["heliacal"]
    assert sirius["blocker"] is None
    # A star with no sourced arcus visionis gets the engine's blocker, never a date.
    pleiades = by_year[250]["objects"]["pleiades"]["places"]["egyptian"]["heliacal"]
    assert pleiades["first_visibility"] is None
    assert pleiades["blocker"]


def test_frames_fall_on_round_bce_and_ce_years():
    from app.knowledge.astromyth import historical_to_astronomical as h

    years = _load_export().FRAME_YEARS
    assert years[0] == h(-3000) and years[-1] == 2000
    # Every frame is a round 250 years in BCE/CE terms, so its label reads "2750 BCE".
    labels = [1 - y if y <= 0 else y for y in years]
    assert all(label % 250 == 0 or label == 1 for label in labels)


def test_reference_year_converts_out_of_bce():
    """The plan's reference epochs are BCE dates; the engine counts a year 0."""
    babylon = astromyth.tradition("babylonian")
    assert babylon["reference_epoch"] == -1000
    assert astromyth.reference_year(babylon) == -999
    assert astromyth.reference_year(astromyth.tradition("maya")) == 700
    with pytest.raises(ValueError):
        astromyth.historical_to_astronomical(0)


def test_reference_sky_is_computed_at_each_reference_epoch():
    committed = json.loads(_load_export().OUTPUT.read_text(encoding="utf-8"))
    for t in astromyth.TRADITIONS:
        sky = committed["reference_sky"][t["key"]]
        assert sky["year"] == astromyth.reference_year(t)
        assert set(sky["objects"]) == {
            o["slug"] for o in astromyth.SKY_OBJECTS if o["reference_star"] is not None
        }
