"""Birth Sky: the real sky on one date, read through six traditions.

Each panel is computed for its tradition's home city (Babylon, Athens, Memphis,
Kurukshetra, Chang'an, Tikal), not for wherever the visitor was born. That is the
point of the feature: what a sky-watcher *there* would have seen on this date, under
the names they gave those stars. The date itself is modern (1000 to 3000 CE), so the
sky is the real one for that date. Nothing here claims an ancient observer saw it.

Every sentence is one of two kinds, and carries its type:

- ``astronomical_calculation``: arithmetic from the pure engines, naming the engine.
- ``traditional_interpretation``: one story sentence from the curated Part 2 data,
  with its citations, and ``reviewed=False`` because nothing there has been checked.

Privacy is part of the design, not an afterthought. A birth date is personal data and
this service has no reason to keep it: nothing is written to the database, no audit
record is made, and the caller (the router) never logs the body. No language model is
called anywhere in this module.

Visibility follows the same rule as the rest of the astronomy engine: a first dawn
appearance needs an arcus visionis from a published source. Sirius has one; the
Pleiades and Venus do not, so their dawn appearances are reported as gaps, never
estimated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date as Date
from typing import Any

from app.astronomy import catalogs
from app.astronomy.coordinates import (
    SIDEREAL_RATE,
    body_equatorial_of_date,
    equatorial_to_ecliptic,
    horizontal,
    julian_epoch,
    local_sidereal_time,
    obliquity_of_date,
    rising_hour_angle,
    star_equatorial_of_date,
)
from app.astronomy.ephemeris import (
    ZODIAC_SIGNS,
    body_position,
    moon_illuminated_fraction,
    moon_phase_name,
)
from app.astronomy.service import ENGINE_NAME
from app.astronomy.stars import BRIGHT_STARS
from app.astronomy.timescales import normalize_degrees, normalize_degrees_signed, ut_to_tt
from app.astronomy.visibility import heliacal_rising
from app.calendars.core import (
    EGYPTIAN_MONTH_NAMES,
    chinese_sexagenary_day,
    chinese_sexagenary_year,
    gregorian_to_rd,
    jd_from_rd,
    jdn_from_rd,
    rd_to_egyptian,
    rd_to_gregorian,
    rd_to_julian,
    rd_to_mayan_haab,
    rd_to_mayan_long_count,
    rd_to_mayan_tzolkin,
)
from app.knowledge import astromyth
from app.knowledge.corpus import HISTORICAL_SOURCES

CALCULATION = "astronomical_calculation"
STORY = "traditional_interpretation"

#: Earliest and latest birth years accepted. The engine is good far beyond this; the
#: bounds keep the feature about birthdays, and keep the Gregorian input unambiguous.
MIN_YEAR = 1000
MAX_YEAR = 3000

#: Beyond this many degrees of ecliptic longitude from the nearest identified
#: path-of-the-Moon constellation, a body is said to be *between* two of them rather
#: than "near" one. Six of MUL.APIN's eighteen have no identifying star in our data, and
#: without this a body in Capricornus would be reported as "near the Scorpion".
BABYLONIAN_NEAR_DEGREES = 15.0

#: Sun altitudes for twilight (the standard civil and nautical definitions).
CIVIL_TWILIGHT = -6.0
NAUTICAL_TWILIGHT = -12.0

#: Geometric altitude of a star's centre at apparent rising (refraction 34').
STAR_HORIZON = -0.5667

NAKED_EYE_PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")

#: The first Gregorian date: before it the engine reads years in the Julian calendar,
#: the convention of historical chronology.
GREGORIAN_REFORM_RD = gregorian_to_rd(1582, 10, 15)

MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

#: Which sky object a story is drawn from when the computed sky touches none: the
#: object each panel's calculations are mainly about.
_DEFAULT_STORY_OBJECTS: dict[str, tuple[str, ...]] = {
    "babylonian": ("pleiades", "venus"),
    "greco_roman": ("pleiades", "sirius"),
    "egyptian": ("sirius", "orion"),
    "vedic": ("pleiades", "taurus-hyades"),
    "chinese": ("milky-way", "orion"),
    "maya": ("venus", "pleiades"),
}


class BirthSkyError(ValueError):
    pass


# ======================================================================================
# The moment
# ======================================================================================


@dataclass(frozen=True, slots=True)
class Moment:
    """When the sky is read: one instant, or the start and end of a local day."""

    rd: int
    """The local civil date, proleptic Gregorian, as a Rata Die number."""
    instants: tuple[float, ...]
    """UT Julian Dates: one when a time was given, else the local day's start and end."""
    time_given: bool
    heading: str

    @property
    def first(self) -> float:
        return self.instants[0]

    @property
    def middle(self) -> float:
        return sum(self.instants) / len(self.instants)


