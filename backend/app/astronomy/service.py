"""The astronomy facade the rest of the platform talks to.

Every function here returns plain dictionaries carrying the engine name, the algorithm
reference and an accuracy statement, so that a claim built from one of them can be
labelled `astronomical_calculation` and audited later.
"""

from __future__ import annotations

from app.astronomy import catalogs, events, visibility
from app.astronomy.coordinates import (
    VONDRAK_2011,
    apply_proper_motion,
    equatorial_to_ecliptic,
    julian_epoch,
    obliquity_of_date,
    star_equatorial_of_date,
)
from app.astronomy.ephemeris import (
    NAKED_EYE_PLANETS,
    ZODIAC_SIGNS,
    body_position,
    is_retrograde,
    moon_illuminated_fraction,
    moon_phase_name,
)
from app.astronomy.stars import BSC5_REFERENCE, find_star
from app.astronomy.timescales import (
    decimal_year_from_jd,
    jd_from_gregorian,
    time_uncertainty,
    ut_to_tt,
)
from app.calendars.core import (
    gregorian_to_rd,
    jd_from_rd,
    julian_to_rd,
    rd_to_gregorian,
    rd_to_julian,
)

ENGINE_NAME = "starcode-astronomy/1.0 (Meeus + JPL Keplerian)"

#: Guard rails. A user asking for "every eclipse from 4000 BCE to now" would otherwise
#: spin the CPU for minutes; the API surfaces this as a validation error, not a timeout.
MAX_SCAN_YEARS = 200
MAX_CONJUNCTION_YEARS = 50


class AstronomyError(ValueError):
    pass


def _guard_span(start_year: int, end_year: int, limit: int) -> None:
    if end_year < start_year:
        raise AstronomyError("end_year must not precede start_year")
    if end_year - start_year + 1 > limit:
        raise AstronomyError(
            f"Requested span of {end_year - start_year + 1} years exceeds the {limit}-year "
            "limit for this operation. Narrow the range, or run it as a background job."
        )
    if not (-3000 <= start_year <= 3000 and -3000 <= end_year <= 3000):
        raise AstronomyError(
            "The ephemeris models are only defensible between 3000 BCE and 3000 CE. "
            "Outside that window the engine declines rather than returning numbers it "
            "cannot stand behind."
        )


def sky_on_date(year: int, month: int = 1, day: int = 1, hour_ut: float = 12.0) -> dict:
    """Full description of the sky on a date: positions, phase, active showers."""
    jd = jd_from_gregorian(year, month, day, hour_ut)
    snapshot = events.sky_snapshot(jd)

    for entry in snapshot["bodies"]:
        entry["ecliptic_constellation"] = catalogs.ecliptic_constellation(
            entry["ecliptic_longitude"]
        )

    snapshot.update(
        {
            "engine": ENGINE_NAME,
            "date": {"year": year, "month": month, "day": day, "hour_ut": hour_ut},
            "active_meteor_showers": catalogs.showers_active_on(month, day),
            "sign_vs_constellation_note": (
                "Zodiac *signs* are twelve equal 30° divisions measured from the vernal "
                "equinox. Zodiac *constellations* are unequal regions of sky. Because of "
                "precession the two have drifted roughly a full sign apart since they were "
                "defined in antiquity, so both are reported and they will usually differ."
            ),
        }
    )
    return snapshot


def eclipses(start_year: int, end_year: int, kind: str = "both") -> dict:
    _guard_span(start_year, end_year, MAX_SCAN_YEARS)
    if kind not in ("both", "solar", "lunar"):
        raise AstronomyError("kind must be 'both', 'solar' or 'lunar'")
    found = events.eclipses_in_range(start_year, end_year, kind=kind)
    return {
        "engine": ENGINE_NAME,
        "query": {"start_year": start_year, "end_year": end_year, "kind": kind},
        "count": len(found),
        "events": [e.to_dict() for e in found],
    }


