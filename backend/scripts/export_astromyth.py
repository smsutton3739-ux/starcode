"""Export the astromythology data and precomputed sky frames for the static frontend.

Usage (from ``backend/``)::

    python scripts/export_astromyth.py           # write frontend/data/astromyth.json
    python scripts/export_astromyth.py --check   # exit 1 if the committed file is stale

Why precompute: the Sky Myths pages are generated at build time (decision D4), so the
API's cold start on a sleeping free-tier host never touches them, and a crawler gets the
full page. Every number in the file comes from the astronomy engine; every word comes
from ``app/knowledge/astromyth.py``. The file is deterministic (no timestamps, fixed
rounding, sorted keys) so ``--check`` can compare it byte for byte, and CI does.

Frames are every 250 years from 3000 BCE to 2000 CE (round BCE/CE years, see
``FRAME_YEARS``). Each holds, for that year: the mean RA/Dec of date of every star the figures use, each object's reference-star
declination, whether that star is circumpolar or never rises at each tradition's home,
its heliacal events there (or ``null`` and the engine's blocker), the pole star, the
north galactic pole of date for drawing the Milky Way, and Venus' elongation through one
synodic cycle. ``reference_sky`` holds the same per-object facts for each tradition's
own reference epoch, at its home.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.astronomy.coordinates import (  # noqa: E402
    STAR_RISING_ALTITUDE,
    body_equatorial_of_date,
    precess_from_j2000,
    rising_hour_angle,
    star_equatorial_of_date,
)
from app.astronomy.service import ENGINE_NAME  # noqa: E402
from app.astronomy.stars import BRIGHT_STARS, BSC5_REFERENCE  # noqa: E402
from app.astronomy.timescales import angular_separation  # noqa: E402
from app.astronomy.visibility import heliacal_rising, heliacal_setting, pole_star  # noqa: E402
from app.calendars.core import gregorian_to_rd, jd_from_rd, julian_to_rd  # noqa: E402
from app.knowledge import astromyth  # noqa: E402
from app.knowledge.corpus import HISTORICAL_SOURCES  # noqa: E402

OUTPUT = BACKEND.parent / "frontend" / "data" / "astromyth.json"
# Round BCE and CE years, in astronomical numbering: 3000 BCE (-2999) ... 250 BCE (-249),
# 1 CE, 250 CE ... 2000 CE. Labelled frames read "Sky in 2750 BCE", not "2751 BCE",
# and the slider's ticks (2800 BCE, 2350, 1000, 1 CE, 2000) fall on years a reader
# recognises. The step from 250 BCE to 1 CE is 250 years because there is no year 0.
FRAME_YEARS = [y + 1 for y in range(-3000, 0, 250)] + [1] + list(range(250, 2001, 250))
VENUS_SYNODIC_DAYS = 584
VENUS_STEP_DAYS = 8


def _r(value: float, places: int = 3) -> float:
    return round(value, places)


def _figure_star_hrs() -> list[int]:
    hrs: set[int] = set()
    for obj in astromyth.SKY_OBJECTS:
        hrs.update(obj["member_stars"])
    for entry in astromyth.ENTRIES:
        if entry["status"] != "attested":
            continue
        hrs.update(entry["identification"]["stars"])
        hrs.update(entry["highlight_stars"])
        for a, b in entry["figure_lines"]:
            hrs.update((a, b))
    return sorted(hrs)


def _date(block: dict | None) -> dict | None:
    if not block:
        return None
    return {
        "julian": block["julian"]["iso"],
        "gregorian": block["gregorian"]["iso"],
        "sun_depression_deg": block["sun_depression_deg"],
    }


def _heliacal(star_key: str, year: int, lat: float, lon: float) -> dict:
    rising = heliacal_rising(star_key, year, lat, lon)
    setting = heliacal_setting(star_key, year, lat, lon)
    first = rising.get("first_visibility")
    last = setting.get("last_visibility")
    return {
        "rises_with_sun": _date(rising.get("rises_with_sun")),
        "first_visibility": (
            {k: _date(first[k]) for k in ("earliest", "nominal", "latest")} if first else None
        ),
        "last_visibility": (
            {k: _date(last[k]) for k in ("earliest", "nominal", "latest")} if last else None
        ),
        "sets_with_sun": _date(setting.get("sets_with_sun")),
        "blocker": rising.get("blocker"),
        "arcus_visionis": (
            {
                "low_deg": rising["arcus_visionis"]["low_deg"],
                "high_deg": rising["arcus_visionis"]["high_deg"],
                "source_keys": rising["arcus_visionis"]["source_keys"],
            }
            if rising.get("arcus_visionis")
            else None
        ),
    }


def _venus_cycle(year: int) -> list[dict]:
    """Signed elongation of Venus from the Sun, east (evening sky) positive."""
    # The year starts on 1 January Julian before 1582, Gregorian after, as elsewhere.
    start = jd_from_rd(julian_to_rd(year, 1, 1) if year < 1582 else gregorian_to_rd(year, 1, 1))
    samples = []
    for day in range(0, VENUS_SYNODIC_DAYS + 1, VENUS_STEP_DAYS):
        jd = start + day
        sun_ra, sun_dec = body_equatorial_of_date("Sun", jd)
        ven_ra, ven_dec = body_equatorial_of_date("Venus", jd)
        separation = angular_separation(sun_ra, sun_dec, ven_ra, ven_dec)
        east = ((ven_ra - sun_ra + 540.0) % 360.0) - 180.0 > 0
        samples.append({"day": day, "elongation_deg": _r(separation if east else -separation, 1)})
    return samples


def _at_home(hr: int, year: int, tradition: dict) -> dict:
    """Whether a star rises at a tradition's home in a year, and its heliacal events."""
    star = BRIGHT_STARS[hr]
    _, dec = star_equatorial_of_date(star, year)
    home = tradition["home"]
    rs = rising_hour_angle(dec, home["latitude"], STAR_RISING_ALTITUDE)
    return {
        "circumpolar": rs.always_above,
        "never_rises": rs.always_below,
        "heliacal": _heliacal(star.key, year, home["latitude"], home["longitude"]),
    }


