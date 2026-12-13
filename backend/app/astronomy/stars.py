"""Fixed stars: a Bright Star Catalogue subset and lookups by name or HR number.

The table itself is generated (``bsc5_subset.py``, from ``scripts/build_star_subset.py``)
so that the catalogue values arrive untouched and a rebuild is reproducible. This module
only gives them a shape and a way to find them.

Positions are the catalogue's J2000 equator and equinox at epoch 2000.0. Moving them to
another date (proper motion, then precession) is ``coordinates.star_equatorial_of_date``.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.astronomy.bsc5_subset import ROWS

BSC5_REFERENCE = (
    "Hoffleit, D. & Warren, W. H., The Bright Star Catalogue, 5th Revised Ed. (1991), VizieR V/50"
)


@dataclass(frozen=True, slots=True)
class Star:
    hr: int
    name: str
    """IAU proper name where one exists, otherwise the Bayer or Flamsteed designation."""
    bayer: str
    """Designation as derived from BSC5, e.g. ``α CMa`` or ``27 Tau``."""
    ra_j2000_deg: float
    dec_j2000_deg: float
    pm_ra_arcsec_yr: float
    """As BSC5 gives it: the projected motion, already multiplied by cos(Dec)."""
    pm_dec_arcsec_yr: float
    vmag: float

    @property
    def key(self) -> str:
        return star_key(self)

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "hr": self.hr,
            "name": self.name,
            "designation": self.bayer,
            "ra_j2000_deg": self.ra_j2000_deg,
            "dec_j2000_deg": self.dec_j2000_deg,
            "pm_ra_arcsec_yr": self.pm_ra_arcsec_yr,
            "pm_dec_arcsec_yr": self.pm_dec_arcsec_yr,
            "vmag": self.vmag,
            "catalogue": BSC5_REFERENCE,
        }


def _slug(text: str) -> str:
    return "-".join(text.lower().replace("'", "").split())


def star_key(star: Star) -> str:
    """The stable lookup key: the proper name slug, or ``hr<number>`` for unnamed stars."""
    return _slug(star.name) if star.name != star.bayer else f"hr{star.hr}"


BRIGHT_STARS: dict[int, Star] = {
    hr: Star(
        hr=hr,
        name=proper or designation,
        bayer=designation,
        ra_j2000_deg=ra,
        dec_j2000_deg=dec,
        pm_ra_arcsec_yr=pm_ra,
        pm_dec_arcsec_yr=pm_dec,
        vmag=vmag,
    )
    for (hr, designation, proper, ra, dec, pm_ra, pm_dec, vmag) in ROWS
}
"""Every star in the subset, keyed by HR number."""

_BY_KEY: dict[str, Star] = {}
for _star in BRIGHT_STARS.values():
    _BY_KEY[f"hr{_star.hr}"] = _star
    if _star.name != _star.bayer:
        _BY_KEY[_slug(_star.name)] = _star
del _star


def find_star(key: str | int) -> Star | None:
    """Look a star up by proper name (any case, spaces or hyphens), ``hr2491`` or 2491."""
    if isinstance(key, int):
        return BRIGHT_STARS.get(key)
    text = key.strip()
    if text.isdigit():
        return BRIGHT_STARS.get(int(text))
    return _BY_KEY.get(_slug(text.replace("-", " ")))


def star_keys() -> list[str]:
    return sorted(_BY_KEY)


__all__ = ["BSC5_REFERENCE", "BRIGHT_STARS", "Star", "find_star", "star_key", "star_keys"]