def eclipses_around(year: int, month: int = 1, day: int = 1, window_days: float = 400.0) -> dict:
    if window_days <= 0 or window_days > 3650:
        raise AstronomyError("window_days must be between 1 and 3650")
    jd = jd_from_gregorian(year, month, day)
    return {
        "engine": ENGINE_NAME,
        "target": {"year": year, "month": month, "day": day},
        "window_days": window_days,
        "events": events.eclipses_near(jd, window_days=window_days),
    }


def moon_phases(start_year: int, end_year: int, phase: str | None = None) -> dict:
    _guard_span(start_year, end_year, MAX_SCAN_YEARS)
    mapping = {"new": (0.0,), "first_quarter": (0.25,), "full": (0.5,), "last_quarter": (0.75,)}
    phases = mapping.get(phase or "", (0.0, 0.25, 0.5, 0.75))
    found = events.moon_phases_in_range(start_year, end_year, phases=phases)
    return {
        "engine": ENGINE_NAME,
        "query": {"start_year": start_year, "end_year": end_year, "phase": phase},
        "count": len(found),
        "events": [e.to_dict() for e in found],
    }


def moon_on_date(year: int, month: int, day: int, hour_ut: float = 12.0) -> dict:
    jd = jd_from_gregorian(year, month, day, hour_ut)
    position = body_position("Moon", jd)
    return {
        "engine": ENGINE_NAME,
        "phase_name": moon_phase_name(jd),
        "illuminated_fraction": round(moon_illuminated_fraction(jd), 4),
        "position": position.to_dict(),
        "ecliptic_constellation": catalogs.ecliptic_constellation(position.longitude),
        "note": (
            "Illumination and phase are geometric. Many ancient calendars began a month at "
            "the first visible crescent, typically one to two days after astronomical new "
            "moon and dependent on local horizon and weather."
        ),
    }


def seasons(year: int) -> dict:
    if not -3000 <= year <= 3000:
        raise AstronomyError("Year must be between 3000 BCE and 3000 CE")
    return {
        "engine": ENGINE_NAME,
        "year": year,
        "events": [e.to_dict() for e in events.seasons_for_year(year)],
    }


def conjunctions(
    start_year: int,
    end_year: int,
    bodies: list[str] | None = None,
    max_separation: float = 3.0,
) -> dict:
    _guard_span(start_year, end_year, MAX_CONJUNCTION_YEARS)
    if max_separation <= 0 or max_separation > 30:
        raise AstronomyError("max_separation must be between 0 and 30 degrees")
    selected = bodies or NAKED_EYE_PLANETS
    unknown = [b for b in selected if b.title() not in NAKED_EYE_PLANETS + ["Sun", "Moon"]]
    if unknown:
        raise AstronomyError(f"Unsupported bodies: {', '.join(unknown)}")

    found = events.find_conjunctions(
        start_year, end_year, bodies=[b.title() for b in selected], max_separation=max_separation
    )
    return {
        "engine": ENGINE_NAME,
        "query": {
            "start_year": start_year,
            "end_year": end_year,
            "bodies": selected,
            "max_separation": max_separation,
        },
        "count": len(found),
        "events": [e.to_dict() for e in found],
    }


def positions_on(year: int, month: int, day: int, hour_ut: float = 12.0) -> dict:
    jd = jd_from_gregorian(year, month, day, hour_ut)
    result = []
    for name in ["Sun", "Moon", *NAKED_EYE_PLANETS]:
        position = body_position(name, jd)
        entry = position.to_dict()
        entry["ecliptic_constellation"] = catalogs.ecliptic_constellation(position.longitude)
        if name not in ("Sun", "Moon"):
            entry["retrograde"] = is_retrograde(name, jd)
        result.append(entry)
    return {"engine": ENGINE_NAME, "julian_day": jd, "positions": result}