def _reference_sky(tradition: dict) -> dict:
    """Each object's sky at one tradition's home, in that tradition's reference year.

    The tab panels' Calculation box is headed "{home}, {reference epoch}", and only one
    reference epoch (Babylon's 1000 BCE) falls on a 250-year frame, so these are
    computed separately rather than read from the nearest frame.
    """
    year = astromyth.reference_year(tradition)
    objects = {}
    for obj in astromyth.SKY_OBJECTS:
        ref = obj["reference_star"]
        if ref is None:
            continue
        _, dec = star_equatorial_of_date(BRIGHT_STARS[ref], year)
        objects[obj["slug"]] = {
            "reference_star": ref,
            "reference_dec_deg": _r(dec, 2),
            **_at_home(ref, year, tradition),
        }
    return {"year": year, "objects": objects, "venus_cycle": _venus_cycle(year)}


def _frame(year: int, hrs: list[int]) -> dict:
    stars = {}
    for hr in hrs:
        ra, dec = star_equatorial_of_date(BRIGHT_STARS[hr], year)
        stars[str(hr)] = [_r(ra), _r(dec)]

    objects = {}
    for obj in astromyth.SKY_OBJECTS:
        ref = obj["reference_star"]
        if ref is None:
            continue
        _, dec = star_equatorial_of_date(BRIGHT_STARS[ref], year)
        objects[obj["slug"]] = {
            "reference_star": ref,
            "reference_dec_deg": _r(dec, 2),
            "places": {t["key"]: _at_home(ref, year, t) for t in astromyth.TRADITIONS},
        }

    pole = pole_star(year)
    ngp_ra, ngp_dec = precess_from_j2000(
        astromyth.NORTH_GALACTIC_POLE_J2000["ra_deg"],
        astromyth.NORTH_GALACTIC_POLE_J2000["dec_deg"],
        year,
    )
    return {
        "year": year,
        "stars": stars,
        "objects": objects,
        "pole_star": pole["pole_star"],
        "nearest_to_pole": pole["nearest_star"],
        "north_galactic_pole": {"ra_deg": _r(ngp_ra), "dec_deg": _r(ngp_dec)},
        "venus_cycle": _venus_cycle(year),
    }


def build() -> dict:
    hrs = _figure_star_hrs()
    corpus = {s["slug"]: s for s in HISTORICAL_SOURCES}
    return {
        "schema_version": 1,
        "engine": ENGINE_NAME,
        "notes": {
            "reviewed": astromyth.REVIEWED_NOTE,
            "stars": f"Star positions from {BSC5_REFERENCE}, J2000, moved by proper motion "
            "and precessed (Vondrák et al. 2011) for each frame.",
            "calendar": "Heliacal dates are given in the Julian and Gregorian calendars.",
            "member_stars_basis": astromyth.MEMBER_STARS_BASIS,
        },
        # Catalogue stars that stand for something that is not a star, so the chart can
        # draw them differently (the Orion Nebula as a haze, not a point).
        "markers": {"orion_nebula": astromyth.M42_MARKER},
        "bibliography": astromyth.BIBLIOGRAPHY,
        "corpus_sources": {
            key: {
                "citation_text": corpus[key]["title"],
                "canonical_citation": corpus[key].get("canonical_citation"),
            }
            for key in astromyth.CORPUS_SOURCE_KEYS
        },
        "traditions": [
            {**t, "reference_year": astromyth.reference_year(t)} for t in astromyth.TRADITIONS
        ],
        "reference_sky": {t["key"]: _reference_sky(t) for t in astromyth.TRADITIONS},
        "objects": astromyth.SKY_OBJECTS,
        "entries": astromyth.ENTRIES,
        "ecliptic_belts": astromyth.ECLIPTIC_BELTS,
        "catalogue": {
            str(hr): {
                "name": BRIGHT_STARS[hr].name,
                "designation": BRIGHT_STARS[hr].bayer,
                "vmag": BRIGHT_STARS[hr].vmag,
                "ra_j2000_deg": _r(BRIGHT_STARS[hr].ra_j2000_deg, 4),
                "dec_j2000_deg": _r(BRIGHT_STARS[hr].dec_j2000_deg, 4),
            }
            for hr in hrs
        },
        "frames": [_frame(year, hrs) for year in FRAME_YEARS],
    }


def render(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the file is stale")
    args = parser.parse_args()

    text = render(build())
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != text:
            print(
                f"{OUTPUT} is stale. Run `python scripts/export_astromyth.py` from backend/ "
                "and commit the result.",
                file=sys.stderr,
            )
            return 1
        print(f"{OUTPUT} is up to date.")
        return 0

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"Wrote {OUTPUT} ({len(text) // 1024} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