def _offset_label(minutes: int) -> str:
    if minutes == 0:
        return "UT"
    sign = "+" if minutes > 0 else "−"
    hours, mins = divmod(abs(minutes), 60)
    return f"UTC{sign}{hours:02d}:{mins:02d}"


def build_moment(day: Date, local_time: str | None, utc_offset_minutes: int) -> Moment:
    if not MIN_YEAR <= day.year <= MAX_YEAR:
        raise BirthSkyError(f"Choose a date between the years {MIN_YEAR} and {MAX_YEAR} CE.")
    if not -14 * 60 <= utc_offset_minutes <= 14 * 60:
        raise BirthSkyError("The time zone offset must be between UTC−14:00 and UTC+14:00.")
    rd = gregorian_to_rd(day.year, day.month, day.day)
    midnight_ut = jd_from_rd(rd, 0.0) - utc_offset_minutes / 1440.0
    date_text = f"{day.day} {MONTHS[day.month - 1]} {day.year}"
    if local_time is None:
        # 23:59 rather than 24:00 so both instants fall on the date as entered.
        instants = (midnight_ut, midnight_ut + 1439 / 1440.0)
        return Moment(rd, instants, False, date_text)
    try:
        hours, minutes = (int(part) for part in local_time.split(":"))
    except ValueError as exc:
        raise BirthSkyError("Give the time as HH:MM, for example 14:30.") from exc
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise BirthSkyError("Give the time as HH:MM, for example 14:30.")
    instant = midnight_ut + (hours * 60 + minutes) / 1440.0
    heading = f"{date_text}, {hours:02d}:{minutes:02d} {_offset_label(utc_offset_minutes)}"
    return Moment(rd, (instant,), True, heading)


# ======================================================================================
# Positions, all in the frame of date
# ======================================================================================


def _epoch(jd_ut: float) -> float:
    return julian_epoch(ut_to_tt(jd_ut))


def body_radec(body: str, jd_ut: float) -> tuple[float, float]:
    return body_equatorial_of_date(body, jd_ut)


def body_longitude(body: str, jd_ut: float) -> float:
    """Ecliptic longitude of date, through the equatorial frame of date.

    The planetary model works in the J2000 ecliptic while the Sun and Moon series work
    of date. Going through ``body_equatorial_of_date`` puts every body, and every star
    below, in one frame, so a junction-star comparison compares like with like.
    """
    ra, dec = body_radec(body, jd_ut)
    return equatorial_to_ecliptic(ra, dec, obliquity_of_date(_epoch(jd_ut)))[0]


def star_radec(hr: int, jd_ut: float) -> tuple[float, float]:
    return star_equatorial_of_date(BRIGHT_STARS[hr], _epoch(jd_ut))


def star_longitude(hr: int, jd_ut: float) -> float:
    ra, dec = star_radec(hr, jd_ut)
    return equatorial_to_ecliptic(ra, dec, obliquity_of_date(_epoch(jd_ut)))[0]


def _circular_mean(angles: list[float]) -> float:
    x = sum(math.cos(math.radians(a)) for a in angles)
    y = sum(math.sin(math.radians(a)) for a in angles)
    return normalize_degrees(math.degrees(math.atan2(y, x)))


