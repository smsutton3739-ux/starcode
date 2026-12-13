"""Proper motion, long-term precession, sidereal time and the local horizon.

Everything a star needs to get from a catalogue line to "how high above Memphis at
dawn": J2000 position, plus proper motion, precessed to the equator of date, turned by
the Earth's rotation into an hour angle, and set against the observer's horizon.

**Why Vondrák et al. (2011) and not the textbook precession.** The IAU 1976 polynomials
(Meeus ch. 21) and their IAU 2006 successors are fitted to a few centuries either side of
J2000. Evaluated at 3000 BCE their neglected higher-order terms grow into arcminutes and
then degrees. Vondrák, Capitaine & Wallace (2011) fitted polynomials *plus long-period
terms* to a numerical integration spanning ±200,000 years, so the error at 3000 BCE is a
few arcseconds. This engine runs to 3000 BCE, so the choice is not close. The
coefficients below are the paper's Tables 1 and 2 (with its 2012 erratum applied, as the
ERFA routines ``eraLtpecl``/``eraLtpequ`` carry them); ``tests/test_stars_and_visibility``
checks this transcription against ERFA itself.

What is deliberately left out, and why it does not matter at the engine's stated
accuracy (a fraction of a degree; a day for heliacal dates):

* **Nutation** (≤ 17″) and **annual aberration** (≤ 20″). Positions here are *mean*
  places of date.
* **Frame bias** between J2000 FK5 and the GCRS (≈ 0.02″).
* **Polar motion and UT1−UTC** (sub-second today; dwarfed by ΔT in antiquity).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.astronomy.ephemeris import body_position
from app.astronomy.stars import Star
from app.astronomy.timescales import (
    J2000,
    MEEUS,
    dcos,
    dsin,
    normalize_degrees,
    ut_to_tt,
)

VONDRAK_2011 = (
    "Vondrák, J., Capitaine, N. & Wallace, P., 'New precession expressions, valid for "
    "long time intervals', A&A 534 (2011) A22"
)
SAEMUNDSSON = "Sæmundsson (1986), as given in Meeus ch. 16"

ARCSEC = math.pi / (180.0 * 3600.0)

#: Obliquity of the ecliptic at J2000 used by Vondrák 2011 to orient the ecliptic pole.
EPS0_ARCSEC = 84381.406

#: Standard altitudes of the *centre* of a body at its rising or setting (Meeus ch. 15):
#: refraction at the horizon (34′) for a point source, plus the semidiameter (16′) for
#: the Sun. "Apparent rising" throughout this engine means this geometric altitude.
STAR_RISING_ALTITUDE = -0.5667
SUN_RISING_ALTITUDE = -0.8333

SIDEREAL_RATE = 360.98564736629
"""Degrees of sidereal time per day of UT (Meeus eq. 12.4)."""


# --------------------------------------------------------------------------------------
# Vondrák et al. 2011: long-term precession
# --------------------------------------------------------------------------------------

# Ecliptic pole, P_A and Q_A (Table 1): polynomial in T (arcsec) and periodic terms
# (period in centuries, then cos P, cos Q, sin P, sin Q, arcsec).
_PQ_POLY = (
    (5851.607687, -0.1189000, -0.00028913, 0.000000101),
    (-1600.886300, 1.1689818, -0.00000020, -0.000000437),
)
_PQ_PERIODIC = (
    (708.15, -5486.751211, -684.661560, 667.666730, -5523.863691),
    (2309.00, -17.127623, 2446.283880, -2354.886252, -549.747450),
    (1620.00, -617.517403, 399.671049, -428.152441, -310.998056),
    (492.20, 413.442940, -356.652376, 376.202861, 421.535876),
    (1183.00, 78.614193, -186.387003, 184.778874, -36.776172),
    (622.00, -180.732815, -316.800070, 335.321713, -145.278396),
    (882.00, -87.676083, 198.296701, -185.138669, -34.744450),
    (547.00, 46.140315, 101.135679, -120.972830, 22.885731),
)

# Equator pole, X_A and Y_A (Table 2), same layout.
_XY_POLY = (
    (5453.282155, 0.4252841, -0.00037173, -0.000000152),
    (-73750.930350, -0.7675452, -0.00018725, 0.000000231),
)
_XY_PERIODIC = (
    (256.75, -819.940624, 75004.344875, 81491.287984, 1558.515853),
    (708.15, -8444.676815, 624.033993, 787.163481, 7774.939698),
    (274.20, 2600.009459, 1251.136893, 1251.296102, -2219.534038),
    (241.45, 2755.175630, -1102.212834, -1257.950837, -2523.969396),
    (2309.00, -167.659835, -2660.664980, -2966.799730, 247.850422),
    (492.20, 871.855056, 699.291817, 639.744522, -846.485643),
    (396.10, 44.769698, 153.167220, 131.600209, -1393.124055),
    (288.90, -512.313065, -950.865637, -445.040117, 368.526116),
    (231.10, -819.415595, 499.754645, 584.522874, 749.045012),
    (1610.00, -538.071099, -145.188210, -89.756563, 444.704518),
    (620.00, -189.793622, 558.116553, 524.429630, 235.934465),
    (157.87, -402.922932, -23.923029, -13.549067, 374.049623),
    (220.30, 179.516345, -165.405086, -210.157124, -171.330180),
    (1200.00, -9.814756, 9.344131, -44.919798, -22.899655),
)

Vector = tuple[float, float, float]
Matrix = tuple[Vector, Vector, Vector]


def _series(
    t: float,
    poly: tuple[tuple[float, ...], tuple[float, ...]],
    periodic: tuple[tuple[float, ...], ...],
) -> tuple[float, float]:
    a = b = 0.0
    w = 2.0 * math.pi * t
    for period, cos_a, cos_b, sin_a, sin_b in periodic:
        phase = w / period
        c, s = math.cos(phase), math.sin(phase)
        a += c * cos_a + s * sin_a
        b += c * cos_b + s * sin_b
    power = 1.0
    for i in range(4):
        a += poly[0][i] * power
        b += poly[1][i] * power
        power *= t
    return a * ARCSEC, b * ARCSEC


def julian_epoch(jd_tt: float) -> float:
    return 2000.0 + (jd_tt - J2000) / 365.25


def ecliptic_pole(epoch: float) -> Vector:
    """Unit vector of the ecliptic pole of date, in the J2000 equatorial frame."""
    p, q = _series((epoch - 2000.0) / 100.0, _PQ_POLY, _PQ_PERIODIC)
    w = math.sqrt(max(0.0, 1.0 - p * p - q * q))
    s, c = math.sin(EPS0_ARCSEC * ARCSEC), math.cos(EPS0_ARCSEC * ARCSEC)
    return (p, -q * c - w * s, -q * s + w * c)


def equator_pole(epoch: float) -> Vector:
    """Unit vector of the celestial pole of date, in the J2000 equatorial frame."""
    x, y = _series((epoch - 2000.0) / 100.0, _XY_POLY, _XY_PERIODIC)
    return (x, y, math.sqrt(max(0.0, 1.0 - x * x - y * y)))


def _cross(a: Vector, b: Vector) -> Vector:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(v: Vector) -> Vector:
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (v[0] / n, v[1] / n, v[2] / n)


def _apply(m: Matrix, v: Vector) -> Vector:
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def precession_matrix(epoch: float) -> Matrix:
    """Rotation from the J2000 mean equator and equinox to the mean equator and equinox
    of ``epoch`` (a Julian epoch, e.g. -2349.5). Rows: equinox of date, the third axis,
    the pole of date. Same construction and sense as ERFA ``eraLtp``."""
    pole = equator_pole(epoch)
    equinox = _unit(_cross(pole, ecliptic_pole(epoch)))
    return (equinox, _cross(pole, equinox), pole)


def obliquity_of_date(epoch: float) -> float:
    """Mean obliquity in degrees: the angle between the two Vondrák poles. Valid over the
    same long span as the precession itself, unlike the IAU polynomial (Meeus eq. 22.2)
    whose own validity statement is ±10,000 years but whose fit was made near J2000."""
    e, q = ecliptic_pole(epoch), equator_pole(epoch)
    cos_eps = e[0] * q[0] + e[1] * q[1] + e[2] * q[2]
    return math.degrees(math.acos(max(-1.0, min(1.0, cos_eps))))


def _vector(ra: float, dec: float) -> Vector:
    return (dcos(dec) * dcos(ra), dcos(dec) * dsin(ra), dsin(dec))


def _angles(v: Vector) -> tuple[float, float]:
    ra = normalize_degrees(math.degrees(math.atan2(v[1], v[0])))
    dec = math.degrees(math.asin(max(-1.0, min(1.0, v[2]))))
    return ra, dec


def precess_from_j2000(ra: float, dec: float, epoch: float) -> tuple[float, float]:
    """Mean RA/Dec (degrees) on the J2000 equator → mean RA/Dec of ``epoch``."""
    return _angles(_apply(precession_matrix(epoch), _vector(ra, dec)))


# --------------------------------------------------------------------------------------
# Proper motion
# --------------------------------------------------------------------------------------


def apply_proper_motion(star: Star, epoch: float) -> tuple[float, float]:
    """J2000 RA/Dec of the star at ``epoch``, moving it in a straight line on the sky.

    Linear motion in the tangent plane, not in RA and Dec separately, so a star near the
    pole (Polaris) does not swing round it. Over five millennia this is a real effect,
    not a nicety: Arcturus moves about 3° and Sirius about 1.9°, which is why it is
    applied at all. What is left out is perspective acceleration (the proper motion
    changing as the star's distance changes). For the nearest fast stars in the subset
    that changes the displacement by under 1% (Sirius: radial velocity about −5.5 km/s
    at 2.6 pc), i.e. hundredths of a degree, below the engine's stated accuracy.
    """
    years = epoch - 2000.0
    ra, dec = star.ra_j2000_deg, star.dec_j2000_deg
    mu_a = star.pm_ra_arcsec_yr * ARCSEC * years  # BSC5 already includes cos(dec)
    mu_d = star.pm_dec_arcsec_yr * ARCSEC * years
    p = _vector(ra, dec)
    e_ra = (-dsin(ra), dcos(ra), 0.0)
    e_dec = (-dsin(dec) * dcos(ra), -dsin(dec) * dsin(ra), dcos(dec))
    moved = _unit(tuple(p[i] + mu_a * e_ra[i] + mu_d * e_dec[i] for i in range(3)))  # type: ignore[arg-type]
    return _angles(moved)


def star_equatorial_of_date(star: Star, epoch: float) -> tuple[float, float]:
    """Mean RA/Dec of date: proper motion to the epoch, then Vondrák precession."""
    ra, dec = apply_proper_motion(star, epoch)
    return precess_from_j2000(ra, dec, epoch)


# --------------------------------------------------------------------------------------
# Ecliptic ↔ equatorial (Meeus ch. 13)
# --------------------------------------------------------------------------------------


def ecliptic_to_equatorial(lon: float, lat: float, obliquity: float) -> tuple[float, float]:
    """Meeus eq. 13.3 and 13.4."""
    ra = math.degrees(
        math.atan2(
            dsin(lon) * dcos(obliquity) - math.tan(math.radians(lat)) * dsin(obliquity), dcos(lon)
        )
    )
    dec = math.degrees(
        math.asin(dsin(lat) * dcos(obliquity) + dcos(lat) * dsin(obliquity) * dsin(lon))
    )
    return normalize_degrees(ra), dec


def equatorial_to_ecliptic(ra: float, dec: float, obliquity: float) -> tuple[float, float]:
    """Meeus eq. 13.1 and 13.2."""
    lon = math.degrees(
        math.atan2(
            dsin(ra) * dcos(obliquity) + math.tan(math.radians(dec)) * dsin(obliquity), dcos(ra)
        )
    )
    lat = math.degrees(
        math.asin(dsin(dec) * dcos(obliquity) - dcos(dec) * dsin(obliquity) * dsin(ra))
    )
    return normalize_degrees(lon), lat


#: The planetary model (JPL/Standish Keplerian elements) is referred to the J2000
#: ecliptic and equinox, whereas the Sun and Moon series (Meeus ch. 25, 47) already give
#: longitudes of date. Mixing the two frames silently would put every planet about 1.4°
#: per century of distance from J2000 in the wrong place against the horizon.
_J2000_FRAME_BODIES = frozenset(
    {"Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"}
)


def body_equatorial_of_date(body: str, jd_ut: float) -> tuple[float, float]:
    """Mean-of-date RA/Dec of the Sun, Moon or a planet at a UT instant (geocentric)."""
    jd_tt = ut_to_tt(jd_ut)
    epoch = julian_epoch(jd_tt)
    position = body_position(body, jd_tt)
    if position.body in _J2000_FRAME_BODIES:
        ra, dec = ecliptic_to_equatorial(
            position.longitude, position.latitude, EPS0_ARCSEC / 3600.0
        )
        return precess_from_j2000(ra, dec, epoch)
    return ecliptic_to_equatorial(position.longitude, position.latitude, obliquity_of_date(epoch))


# --------------------------------------------------------------------------------------
# Sidereal time and the horizon
# --------------------------------------------------------------------------------------


def greenwich_mean_sidereal_time(jd_ut: float) -> float:
    """GMST in degrees for a UT Julian Date (Meeus eq. 12.4).

    UT, not TT: sidereal time follows the Earth's rotation. A caller holding a TT
    instant converts with ``timescales.tt_to_ut``, which is where ΔT enters.
    """
    t = (jd_ut - J2000) / 36525.0
    theta = (
        280.46061837
        + SIDEREAL_RATE * (jd_ut - J2000)
        + 0.000387933 * t * t
        - t * t * t / 38710000.0
    )
    return normalize_degrees(theta)


def local_sidereal_time(jd_ut: float, lon_east: float) -> float:
    return normalize_degrees(greenwich_mean_sidereal_time(jd_ut) + lon_east)


def horizontal(
    ra: float, dec: float, jd_ut: float, lat: float, lon_east: float
) -> tuple[float, float]:
    """Geometric (unrefracted) altitude and azimuth, degrees (Meeus eq. 13.5 and 13.6).

    Azimuth is measured from north through east, the navigator's convention, not
    Meeus' from-south convention.
    """
    hour_angle = local_sidereal_time(jd_ut, lon_east) - ra
    alt = math.degrees(math.asin(dsin(lat) * dsin(dec) + dcos(lat) * dcos(dec) * dcos(hour_angle)))
    az_south = math.degrees(
        math.atan2(
            dsin(hour_angle), dcos(hour_angle) * dsin(lat) - math.tan(math.radians(dec)) * dcos(lat)
        )
    )
    return alt, normalize_degrees(az_south + 180.0)


def refraction(true_altitude: float) -> float:
    """Refraction in degrees for a true (geometric) altitude: Sæmundsson's formula
    (Meeus eq. 16.4), for 1010 mbar and 10 °C. With the small constant Meeus adds so
    that the refraction vanishes at the zenith. Below about −1° there is no meaningful
    value and 0 is returned."""
    h = true_altitude
    if h < -1.0:
        return 0.0
    r_arcmin = 1.02 / math.tan(math.radians(h + 10.3 / (h + 5.11))) + 0.0019279
    return max(0.0, r_arcmin / 60.0)


def apparent_altitude(true_altitude: float) -> float:
    return true_altitude + refraction(true_altitude)


@dataclass(frozen=True, slots=True)
class RiseSet:
    """Hour angle at which a fixed point reaches a given altitude, or why it never does."""

    hour_angle: float | None
    always_above: bool
    always_below: bool


def rising_hour_angle(dec: float, lat: float, altitude: float = STAR_RISING_ALTITUDE) -> RiseSet:
    """Meeus eq. 15.1: cos H0 = (sin h0 − sin φ sin δ) / (cos φ cos δ)."""
    denominator = dcos(lat) * dcos(dec)
    if abs(denominator) < 1e-12:
        return RiseSet(None, always_above=dec * lat > 0, always_below=dec * lat <= 0)
    cos_h0 = (dsin(altitude) - dsin(lat) * dsin(dec)) / denominator
    if cos_h0 < -1.0:
        return RiseSet(None, always_above=True, always_below=False)
    if cos_h0 > 1.0:
        return RiseSet(None, always_above=False, always_below=True)
    return RiseSet(math.degrees(math.acos(cos_h0)), always_above=False, always_below=False)


__all__ = [
    "VONDRAK_2011",
    "SAEMUNDSSON",
    "MEEUS",
    "STAR_RISING_ALTITUDE",
    "SUN_RISING_ALTITUDE",
    "SIDEREAL_RATE",
    "RiseSet",
    "julian_epoch",
    "ecliptic_pole",
    "equator_pole",
    "precession_matrix",
    "obliquity_of_date",
    "precess_from_j2000",
    "apply_proper_motion",
    "star_equatorial_of_date",
    "ecliptic_to_equatorial",
    "equatorial_to_ecliptic",
    "body_equatorial_of_date",
    "greenwich_mean_sidereal_time",
    "local_sidereal_time",
    "horizontal",
    "refraction",
    "apparent_altitude",
    "rising_hour_angle",
]