def catalogue_lookup(year: int, month: int | None = None, day: int | None = None) -> dict:
    """Historically attested events near a date — comets, supernovae, meteor showers."""
    return {
        "engine": ENGINE_NAME,
        "comets": catalogs.comets_near_year(year),
        "supernovae": catalogs.supernovae_near_year(year),
        "meteor_showers": (
            catalogs.showers_active_on(month, day)
            if month and day
            else [s.to_dict() for s in catalogs.METEOR_SHOWERS]
        ),
        "note": (
            "Comet and supernova entries distinguish computed returns from historical "
            "records. An entry marked 'historical_record' means a document describes "
            "something; identifying that description with a specific object is a separate, "
            "often contested, scholarly judgement."
        ),
    }


def correlate_date(year: int, month: int | None = None, day: int | None = None) -> dict:
    """Given a candidate date, gather every astronomical fact that might bear on a text.

    This is the workhorse the astronomy agent calls. It never decides what a text *means*;
    it establishes what was demonstrably in the sky.
    """
    has_day = month is not None and day is not None
    m, d = (month or 1), (day or 1)
    jd = jd_from_gregorian(year, m, d)

    payload: dict = {
        "engine": ENGINE_NAME,
        "input": {"year": year, "month": month, "day": day, "day_known": has_day},
        "time_uncertainty": time_uncertainty(year).to_dict(),
        "seasons": [e.to_dict() for e in events.seasons_for_year(year)],
        "catalogue": catalogue_lookup(year, month, day),
    }

    if has_day:
        payload["sky"] = sky_on_date(year, m, d)
        payload["eclipses_within_a_year"] = events.eclipses_near(jd, window_days=370)
        payload["nearest_new_moon"] = events.nearest_new_moon(jd).to_dict()
    else:
        payload["eclipses_in_year"] = [e.to_dict() for e in events.eclipses_in_range(year, year)]
        payload["note"] = (
            "Only a year was supplied, so day-specific results (positions, phase) are "
            "omitted rather than computed for an arbitrary 1 January."
        )

    return payload


def _check_year(year: int) -> None:
    if not -3000 <= year <= 3000:
        raise AstronomyError(
            "Year must be between 3000 BCE and 3000 CE (astronomical -3000..3000), the "
            "range the precession and ephemeris models are validated for."
        )


def star_position(
    key: str,
    year: int,
    month: int = 1,
    day: int = 1,
    hour_ut: float = 0.0,
    calendar: str = "gregorian",
) -> dict:
    """A catalogue star's mean place of date: proper motion, then Vondrák precession.

    ``calendar`` says how to read the date: ``gregorian`` (proleptic, like every other
    endpoint here) or ``julian`` (how most ancient dates are published).
    """
    _check_year(year)
    star = find_star(key)
    if star is None:
        raise AstronomyError(
            f"No star {key!r} in the catalogue subset. Use a proper name such as 'sirius' "
            "or an HR number such as 'hr2491'."
        )
    if calendar not in ("gregorian", "julian"):
        raise AstronomyError("calendar must be 'gregorian' or 'julian'")
    to_rd, from_rd = (
        (julian_to_rd, rd_to_julian) if calendar == "julian" else (gregorian_to_rd, rd_to_gregorian)
    )
    rd = to_rd(year, month, day)
    if from_rd(rd) != (year, month, day):
        raise AstronomyError(
            f"{year}-{month:02d}-{day:02d} is not a date in the {calendar} calendar."
        )
    jd_ut = jd_from_rd(rd, hour_ut / 24.0)
    epoch = julian_epoch(ut_to_tt(jd_ut))
    ra_pm, dec_pm = apply_proper_motion(star, epoch)
    ra, dec = star_equatorial_of_date(star, epoch)
    obliquity = obliquity_of_date(epoch)
    lon, lat = equatorial_to_ecliptic(ra, dec, obliquity)
    gy, gm, gd = rd_to_gregorian(rd)
    jy, jm, jd_ = rd_to_julian(rd)
    return {
        "engine": ENGINE_NAME,
        "star": star.to_dict(),
        "date": {
            "gregorian": {"year": gy, "month": gm, "day": gd},
            "julian": {"year": jy, "month": jm, "day": jd_},
            "hour_ut": hour_ut,
            "julian_epoch": round(epoch, 4),
        },
        "j2000_with_proper_motion": {"ra_deg": round(ra_pm, 4), "dec_deg": round(dec_pm, 4)},
        "equatorial_of_date": {"ra_deg": round(ra, 4), "dec_deg": round(dec, 4)},
        "ecliptic_of_date": {"longitude_deg": round(lon, 4), "latitude_deg": round(lat, 4)},
        "obliquity_deg": round(obliquity, 5),
        "models": {
            "catalogue": BSC5_REFERENCE,
            "precession": VONDRAK_2011,
            "proper_motion": "linear on the sky from J2000; perspective acceleration ignored",
        },
        "accuracy_note": (
            "Mean place of date: nutation (up to 17″) and aberration (up to 20″) are not "
            "applied. Precession error is a few arcseconds even at 3000 BCE."
        ),
    }