def _distance(a: float, b: float) -> float:
    return abs(normalize_degrees_signed(a - b))


def _star_label(hr: int) -> str:
    star = BRIGHT_STARS[hr]
    if star.name and star.name != star.bayer:
        return f"{star.bayer} ({star.name})"
    return star.bayer


# ======================================================================================
# Placing a body in each tradition's belt
# ======================================================================================


@dataclass(frozen=True, slots=True)
class Placement:
    text: str
    """Where the body is, as a phrase: "near MUL.MUL, the Stars"."""
    key: str
    """Identity of the place, so two instants can be compared."""
    stars: tuple[int, ...]
    detail: str | None = None


def _belt(key: str) -> dict[str, Any]:
    return astromyth.ECLIPTIC_BELTS[key]


def babylonian_place(longitude: float, jd_ut: float) -> Placement:
    members = [m for m in _belt("babylonian")["members"] if m["stars"]]
    located = [
        (m, _circular_mean([star_longitude(hr, jd_ut) for hr in m["stars"]])) for m in members
    ]
    nearest, at = min(located, key=lambda item: _distance(longitude, item[1]))
    if _distance(longitude, at) <= BABYLONIAN_NEAR_DEGREES:
        return Placement(
            text=f"near {nearest['name']}, {nearest['meaning']}",
            key=nearest["name"],
            stars=tuple(nearest["stars"]),
        )
    # In a stretch whose constellations have no identifying star: name the neighbours.
    behind = min(located, key=lambda item: (longitude - item[1]) % 360.0)
    ahead = min(located, key=lambda item: (item[1] - longitude) % 360.0)
    return Placement(
        text=(
            f"between {behind[0]['name']} ({behind[0]['meaning']}) and "
            f"{ahead[0]['name']} ({ahead[0]['meaning']})"
        ),
        key=f"{behind[0]['name']}|{ahead[0]['name']}",
        stars=(),
        detail="gap",
    )


def naksatra_place(longitude: float, jd_ut: float) -> Placement:
    members = _belt("vedic")["members"]
    best = min(members, key=lambda m: _distance(longitude, star_longitude(m["stars"][0], jd_ut)))
    hr = best["stars"][0]
    gap = _distance(longitude, star_longitude(hr, jd_ut))
    return Placement(
        text=f"{best['name']} ({best['meaning']})",
        key=best["name"],
        stars=(hr,),
        detail=f"{gap:.1f}° from its junction star {_star_label(hr)}",
    )


def lodge_place(ra: float, jd_ut: float) -> Placement:
    """The lodge whose determinative star the body has most recently passed in RA."""
    members = _belt("chinese")["members"]
    starts = [(m, star_radec(m["stars"][0], jd_ut)[0]) for m in members]
    best = min(starts, key=lambda item: (ra - item[1]) % 360.0)[0]
    return Placement(
        text=f"{best['name']} ({best['meaning']})",
        key=best["name"],
        stars=(best["stars"][0],),
    )


def _placed(placer, values: list[tuple[float, float]]) -> list[Placement]:
    """Place each (coordinate, instant) pair, collapsing repeats."""
    out: list[Placement] = []
    for value, jd in values:
        place = placer(value, jd)
        if not out or out[-1].key != place.key:
            out.append(place)
    return out


# ======================================================================================
# Sky objects, stories and citations
# ======================================================================================


def _object_for_stars(stars: tuple[int, ...]) -> str | None:
    """The sky-myth page whose figure contains one of these stars, if any."""
    for star in stars:
        for obj in astromyth.SKY_OBJECTS:
            if star in obj["member_stars"]:
                return obj["slug"]
    return None


def _link(slug: str) -> dict[str, str]:
    obj = astromyth.sky_object(slug)
    assert obj is not None
    return {"slug": slug, "label": obj["label"]}


_CORPUS_TITLES = {s["slug"]: s["title"] for s in HISTORICAL_SOURCES}


def short_citation(key: str) -> str:
    book = astromyth.BIBLIOGRAPHY.get(key)
    if book is None:
        return _CORPUS_TITLES.get(key, key)
    author = book["citation_text"].split(", ")[0]
    return f"{author} {book['year']}" if book.get("year") else author


