"""Heliacal events: when a star or planet is first seen at dawn, and last seen at dusk.

**The criterion.** Arcus visionis (AV) in Schoch's sense: the depression of the Sun
below the horizon at the moment the object rises (for first morning visibility) or sets
(for last evening visibility). The object counts as visible on the first morning when
that depression reaches the AV. "Rises" means apparent rising: the object's centre at a
geometric altitude of −0.5667°, i.e. on the sea-level horizon after refraction. The
Sun's depression is its geometric altitude, sign reversed. Other authors use other
definitions (the altitude of the object when the Sun is at a fixed depression, or a full
extinction model), which is why every result returns its ``criterion`` in words.

**What is sourced and what is not.** An AV is an empirical number for an object of a
given brightness in a given sky. This engine only uses values it can cite:

* Sirius: 10°, plausible range 9–11° (Gautschy 2011; de Jong 2006 derives about 11°
  from Ptolemy).
* Everything else: no value. Schoch (1924) is the intended source for the planets, but
  it has not yet been transcribed (it could not be retrieved when this was written), and
  Schaefer's definitions note gives none. For these objects the first and last
  visibility are returned as ``None`` with a ``blocker`` saying so, and the dates the
  object rises and sets with the Sun, which are pure geometry, are still given.

**What dominates the uncertainty.** The atmosphere: haze, extinction and the observer
move the effective AV by a degree or more, and a degree of AV is one or two days. That is
why a range is always returned. ΔT is negligible at day resolution here: star rising is
computed in UT from sidereal time, so ΔT enters only through the Sun's own motion
(about 1° a day), and even several hours of ΔT error move the date by a fraction of a day.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.astronomy.coordinates import (
    SIDEREAL_RATE,
    STAR_RISING_ALTITUDE,
    SUN_RISING_ALTITUDE,
    VONDRAK_2011,
    body_equatorial_of_date,
    horizontal,
    julian_epoch,
    local_sidereal_time,
    rising_hour_angle,
    star_equatorial_of_date,
)
from app.astronomy.ephemeris import NAKED_EYE_PLANETS
from app.astronomy.stars import BRIGHT_STARS, BSC5_REFERENCE, Star, find_star
from app.astronomy.timescales import (
    MEEUS,
    delta_t_uncertainty_seconds,
    normalize_degrees_signed,
)
from app.calendars.core import (
    gregorian_to_rd,
    jd_from_rd,
    jdn_from_rd,
    julian_to_rd,
    rd_to_gregorian,
    rd_to_julian,
)


class VisibilityError(ValueError):
    pass


CRITERION = (
    "Arcus visionis (Schoch): the Sun's depression below the horizon at the moment the "
    "object rises (first morning visibility) or sets (last evening visibility). Rising "
    "and setting are apparent, the object's centre at a geometric altitude of −0.5667° "
    "on a sea-level horizon; the Sun's depression is geometric."
)

CRITERION_SOURCES = [
    "Schoch, C., 'The \"Arcus Visionis\" of the Planets in the Babylonian Observations', "
    "MNRAS 84 (1924) 731 (definition)",
    "Schaefer, B. E., 'Heliacal Rising: Definitions, Calculations, and Some Specific "
    "Cases', Archaeoastronomy & Ethnoastronomy News 25 (definitions)",
]


@dataclass(frozen=True, slots=True)
class ArcusVisionis:
    nominal: float
    low: float
    high: float
    source_keys: tuple[str, ...]
    sources: tuple[str, ...]
    note: str


#: Sourced arcus visionis values, keyed by star key or planet name. Nothing goes in here
#: without a citation; an object that is missing gets a blocker, not a guess.
ARCUS_VISIONIS: dict[str, ArcusVisionis] = {
    "sirius": ArcusVisionis(
        nominal=10.0,
        low=9.0,
        high=11.0,
        source_keys=("gautschy-2011", "dejong-2006"),
        sources=(
            "Gautschy, R., 'Der Stern Sirius im Alten Ägypten', ZÄS 138 (2011), from "
            "p. 116: about 10°, plausible 9–11°",
            "de Jong, T., 'The Heliacal Rising of Sirius', in Hornung, Krauss & Warburton "
            "(eds.), Ancient Egyptian Chronology (Brill, 2006), pp. 432–438: Ptolemy's "
            "implied value about 11°",
        ),
        note="Values derived for Egyptian observations of Sirius.",
    ),
}

NO_AV_BLOCKER = "no sourced arcus visionis for this object"

#: How far either side of the calendar year the daily scan looks, so an event falling on
#: 1 January is not missed because the night before belongs to the previous year.
_MARGIN_DAYS = 40


@dataclass(frozen=True, slots=True)
class _Target:
    key: str
    label: str
    star: Star | None
    planet: str | None


def resolve_target(target: str) -> _Target:
    name = target.strip()
    if name.title() in NAKED_EYE_PLANETS:
        planet = name.title()
        return _Target(key=planet.lower(), label=planet, star=None, planet=planet)
    star = find_star(name)
    if star is None:
        raise VisibilityError(
            f"Unknown object {target!r}. Use a star's proper name (e.g. 'sirius'), its "
            f"HR number (e.g. 'hr2491'), or one of {', '.join(NAKED_EYE_PLANETS)}."
        )
    return _Target(key=star.key, label=star.name, star=star, planet=None)


def _equatorial(target: _Target, jd_ut: float, star_cache: dict) -> tuple[float, float]:
    if target.star is not None:
        # A star's place of date changes by under a minute of arc in a year, so one
        # computation per scanned year is exact at day resolution.
        year_key = round(julian_epoch(jd_ut))
        if year_key not in star_cache:
            star_cache[year_key] = star_equatorial_of_date(target.star, year_key)
        return star_cache[year_key]
    return body_equatorial_of_date(target.planet or "Sun", jd_ut)


def _event_time(
    position,
    jd_guess: float,
    lat: float,
    lon: float,
    altitude: float,
    rising: bool,
) -> float | None:
    """UT of the rising (or setting) nearest ``jd_guess``, iterating for moving bodies."""
    t = jd_guess
    for _ in range(4):
        ra, dec = position(t)
        rs = rising_hour_angle(dec, lat, altitude)
        if rs.hour_angle is None:
            return None
        target_lst = ra - rs.hour_angle if rising else ra + rs.hour_angle
        step = normalize_degrees_signed(target_lst - local_sidereal_time(t, lon)) / SIDEREAL_RATE
        t += step
        if abs(step) < 1e-5:
            break
    return t


@dataclass(frozen=True, slots=True)
class _Day:
    rd: int
    gap_hours: float | None
    """Morning: sunrise minus object rise. Evening: object set minus sunset. Positive
    means the object is above the horizon while the Sun is down."""
    depression: float | None
    """Sun's depression below the horizon at the object's rise (or set)."""


def _scan(target: _Target, year: int, lat: float, lon: float, morning: bool) -> list[_Day]:
    start_rd, end_rd = _year_bounds(year)
    star_cache: dict = {}

    def sun(t: float) -> tuple[float, float]:
        return body_equatorial_of_date("Sun", t)

    def obj(t: float) -> tuple[float, float]:
        return _equatorial(target, t, star_cache)

    days = []
    for rd in range(start_rd - _MARGIN_DAYS, end_rd + _MARGIN_DAYS):
        # Local mean midnight at the start of this civil day, as a UT Julian Date.
        midnight = jd_from_rd(rd, 0.0) - lon / 360.0
        guess = midnight + (0.25 if morning else 0.75)
        sun_event = _event_time(sun, guess, lat, lon, SUN_RISING_ALTITUDE, rising=morning)
        if sun_event is None:
            days.append(_Day(rd, None, None))
            continue
        obj_event = _event_time(obj, sun_event, lat, lon, STAR_RISING_ALTITUDE, rising=morning)
        if obj_event is None:
            days.append(_Day(rd, None, None))
            continue
        ra, dec = sun(obj_event)
        sun_alt, _ = horizontal(ra, dec, obj_event, lat, lon)
        gap = (sun_event - obj_event) * 24.0 if morning else (obj_event - sun_event) * 24.0
        days.append(_Day(rd, gap, -sun_alt))
    return days


def _year_bounds(year: int) -> tuple[int, int]:
    """The RD span of ``year``: Julian calendar before 1582, Gregorian from 1582, the
    convention of historical chronology (and of Meeus' Julian Day algorithm)."""
    if year < 1582:
        return julian_to_rd(year, 1, 1), julian_to_rd(year + 1, 1, 1)
    return gregorian_to_rd(year, 1, 1), gregorian_to_rd(year + 1, 1, 1)


def _crossings(days: list[_Day], morning: bool, threshold: float | None) -> list[int]:
    """Indices of every event day in the scan, in order.

    Morning (``threshold`` None): a day the object first rises before the Sun. Morning
    with a threshold: the first such day on which the depression has reached it.
    Evening: the mirror image, the *last* day the condition still holds before the
    object starts setting with the Sun. Planets can produce more than one per year.
    """
    window = 6.0  # hours either side of sunrise; excludes the far-side wrap of the scan

    def ok(d: _Day) -> bool:
        return d.gap_hours is not None and abs(d.gap_hours) < window

    def visible(d: _Day) -> bool:
        assert d.gap_hours is not None and d.depression is not None
        if threshold is None:
            return d.gap_hours > 0
        return d.gap_hours > 0 and d.depression >= threshold

    found = []
    for i in range(1, len(days)):
        prev, cur = days[i - 1], days[i]
        if not (ok(prev) and ok(cur)):
            continue
        if morning and visible(cur) and not visible(prev):
            found.append(i)
        elif not morning and visible(prev) and not visible(cur):
            found.append(i - 1)
    return found


def _first_in_year(days: list[_Day], indices: list[int], year: int) -> int | None:
    start, end = _year_bounds(year)
    return next((i for i in indices if start <= days[i].rd < end), None)


def _date_dict(rd: int) -> dict:
    jy, jm, jd_ = rd_to_julian(rd)
    gy, gm, gd = rd_to_gregorian(rd)
    return {
        "julian": {"year": jy, "month": jm, "day": jd_, "iso": _iso(jy, jm, jd_)},
        "gregorian": {"year": gy, "month": gm, "day": gd, "iso": _iso(gy, gm, gd)},
        "julian_day_number": jdn_from_rd(rd),
    }


def _iso(y: int, m: int, d: int) -> str:
    sign = "-" if y < 0 else ""
    return f"{sign}{abs(y):04d}-{m:02d}-{d:02d}"


def _pick(days: list[_Day], indices: list[int], year: int) -> dict | None:
    idx = _first_in_year(days, indices, year)
    if idx is None:
        return None
    out = _date_dict(days[idx].rd)
    out["sun_depression_deg"] = round(days[idx].depression or 0.0, 2)
    out["minutes_from_sun"] = round((days[idx].gap_hours or 0.0) * 60.0, 1)
    return out


def _uncertainty_note(year: int, av: ArcusVisionis | None) -> str:
    hours = delta_t_uncertainty_seconds(year) / 3600.0
    sun_shift_days = hours / 24.0
    parts = [
        "The atmosphere dominates: haze, extinction and the observer's eyesight move the "
        "effective arcus visionis by a degree or more, which is a day or two."
    ]
    if av is not None:
        parts.append(
            f"The range brackets the sourced values {av.low:g}° to {av.high:g}°; the real "
            "date on a given morning could still fall outside it."
        )
    parts.append(
        f"ΔT is negligible at day resolution: its uncertainty here (about ±{hours:.1f} h) "
        "enters only through the Sun's own motion and shifts the date by about "
        f"{sun_shift_days:.2f} days."
    )
    return " ".join(parts)


def _always_note(target: _Target, year: int, lat: float) -> str | None:
    if target.star is None:
        return None
    _, dec = star_equatorial_of_date(target.star, year)
    rs = rising_hour_angle(dec, lat, STAR_RISING_ALTITUDE)
    if rs.always_above:
        return "circumpolar at this latitude in this year: it never sets, so it has no heliacal rising or setting"
    if rs.always_below:
        return "never rises at this latitude in this year"
    return None


def _events(target_name: str, year: int, lat: float, lon: float, morning: bool, av_range) -> dict:
    if not -3000 <= year <= 3000:
        raise VisibilityError(
            "Year must be between 3000 BCE and 3000 CE (astronomical -3000..3000)."
        )
    if not -66.0 <= lat <= 66.0:
        raise VisibilityError(
            "Heliacal events are only computed between latitudes −66° and +66°: nearer the "
            "poles the Sun does not set or rise on some days and the criterion breaks down."
        )
    target = resolve_target(target_name)
    sourced = ARCUS_VISIONIS.get(target.key)
    av = sourced
    if av_range is not None:
        low, high = sorted(av_range)
        av = ArcusVisionis(
            nominal=(low + high) / 2,
            low=low,
            high=high,
            source_keys=(),
            sources=("supplied by the caller",),
            note="Caller-supplied range; not a sourced value.",
        )

    kind = "first_visibility" if morning else "last_visibility"
    geometric_kind = "rises_with_sun" if morning else "sets_with_sun"
    result: dict = {
        "target": {"key": target.key, "label": target.label},
        "year": year,
        "location": {"latitude": lat, "longitude": lon},
        "criterion": CRITERION,
        "criterion_sources": CRITERION_SOURCES,
        "models": {
            "precession": VONDRAK_2011,
            "stars": BSC5_REFERENCE,
            "horizon": f"{MEEUS}, ch. 12, 13, 15",
        },
        "calendar_note": (
            "The year is read in the Julian calendar before 1582 and the Gregorian from "
            "1582. Every date is given in both."
        ),
    }

    if target.planet is not None:
        result["note"] = (
            "A planet can have more than one such event in a calendar year (Mercury "
            "usually does). This gives the first."
        )

    blocker = _always_note(target, year, lat)
    if blocker:
        result.update({geometric_kind: None, kind: None, "blocker": blocker})
        result["uncertainty_note"] = None
        return result

    days = _scan(target, year, lat, lon, morning)
    result[geometric_kind] = _pick(days, _crossings(days, morning, None), year)

    if av is None:
        result[kind] = None
        result["blocker"] = NO_AV_BLOCKER
        result["arcus_visionis"] = None
    else:
        low_idx = _crossings(days, morning, av.low)
        high_idx = _crossings(days, morning, av.high)
        nominal_idx = _crossings(days, morning, av.nominal)
        # A larger AV needs a darker sky: later at dawn, earlier at dusk.
        earliest, latest = (low_idx, high_idx) if morning else (high_idx, low_idx)
        result[kind] = {
            "nominal": _pick(days, nominal_idx, year),
            "earliest": _pick(days, earliest, year),
            "latest": _pick(days, latest, year),
        }
        result["arcus_visionis"] = {
            "nominal_deg": av.nominal,
            "low_deg": av.low,
            "high_deg": av.high,
            "source_keys": list(av.source_keys),
            "sources": list(av.sources),
            "note": av.note,
        }
        result["blocker"] = None
    result["uncertainty_note"] = _uncertainty_note(year, av)
    return result


def heliacal_rising(
    target: str,
    year: int,
    lat: float,
    lon: float,
    av_range: tuple[float, float] | None = None,
) -> dict:
    """First morning visibility and the day the object first rises before the Sun.

    ``first_visibility`` holds the dates at the low, nominal and high arcus visionis, or
    is ``None`` with a ``blocker`` when no sourced value exists. ``rises_with_sun`` (the
    cosmical rising) is always computed when the object rises and sets at all.
    ``av_range`` overrides the sourced values and is labelled as caller-supplied.
    """
    return _events(target, year, lat, lon, morning=True, av_range=av_range)


def heliacal_setting(
    target: str,
    year: int,
    lat: float,
    lon: float,
    av_range: tuple[float, float] | None = None,
) -> dict:
    """Last evening visibility and the last day the object sets after the Sun."""
    return _events(target, year, lat, lon, morning=False, av_range=av_range)


def pole_star(year: int, within_degrees: float = 10.0) -> dict:
    """The brightest catalogue star within ``within_degrees`` of the north celestial
    pole in ``year``, and separately the star nearest the pole, with their distances."""
    if not -3000 <= year <= 3000:
        raise VisibilityError(
            "Year must be between 3000 BCE and 3000 CE (astronomical -3000..3000)."
        )
    distances = []
    for star in BRIGHT_STARS.values():
        _, dec = star_equatorial_of_date(star, year)
        distances.append((90.0 - dec, star))
    nearest_distance, nearest = min(distances, key=lambda item: item[0])
    candidates = [item for item in distances if item[0] <= within_degrees]
    brightest = min(candidates, key=lambda item: item[1].vmag) if candidates else None

    def describe(item):
        if item is None:
            return None
        distance, star = item
        return {
            "key": star.key,
            "name": star.name,
            "designation": star.bayer,
            "hr": star.hr,
            "vmag": star.vmag,
            "distance_from_pole_deg": round(distance, 2),
        }

    return {
        "year": year,
        "within_degrees": within_degrees,
        "pole_star": describe(brightest),
        "nearest_star": describe((nearest_distance, nearest)),
        "note": (
            "Chosen from the stars in the catalogue subset (BSC5, V ≤ 4.0 plus figure "
            "stars). 'Pole star' is the brightest of them within the given distance of the "
            "pole; whether any culture of the time used it as one is a separate question."
        ),
        "models": {"precession": VONDRAK_2011, "stars": BSC5_REFERENCE},
    }


__all__ = [
    "ARCUS_VISIONIS",
    "ArcusVisionis",
    "CRITERION",
    "NO_AV_BLOCKER",
    "VisibilityError",
    "heliacal_rising",
    "heliacal_setting",
    "pole_star",
    "resolve_target",
]