def heliacal_events(target: str, year: int, lat: float, lon: float) -> dict:
    """First morning and last evening visibility of a star or planet from a place."""
    try:
        rising = visibility.heliacal_rising(target, year, lat, lon)
        setting = visibility.heliacal_setting(target, year, lat, lon)
    except visibility.VisibilityError as exc:
        raise AstronomyError(str(exc)) from exc
    return {
        "engine": ENGINE_NAME,
        "target": rising["target"],
        "year": year,
        "location": rising["location"],
        "criterion": rising["criterion"],
        "criterion_sources": rising["criterion_sources"],
        "arcus_visionis": rising.get("arcus_visionis"),
        "rises_with_sun": rising.get("rises_with_sun"),
        "first_visibility": rising.get("first_visibility"),
        "last_visibility": setting.get("last_visibility"),
        "sets_with_sun": setting.get("sets_with_sun"),
        "blocker": rising.get("blocker"),
        "uncertainty_note": rising.get("uncertainty_note"),
        "calendar_note": rising["calendar_note"],
        "note": rising.get("note"),
        "models": rising["models"],
    }


def pole_star(year: int, within_degrees: float = 10.0) -> dict:
    _check_year(year)
    if not 0 < within_degrees <= 30:
        raise AstronomyError("within_degrees must be between 0 and 30")
    result = visibility.pole_star(year, within_degrees)
    result["engine"] = ENGINE_NAME
    return result


def zodiac_sign_for_longitude(longitude: float) -> dict:
    sign = ZODIAC_SIGNS[int(longitude % 360 // 30)]
    return {
        "tropical_sign": sign,
        "degrees_in_sign": round(longitude % 30, 2),
        "iau_constellation": catalogs.ecliptic_constellation(longitude),
    }


def gregorian_from_rd_tuple(rd: int) -> tuple[int, int, int]:
    return rd_to_gregorian(rd)


def rd_from_gregorian_tuple(year: int, month: int, day: int) -> int:
    return gregorian_to_rd(year, month, day)


def julian_day_for(year: int, month: int, day: int, hour_ut: float = 12.0) -> float:
    return jd_from_gregorian(year, month, day, hour_ut)


def year_from_julian_day(jd: float) -> float:
    return decimal_year_from_jd(jd)


__all__ = [
    "ENGINE_NAME",
    "AstronomyError",
    "sky_on_date",
    "eclipses",
    "eclipses_around",
    "moon_phases",
    "moon_on_date",
    "seasons",
    "conjunctions",
    "positions_on",
    "catalogue_lookup",
    "correlate_date",
    "zodiac_sign_for_longitude",
    "star_position",
    "heliacal_events",
    "pole_star",
    "julian_day_for",
    "year_from_julian_day",
]