def _first_sentence(text: str) -> str:
    for index, char in enumerate(text):
        if char in ".!?" and (index + 1 == len(text) or text[index + 1] == " "):
            return text[: index + 1]
    return text


def story_item(tradition: str, touched: list[str]) -> dict[str, Any] | None:
    """One story sentence, from the first touched sky object with an attested account."""
    candidates = [*touched, *_DEFAULT_STORY_OBJECTS[tradition]]
    for slug in dict.fromkeys(candidates):
        record = astromyth.entry(slug, tradition)
        if not record or record["status"] != "attested" or not record["accounts"]:
            continue
        account = record["accounts"][0]
        keys = list(dict.fromkeys(account["citations"]))
        return {
            "claim_type": STORY,
            "text": _first_sentence(account["summary"]),
            "native_name": record["native_name"],
            "sky_object": _link(slug),
            "citations": keys,
            "citation_text": "; ".join(short_citation(k) for k in keys),
            "reviewed": record["reviewed"],
        }
    return None


def calc(text: str, *, links: list[str] | None = None, **extra: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "claim_type": CALCULATION,
        "text": text,
        "engine": ENGINE_NAME,
        "links": [_link(s) for s in dict.fromkeys(links or [])],
    }
    item.update(extra)
    return item


# ======================================================================================
# Dates and twilight
# ======================================================================================


def scan_year(rd: int) -> int:
    """The calendar year whose heliacal scan contains this date.

    The visibility engine reads years in the Julian calendar before 1582, so a birth
    date in, say, early January 1400 (Gregorian) can still belong to Julian 1399.
    """
    if rd < GREGORIAN_REFORM_RD:
        return rd_to_julian(rd)[0]
    return rd_to_gregorian(rd)[0]


def event_date_text(event: dict[str, Any]) -> str:
    """'4 August' (Gregorian from 1582) or '22 July (Julian)' before it."""
    if event["gregorian"]["year"] >= 1582 and event["julian_day_number"] >= jdn_from_rd(
        GREGORIAN_REFORM_RD
    ):
        g = event["gregorian"]
        return f"{g['day']} {MONTHS[g['month'] - 1]}"
    j = event["julian"]
    return f"{j['day']} {MONTHS[j['month'] - 1]} (Julian)"


def days_phrase(birth_rd: int, event_jdn: int, what: str) -> str:
    days = jdn_from_rd(birth_rd) - event_jdn
    if days == 0:
        return f"Your date is the day of {what}."
    unit = "day" if abs(days) == 1 else "days"
    side = "after" if days > 0 else "before"
    return f"Your date is {abs(days)} {unit} {side} {what}."


def sun_at_altitude(
    rd: int, lat: float, lon: float, altitude: float, morning: bool
) -> float | None:
    """UT of the Sun reaching ``altitude`` on the local civil day ``rd``."""
    t = jd_from_rd(rd, 0.0) - lon / 360.0 + (0.25 if morning else 0.75)
    for _ in range(5):
        ra, dec = body_radec("Sun", t)
        rs = rising_hour_angle(dec, lat, altitude)
        if rs.hour_angle is None:
            return None
        target = ra - rs.hour_angle if morning else ra + rs.hour_angle
        step = normalize_degrees_signed(target - local_sidereal_time(t, lon)) / SIDEREAL_RATE
        t += step
        if abs(step) < 1e-5:
            break
    return t


def star_rise_after(hr: int, start: float, lat: float, lon: float) -> float | None:
    """UT of the star's next rising after ``start``, or None if it never rises."""
    ra, dec = star_radec(hr, start)
    rs = rising_hour_angle(dec, lat, STAR_HORIZON)
    if rs.hour_angle is None:
        return None
    target = ra - rs.hour_angle
    wait = (target - local_sidereal_time(start, lon)) % 360.0
    return start + wait / SIDEREAL_RATE


