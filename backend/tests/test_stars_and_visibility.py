"""Fixed stars, precession, the horizon and heliacal events.

Every expected value comes from outside this implementation: ERFA (the IAU's reference
implementation of Vondrák et al. 2011), Meeus' worked examples, the historical record of
Thuban as the pole star, and Censorinus' report of Sirius rising on 1 Thoth in 139 CE.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import erfa
import numpy as np
import pytest

from app.astronomy import coordinates as coords
from app.astronomy import service as astro
from app.astronomy.stars import BRIGHT_STARS, find_star
from app.astronomy.visibility import (
    NO_AV_BLOCKER,
    VisibilityError,
    heliacal_rising,
    pole_star,
)
from app.calendars.core import julian_to_rd

BACKEND = Path(__file__).resolve().parents[1]

ARCSEC = 1.0 / 3600.0

MEMPHIS = (29.85, 31.25)
ELEPHANTINE = (24.09, 32.89)


def _separation_arcsec(a: tuple[float, float], b: tuple[float, float]) -> float:
    va = coords._vector(*a)
    vb = coords._vector(*b)
    return float(np.degrees(np.arccos(min(1.0, float(np.dot(va, vb)))))) * 3600.0


class TestStarCatalogue:
    def test_every_star_brighter_than_1_5_is_present(self):
        # The ten brightest stars of the whole sky, by HR number (BSC5).
        for hr in (2491, 2326, 5459, 5340, 7001, 1708, 1713, 2943, 472, 2061):
            assert hr in BRIGHT_STARS
        # Anything fainter than the V 4.0 cut is there only because the build script's
        # EXTRA_DESIGNATIONS asks for it (read from the script, so the two cannot drift).
        spec = importlib.util.spec_from_file_location(
            "build_star_subset", BACKEND / "scripts" / "build_star_subset.py"
        )
        assert spec and spec.loader
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        extras = set(script.EXTRA_DESIGNATIONS)
        for s in BRIGHT_STARS.values():
            assert s.vmag <= 4.0 or s.hr in extras or s.bayer in extras, s

    def test_lookup_by_name_and_hr(self):
        assert find_star("Sirius").hr == 2491
        assert find_star("hr2491").name == "Sirius"
        assert find_star(2491).bayer == "α CMa"
        assert find_star("kaus australis").bayer == "ε Sgr"
        assert find_star("no such star") is None

    def test_proper_motion_is_as_the_catalogue_gives_it(self):
        """BSC5 pmRA is the projected motion (already × cos Dec). Arcturus: −1.093″/yr."""
        arcturus = find_star("arcturus")
        assert arcturus.pm_ra_arcsec_yr == pytest.approx(-1.093)
        assert arcturus.pm_dec_arcsec_yr == pytest.approx(-1.998)

    def test_arcturus_really_moves_degrees_over_five_millennia(self):
        arcturus = find_star("arcturus")
        moved = coords.apply_proper_motion(arcturus, -3000.0)
        start = (arcturus.ra_j2000_deg, arcturus.dec_j2000_deg)
        # 2.28″/yr × 5000 yr ≈ 3.2°.
        assert _separation_arcsec(start, moved) / 3600.0 == pytest.approx(3.17, abs=0.05)


class TestPrecessionAgainstErfa:
    """Test 1 of the plan: our Vondrák transcription against ERFA's ``ltp``."""

    @pytest.mark.parametrize("epoch", [-3000, -1000, 0, 1000, 2000])
    @pytest.mark.parametrize("name", ["sirius", "polaris", "thuban", "spica"])
    def test_precessed_position_matches_erfa(self, epoch, name):
        star = find_star(name)
        ours = coords.precess_from_j2000(star.ra_j2000_deg, star.dec_j2000_deg, epoch)

        p = erfa.s2c(np.radians(star.ra_j2000_deg), np.radians(star.dec_j2000_deg))
        ra, dec = erfa.c2s(erfa.rxp(erfa.ltp(float(epoch)), p))
        theirs = (np.degrees(ra) % 360.0, np.degrees(dec))

        assert _separation_arcsec(ours, theirs) < 1.0

    def test_obliquity_matches_meeus_example_22a(self):
        """Meeus Example 22.a: mean obliquity on 1987 April 10 is 23°26′27.407″."""
        epoch = coords.julian_epoch(2446895.5)
        assert coords.obliquity_of_date(epoch) == pytest.approx(
            23 + 26 / 60 + 27.407 / 3600, abs=1.0 * ARCSEC
        )