def _altitude(hr: int, jd_ut: float, lat: float, lon: float) -> tuple[float, float]:
    ra, dec = star_radec(hr, jd_ut)
    return horizontal(ra, dec, jd_ut, lat, lon)


def _compass(azimuth: float) -> str:
    return ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"][
        int(((azimuth + 22.5) % 360) // 45)
    ]


def _hours(value: float) -> str:
    rounded = round(value * 2) / 2
    if rounded <= 0.5:
        return "half an hour"
    text = f"{rounded:g}"
    return f"{text} hour" if rounded == 1 else f"{text} hours"


# ======================================================================================
# The six panels
# ======================================================================================


def _moon_phrase(moment: Moment) -> str:
    jd_tt = ut_to_tt(moment.middle)
    phase = _PHASE_PHRASES[moon_phase_name(jd_tt)]
    lit = round(moon_illuminated_fraction(jd_tt) * 100)
    return f"The Moon is {phase}, {lit}% lit."


_PHASE_PHRASES = {
    "New Moon": "new",
    "Waxing Crescent": "a waxing crescent",
    "First Quarter": "at first quarter",
    "Waxing Gibbous": "waxing gibbous",
    "Full Moon": "full",
    "Waning Gibbous": "waning gibbous",
    "Last Quarter": "at last quarter",
    "Waning Crescent": "a waning crescent",
}


def _range_sentence(body: str, places: list[Placement], verb: str = "is") -> str:
    if len(places) == 1:
        return f"The {body} {verb} {places[0].text}."
    return f"The {body} moves during the day from {places[0].text} to {places[-1].text}."


def _reference_star(slug: str) -> int:
    obj = astromyth.sky_object(slug)
    assert obj is not None and obj["reference_star"] is not None
    return obj["reference_star"]


def _home(key: str) -> dict[str, Any]:
    record = astromyth.tradition(key)
    assert record is not None
    return record["home"]


def babylonian_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    items: list[dict] = []
    touched: list[str] = []
    moon = _placed(babylonian_place, [(body_longitude("Moon", jd), jd) for jd in moment.instants])
    sun = babylonian_place(body_longitude("Sun", moment.middle), moment.middle)
    for place in [*moon, sun]:
        if slug := _object_for_stars(place.stars):
            touched.append(slug)
    items.append(
        calc(
            f"{_range_sentence('Moon', moon)} {_moon_phrase(moment)} The Sun is {sun.text}.",
            links=touched,
            is_range=len(moon) > 1,
        )
    )
    planets = []
    gap = any(p.detail == "gap" for p in [*moon, sun])
    for name in NAKED_EYE_PLANETS:
        place = babylonian_place(body_longitude(name, moment.middle), moment.middle)
        gap = gap or place.detail == "gap"
        planets.append(f"{name} {place.text}")
    sentence = "Among the same constellations: " + "; ".join(planets) + "."
    sentence += (
        " Whether each planet could be seen that night is not judged here: it needs a "
        "published visibility value for each planet, and our sources give none."
    )
    items.append(calc(sentence, links=["venus"], citations=_belt("babylonian")["citations"]))
    if gap:
        items.append(
            calc(
                "Some of MUL.APIN's constellations along the Moon's path have no identifying "
                "star in our data yet, so a body in their part of the sky is placed between "
                "its identified neighbours.",
            )
        )
    return items, touched


def greco_roman_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    home = _home("greco_roman")
    items: list[dict] = []
    moon_lons = [body_longitude("Moon", jd) for jd in moment.instants]
    moon = list(dict.fromkeys(catalogs.ecliptic_constellation(lon) for lon in moon_lons))
    sun_lon = body_longitude("Sun", moment.middle)
    sun_const = catalogs.ecliptic_constellation(sun_lon)
    sun_sign = ZODIAC_SIGNS[int(sun_lon // 30)]
    moon_text = (
        f"The Moon is in the constellation {moon[0]}."
        if len(moon) == 1
        else f"The Moon moves during the day from {moon[0]} into {moon[-1]}."
    )
    items.append(
        calc(
            f"{moon_text} The Sun is in the constellation {sun_const}, which is not the same as "
            f"the sign of {sun_sign}: signs are twelve equal stretches counted from the spring "
            "equinox, constellations are the star groups themselves, and precession has moved "
            "them about a sign apart.",
            is_range=len(moon) > 1,
        )
    )

    year = scan_year(moment.rd)
    sirius = heliacal_rising("sirius", year, home["latitude"], home["longitude"])
    first = sirius.get("first_visibility")
    sentences = []
    if first and first.get("nominal"):
        av = sirius["arcus_visionis"]
        sentences.append(
            f"In Hesiod's farming calendar the dawn rising of Sirius marks high summer. At "
            f"{home['name']} that year Sirius first shows at dawn around "
            f"{event_date_text(first['nominal'])}, using a published visibility value of "
            f"{av['low_deg']:g} to {av['high_deg']:g}° that was derived for Egypt. "
            + days_phrase(moment.rd, first["nominal"]["julian_day_number"], "that rising")
        )
    pleiades = heliacal_rising(
        f"hr{_reference_star('pleiades')}",
        year,
        home["latitude"],
        home["longitude"],
    )
    cosmical = pleiades.get("rises_with_sun")
    pleiades_text = "The Pleiades' dawn rising, Hesiod's signal for harvest, is not computed: "
    pleiades_text += "no published visibility value exists for them in our sources."
    if cosmical:
        pleiades_text += (
            f" They rise together with the Sun around {event_date_text(cosmical)}, "
            "which needs no such value."
        )
    sentences.append(pleiades_text)
    items.append(
        calc(
            " ".join(sentences),
            links=["sirius", "pleiades"],
            arcus_visionis_sources=(sirius.get("arcus_visionis") or {}).get("source_keys", []),
            blocker=pleiades.get("blocker"),
        )
    )
    return items, ["pleiades", "sirius"]


def egyptian_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    home = _home("egyptian")
    lat, lon = home["latitude"], home["longitude"]
    items: list[dict] = []
    year, month, day = rd_to_egyptian(moment.rd)
    month_name = EGYPTIAN_MONTH_NAMES[month - 1]
    civil = (
        f"In the Egyptian civil calendar of 365 days your date is day {day} of the five "
        f"added days, year {year} of the era of Nabonassar."
        if month == 13
        else f"In the Egyptian civil calendar of 365 days your date is {day} {month_name}, "
        f"year {year} of the era of Nabonassar."
    )
    items.append(calc(civil))

    sirius = heliacal_rising("sirius", scan_year(moment.rd), lat, lon)
    first = sirius.get("first_visibility")
    if first and first.get("nominal"):
        items.append(
            calc(
                f"Sirius first shows at dawn at {home['name']} around "
                f"{event_date_text(first['nominal'])} that year. "
                + days_phrase(moment.rd, first["nominal"]["julian_day_number"], "that rising"),
                links=["sirius"],
                arcus_visionis_sources=sirius["arcus_visionis"]["source_keys"],
            )
        )

    alnilam = _reference_star("orion")
    parts = []
    for morning, word in ((True, "dawn"), (False, "dusk")):
        when = sun_at_altitude(moment.rd, lat, lon, CIVIL_TWILIGHT, morning)
        if when is None:
            continue
        alt, az = _altitude(alnilam, when, lat, lon)
        if alt > 0:
            parts.append(f"{round(alt)}° high in the {_compass(az)} at civil {word}")
        else:
            parts.append(f"below the horizon at civil {word}")
    items.append(
        calc(
            f"Orion's belt, the heart of Sah, stands {' and '.join(parts)}.",
            links=["orion"],
        )
    )
    return items, ["sirius", "orion"]


def vedic_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    moon = _placed(naksatra_place, [(body_longitude("Moon", jd), jd) for jd in moment.instants])
    sun = naksatra_place(body_longitude("Sun", moment.middle), moment.middle)
    touched = [s for p in [*moon, sun] if (s := _object_for_stars(p.stars))]
    if len(moon) == 1:
        moon_text = f"The Moon is in {moon[0].text}, {moon[0].detail}."
    else:
        moon_text = f"The Moon moves during the day from {moon[0].text} into {moon[-1].text}."
    items = [
        calc(
            f"{moon_text} The Sun is in {sun.text}, {sun.detail}.",
            links=touched,
            is_range=len(moon) > 1,
            citations=_belt("vedic")["citations"],
        ),
        calc(
            "Each body is placed by the nearest junction star in ecliptic longitude of date, "
            "so no ayanāṃśa is needed. The junction stars follow the later "
            "Sūrya Siddhānta, not the Vedic texts, which name the nakṣatras "
            "without fixing these stars.",
        ),
    ]
    return items, touched


def chinese_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    moon = _placed(lodge_place, [(body_radec("Moon", jd)[0], jd) for jd in moment.instants])
    sun = lodge_place(body_radec("Sun", moment.middle)[0], moment.middle)
    jupiter = lodge_place(body_radec("Jupiter", moment.middle)[0], moment.middle)
    touched = [s for p in [*moon, sun, jupiter] if (s := _object_for_stars(p.stars))]
    if len(moon) == 1:
        moon_text = f"The Moon is in the lodge {moon[0].text}."
    else:
        moon_text = (
            f"The Moon moves during the day from the lodge {moon[0].text} into {moon[-1].text}."
        )
    items = [
        calc(
            f"{moon_text} The Sun is in {sun.text} and Jupiter, the year star, in "
            f"{jupiter.text}. Lodges are read by right ascension of date.",
            links=touched,
            is_range=len(moon) > 1,
            citations=_belt("chinese")["citations"],
        )
    ]
    day = chinese_sexagenary_day(moment.rd)
    gy, gm, gd = rd_to_gregorian(moment.rd)
    year = chinese_sexagenary_year(gy)
    year_text = f"{year['stem']}-{year['branch']}"
    if (gm, gd) < (1, 21):
        previous = chinese_sexagenary_year(gy - 1)
        year_text = (
            f"{previous['stem']}-{previous['branch']}, since the lunar new year has not yet come"
        )
    elif (gm, gd) <= (2, 20):
        previous = chinese_sexagenary_year(gy - 1)
        year_text = (
            f"{year_text}, or {previous['stem']}-{previous['branch']} if your date falls before "
            "the lunar new year, which the engine does not compute"
        )
    items.append(
        calc(
            f"In the sixty-day count your date is {day['hanzi']} {day['label']}, day "
            f"{day['cycle_position']} of the cycle. The year is {year_text}."
        )
    )
    return items, touched


def _venus_elongation(jd_ut: float) -> float:
    """Venus minus Sun in ecliptic longitude of date: positive is east (evening)."""
    return normalize_degrees_signed(body_longitude("Venus", jd_ut) - body_longitude("Sun", jd_ut))


def last_inferior_conjunction(jd_ut: float, max_days: int = 600) -> float | None:
    """The last time Venus passed between Earth and Sun, by a daily scan back."""
    later = _venus_elongation(jd_ut)
    for step in range(1, max_days + 1):
        t = jd_ut - step
        earlier = _venus_elongation(t)
        if earlier > 0 >= later and abs(earlier - later) < 10:
            near = body_position("Venus", ut_to_tt(t)).distance_au
            if near < 1.0:
                # Linear interpolation inside the day is ample at day resolution.
                return t + earlier / (earlier - later)
        later = earlier
    return None


def maya_panel(moment: Moment) -> tuple[list[dict], list[str]]:
    home = _home("maya")
    lat, lon = home["latitude"], home["longitude"]
    b, k, t, u, d = rd_to_mayan_long_count(moment.rd)
    tz_n, tz_name = rd_to_mayan_tzolkin(moment.rd)
    hb_n, hb_name = rd_to_mayan_haab(moment.rd)
    items = [
        calc(
            f"Your date is {b}.{k}.{t}.{u}.{d} in the Long Count, {tz_n} {tz_name} "
            f"{hb_n} {hb_name}. This uses the usual correlation (584283); the other common "
            "one moves every date two days later."
        )
    ]

    elongation = _venus_elongation(moment.middle)
    side = "evening" if elongation > 0 else "morning"
    direction = "east" if elongation > 0 else "west"
    venus = (
        f"Venus is {abs(round(elongation))}° {direction} of the Sun, on the {side} star "
        "side. Whether it could be seen, and how many days since it first rose at dawn, are "
        "not computed: no published visibility value exists for Venus in our sources."
    )
    conjunction = last_inferior_conjunction(moment.middle)
    if conjunction is not None:
        days = int(moment.middle - conjunction)
        venus += f" It last passed between the Earth and the Sun {days} days before your date."
    items.append(calc(venus, links=["venus"], blocker="no sourced arcus visionis for Venus"))

    pleiades = _reference_star("pleiades")
    dusk = sun_at_altitude(moment.rd, lat, lon, NAUTICAL_TWILIGHT, morning=False)
    dawn = sun_at_altitude(moment.rd + 1, lat, lon, NAUTICAL_TWILIGHT, morning=True)
    if dusk is not None and dawn is not None:
        alt, az = _altitude(pleiades, dusk, lat, lon)
        if alt > 0:
            text = (
                f"At nautical dusk at {home['name']} the Pleiades stand {round(alt)}° high "
                f"in the {_compass(az)}."
            )
        else:
            rise = star_rise_after(pleiades, dusk, lat, lon)
            if rise is not None and rise < dawn:
                text = (
                    f"At {home['name']} the Pleiades rise about {_hours((rise - dusk) * 24)} "
                    "after nautical dusk."
                )
            else:
                text = (
                    f"At {home['name']} the Pleiades are down all night, too close to the Sun "
                    "to be seen."
                )
        items.append(calc(text, links=["pleiades"]))
    return items, ["venus", "pleiades"]


PANEL_BUILDERS = {
    "babylonian": babylonian_panel,
    "greco_roman": greco_roman_panel,
    "egyptian": egyptian_panel,
    "vedic": vedic_panel,
    "chinese": chinese_panel,
    "maya": maya_panel,
}


# ======================================================================================
# Entry point
# ======================================================================================


def birth_sky(
    day: Date,
    local_time: str | None,
    utc_offset_minutes: int,
    unlocked: frozenset[str],
    free_panels: frozenset[str],
) -> dict[str, Any]:
    """The six panels for one date. Locked panels are computed not at all.

    A locked panel keeps its key, label, home and place in the order, so the client can
    show exactly what is withheld; only ``items`` is empty. Locking is not deletion.
    """
    moment = build_moment(day, local_time, utc_offset_minutes)
    panels = []
    unreviewed = False
    for record in astromyth.TRADITIONS:
        key = record["key"]
        open_ = key in unlocked
        status = "free" if key in free_panels else ("paid" if open_ else "locked")
        panel: dict[str, Any] = {
            "key": key,
            "label": record["label"],
            "home": record["home"]["name"],
            "status": status,
            "locked": not open_,
            "items": [],
        }
        if open_:
            items, touched = PANEL_BUILDERS[key](moment)
            story = story_item(key, touched)
            if story is not None:
                items.append(story)
                unreviewed = unreviewed or not story["reviewed"]
            panel["items"] = items
        panels.append(panel)

    return {
        "date": day.isoformat(),
        "local_time": local_time,
        "utc_offset_minutes": utc_offset_minutes,
        "time_given": moment.time_given,
        "heading": moment.heading,
        "engine": ENGINE_NAME,
        "time_note": None
        if moment.time_given
        else (
            "No time given, so the Moon is read at the start and end of your local day. "
            "Where it crosses a boundary, both are shown."
        ),
        "panels": panels,
        "footer": (
            "Positions from Starcode's astronomy engine. Each tradition's stars are read "
            "from its own home city."
        ),
        "reviewed_note": astromyth.REVIEWED_NOTE if unreviewed else None,
    }