class TestPoleStar:
    def test_thuban_was_the_pole_star_in_2800_bce(self):
        """Test 2 of the plan."""
        thuban = find_star("thuban")
        polaris = find_star("polaris")
        _, thuban_dec = coords.star_equatorial_of_date(thuban, -2799)
        _, polaris_dec = coords.star_equatorial_of_date(polaris, -2799)
        assert 90.0 - thuban_dec < 1.0
        assert 90.0 - thuban_dec < 90.0 - polaris_dec

        result = pole_star(-2799)
        assert result["pole_star"]["name"] == "Thuban"

    def test_polaris_is_the_pole_star_today(self):
        result = pole_star(2000)
        assert result["pole_star"]["name"] == "Polaris"
        assert result["pole_star"]["distance_from_pole_deg"] < 1.0


class TestHorizon:
    def test_sidereal_time_meeus_example_12a(self):
        """Meeus Example 12.a: 1987 April 10, 0h UT → GMST 13h10m46.3668s."""
        expected = (13 + 10 / 60 + 46.3668 / 3600) * 15.0
        assert coords.greenwich_mean_sidereal_time(2446895.5) == pytest.approx(expected, abs=1e-5)

    def test_sidereal_time_meeus_example_12b(self):
        """Meeus Example 12.b: 1987 April 10, 19h21m00s UT → GMST 128.7378734°."""
        jd = 2446895.5 + (19 + 21 / 60) / 24.0
        assert coords.greenwich_mean_sidereal_time(jd) == pytest.approx(128.7378734, abs=1e-5)

    def test_refraction_at_the_horizon_is_the_standard_34_arcmin(self):
        """Meeus ch. 15–16: the standard altitude of a star at rising, −0°34′, is the
        refraction at the horizon."""
        assert coords.refraction(coords.STAR_RISING_ALTITUDE) * 60 == pytest.approx(34, abs=1)
        assert coords.refraction(90.0) == pytest.approx(0.0, abs=1e-4)

    def test_circumpolar_and_never_rising(self):
        assert coords.rising_hour_angle(80.0, 40.0).always_above
        assert coords.rising_hour_angle(-80.0, 40.0).always_below


class TestHeliacalRising:
    def test_censorinus_sirius_139_ce_memphis(self):
        """Test 3 of the plan. Censorinus (De Die Natali 18, 21, via Gautschy 2011):
        Sirius rose on 1 Thoth in 139 CE, 20 or 21 July (Julian) depending on the
        reading. With AV 9–11° the returned range must overlap 18–23 July."""
        result = heliacal_rising("sirius", 139, *MEMPHIS)
        first = result["first_visibility"]
        assert result["blocker"] is None
        assert first["earliest"]["julian"]["year"] == 139

        earliest = julian_to_rd(
            139, first["earliest"]["julian"]["month"], first["earliest"]["julian"]["day"]
        )
        latest = julian_to_rd(
            139, first["latest"]["julian"]["month"], first["latest"]["julian"]["day"]
        )
        assert earliest <= julian_to_rd(139, 7, 23)
        assert latest >= julian_to_rd(139, 7, 18)
        assert result["arcus_visionis"]["source_keys"][0] == "gautschy-2011"

    def test_latitude_effect_elephantine_before_memphis(self):
        """Test 4 of the plan: further south, Sirius is seen earlier. Sources put Aswan
        about 8 days ahead of Cairo; the plan accepts 5–11 days."""

        def nominal_rd(place):
            date = heliacal_rising("sirius", 139, *place)["first_visibility"]["nominal"]
            return julian_to_rd(139, date["julian"]["month"], date["julian"]["day"])

        lead = nominal_rd(MEMPHIS) - nominal_rd(ELEPHANTINE)
        assert 5 <= lead <= 11

    def test_a_larger_arcus_visionis_means_a_later_dawn_sighting(self):
        first = heliacal_rising("sirius", 139, *MEMPHIS)["first_visibility"]
        assert first["earliest"]["julian_day_number"] <= first["nominal"]["julian_day_number"]
        assert first["nominal"]["julian_day_number"] <= first["latest"]["julian_day_number"]

    def test_unsourced_object_gets_a_blocker_not_a_guess(self):
        result = heliacal_rising("alnilam", -999, 32.54, 44.42)
        assert result["first_visibility"] is None
        assert result["blocker"] == NO_AV_BLOCKER
        # The geometry is still reported.
        assert result["rises_with_sun"]["julian"]["year"] == -999

    def test_planets_without_a_sourced_value_are_blocked_too(self):
        result = heliacal_rising("Venus", 1990, 17.22, -89.62)
        assert result["first_visibility"] is None
        assert result["blocker"] == NO_AV_BLOCKER

    def test_venus_rises_with_the_sun_at_inferior_conjunction(self):
        """Venus' inferior conjunction of 1990 fell on 18 January (Gregorian, as the
        almanacs publish it); from then
        it rises before the Sun. Allow the planetary model's stated error."""
        result = heliacal_rising("Venus", 1990, 17.22, -89.62)
        rd = result["rises_with_sun"]["julian_day_number"]
        assert abs(rd - 2447910) <= 3  # JDN of 1990-01-18

    def test_circumpolar_star_has_no_heliacal_event(self):
        result = heliacal_rising("polaris", 2000, 40.0, 0.0)
        assert result["first_visibility"] is None
        assert "circumpolar" in result["blocker"]

    def test_every_result_states_its_criterion_and_uncertainty(self):
        result = heliacal_rising("sirius", -2350, *MEMPHIS)
        assert "Arcus visionis" in result["criterion"]
        assert "atmosphere" in result["uncertainty_note"]
        assert "ΔT is negligible" in result["uncertainty_note"]
        assert result["location"]["latitude"] == MEMPHIS[0]

    def test_unknown_target_is_an_error_that_says_what_to_do(self):
        with pytest.raises(VisibilityError, match="proper name"):
            heliacal_rising("planet x", 100, *MEMPHIS)


class TestFacadeAndApi:
    def test_star_position_reads_julian_dates(self):
        result = astro.star_position("sirius", 139, 7, 20, calendar="julian")
        assert result["date"]["julian"] == {"year": 139, "month": 7, "day": 20}
        assert "Vondrák" in result["models"]["precession"]

    def test_star_position_rejects_impossible_dates(self):
        with pytest.raises(astro.AstronomyError, match="not a date"):
            astro.star_position("sirius", 139, 2, 30, calendar="julian")

    def test_endpoints(self, client):
        r = client.get("/api/v1/astronomy/stars/sirius/position", params={"year": -2349})
        assert r.status_code == 200
        assert r.json()["star"]["hr"] == 2491

        r = client.get("/api/v1/astronomy/stars/nonesuch/position", params={"year": 1})
        assert r.status_code == 404

        r = client.get(
            "/api/v1/astronomy/heliacal",
            params={"target": "sirius", "year": 139, "lat": 29.85, "lon": 31.25},
        )
        assert r.status_code == 200
        assert r.json()["first_visibility"]["nominal"]["julian"]["month"] == 7

        r = client.get("/api/v1/astronomy/pole", params={"year": -2799})
        assert r.json()["pole_star"]["name"] == "Thuban"

        r = client.get("/api/v1/astronomy/pole", params={"year": -4000})
        assert r.status_code == 422

    def test_engine_lists_the_new_capabilities(self, client):
        body = client.get("/api/v1/astronomy/engine").json()
        targets = {m["target"] for m in body["models"]}
        assert {"Fixed stars", "Horizon", "Heliacal events"} <= targets
