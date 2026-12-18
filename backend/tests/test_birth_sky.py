"""Birth Sky: external anchors, gating, privacy.

The astronomy is checked against published events, not against itself:

- The Maya calendar against the date the Long Count reached 13.0.0.0.0.
- The nakṣatra and lodge placement against two lunar occultations published by the
  International Occultation Timing Association (IOTA). During an occultation the
  Moon covers the star, so the Moon *must* be in that star's nakṣatra and lodge. A
  placement bug that put it one division off would fail here and pass every
  self-consistency check.
- The sixty-day count against the worked examples in the sexagenary-cycle reference.
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import func, select

from app.astronomy.timescales import jd_from_gregorian
from app.calendars.core import (
    chinese_sexagenary_day,
    gregorian_to_rd,
    julian_to_rd,
    rd_to_mayan_haab,
    rd_to_mayan_long_count,
    rd_to_mayan_tzolkin,
)
from app.db.models import Base
from app.db.models.user import Role, Tier
from app.knowledge.astromyth import _hr
from app.services import birth_sky as service
from app.services.entitlements import (
    BIRTH_SKY_FREE_PANELS,
    BIRTH_SKY_PANELS,
    birth_sky_panels_unlocked,
)

URL = "/api/v1/birth-sky"
ALL = frozenset(BIRTH_SKY_PANELS)


# ======================================================================================
# External anchors
# ======================================================================================


class TestCalendarAnchors:
    def test_the_long_count_turned_13_baktun_on_21_december_2012(self):
        """13.0.0.0.0 4 Ajaw 3 K'ank'in = 21 December 2012 under the GMT correlation
        (584283). Wikipedia, "Mesoamerican Long Count calendar", correlation table
        (13.0.0.0.0, Fri, Dec 21, 2012, JDN 2,456,283), retrieved December 2026. The
        engine spells the day and month names in the older orthography: Ahau, Kankin."""
        rd = gregorian_to_rd(2012, 12, 21)
        assert rd_to_mayan_long_count(rd) == (13, 0, 0, 0, 0)
        assert rd_to_mayan_tzolkin(rd) == (4, "Ahau")
        assert rd_to_mayan_haab(rd) == (3, "Kankin")

    def test_the_maya_panel_states_that_date(self):
        result = service.birth_sky(date(2012, 12, 21), "12:00", 0, ALL, BIRTH_SKY_FREE_PANELS)
        maya = next(p for p in result["panels"] if p["key"] == "maya")
        assert "13.0.0.0.0" in maya["items"][0]["text"]
        assert "4 Ahau 3 Kankin" in maya["items"][0]["text"]

    @pytest.mark.parametrize(
        "rd, hanzi",
        [
            # Worked examples in Wikipedia, "Sexagenary cycle", section on days
            # (algorithm for mental calculation), retrieved December 2026.
            (gregorian_to_rd(1949, 10, 1), "甲子"),
            (gregorian_to_rd(1912, 2, 18), "甲子"),
            # 22 February 720 BCE (Julian), the Chunqiu eclipse day, 己巳.
            (julian_to_rd(-719, 2, 22), "己巳"),
        ],
    )
    def test_the_sixty_day_count_matches_published_examples(self, rd, hanzi):
        assert chinese_sexagenary_day(rd)["hanzi"] == hanzi


class TestOccultationAnchors:
    def test_the_moon_covering_aldebaran_is_in_rohini_and_the_net(self):
        """IOTA: grazing occultation of Aldebaran observed from Mississauga, Ontario,
        2017 March 5 UT (4 March local). Dunham, D. W., "Lunar Grazing Occultation Maps
        for North America for 2024", occultations.org/publications/rasc/2024/nam24grz.htm.

        Aldebaran (α Tau) is the junction star of Rohiṇī and lies in the lodge Bì 畢,
        whose determinative ε Tau it follows by about 2° of right ascension."""
        jd = jd_from_gregorian(2017, 3, 5, 2.0)
        moon_lon = service.body_longitude("Moon", jd)
        moon_ra = service.body_radec("Moon", jd)[0]
        assert service.naksatra_place(moon_lon, jd).key == "Rohiṇī"
        assert service.lodge_place(moon_ra, jd).key == "畢 Bì"
        # The geocentric Moon is within a degree of the star, as an occultation needs.
        assert abs(moon_lon - service.star_longitude(_hr("α Tau"), jd)) < 1.5

    def test_the_moon_covering_spica_is_in_citra(self):
        """IOTA: occultation and grazing occultation of Spica, 2024 November 27, central
        graze about 10h54m UT. Dunham, D. W., Riedel, E. & Breit, D., "Occultation and
        Spectacular Graze of Spica, 2024 November 27",
        occultations.org/publications/rasc/2024/20241127Spica.htm, and the graze limit
        file 20241127SpicaSlimit.txt.

        Only the nakṣatra is asserted. Spica is itself the determinative star that
        *opens* the lodge Jiǎo 角, and the geocentric Moon sits 0.6° short of it in right
        ascension (parallax puts the Moon on the star for observers in North America).
        Either neighbouring lodge is then a correct geocentric answer, so asserting one
        would test the parallax, not the lodge logic."""
        jd = jd_from_gregorian(2024, 11, 27, 10 + 54 / 60)
        moon_lon = service.body_longitude("Moon", jd)
        assert service.naksatra_place(moon_lon, jd).key == "Citrā"
        assert abs(moon_lon - service.star_longitude(_hr("α Vir"), jd)) < 1.5
        # Spica's own lodge is the one it opens.
        assert service.lodge_place(service.star_radec(_hr("α Vir"), jd)[0], jd).key == "角 Jiǎo"


# ======================================================================================
# What the service says
# ======================================================================================


class TestPanels:
    def test_every_item_is_typed_and_every_calculation_names_its_engine(self):
        result = service.birth_sky(date(1990, 10, 4), "12:00", 0, ALL, BIRTH_SKY_FREE_PANELS)
        assert [p["key"] for p in result["panels"]] == list(BIRTH_SKY_PANELS)
        for panel in result["panels"]:
            assert panel["items"], panel["key"]
            for item in panel["items"]:
                assert item["claim_type"] in {service.CALCULATION, service.STORY}
                if item["claim_type"] == service.CALCULATION:
                    assert item["engine"] == service.ENGINE_NAME
                else:
                    assert item["citations"], item
                    assert item["reviewed"] is False

    def test_public_copy_has_no_em_dashes(self):
        result = service.birth_sky(date(1990, 10, 4), None, 120, ALL, BIRTH_SKY_FREE_PANELS)
        for panel in result["panels"]:
            for item in panel["items"]:
                assert "—" not in item["text"], item["text"]

    def test_no_dawn_appearance_is_given_without_a_sourced_value(self):
        """Sirius has a published arcus visionis; the Pleiades and Venus do not."""
        result = service.birth_sky(date(1990, 10, 4), "12:00", 0, ALL, BIRTH_SKY_FREE_PANELS)
        greek = next(p for p in result["panels"] if p["key"] == "greco_roman")
        hesiod = greek["items"][1]
        assert hesiod["arcus_visionis_sources"] == ["gautschy-2011", "dejong-2006"]
        assert "Pleiades' dawn rising" in hesiod["text"] and "is not computed" in hesiod["text"]
        maya = next(p for p in result["panels"] if p["key"] == "maya")
        assert maya["items"][1]["blocker"]

    def test_without_a_time_the_moon_is_read_at_both_ends_of_the_day(self):
        moment = service.build_moment(date(1990, 10, 4), None, -300)
        assert len(moment.instants) == 2
        assert moment.instants[1] - moment.instants[0] == pytest.approx(1439 / 1440)

    def test_a_day_on_which_the_moon_changes_nakshatra_is_shown_as_a_range(self):
        """The Moon moves about 13° a day and a nakṣatra is about 13° wide, so most days
        cross a boundary. Find one in a month and check it is reported as a range."""
        for day in range(1, 29):
            result = service.birth_sky(
                date(1990, 10, day), None, 0, frozenset({"vedic"}), frozenset()
            )
            vedic = next(p for p in result["panels"] if p["key"] == "vedic")
            if vedic["items"][0]["is_range"]:
                assert "moves during the day from" in vedic["items"][0]["text"]
                return
        pytest.fail("No range found in a month; the range logic is not running.")

    def test_years_outside_the_range_are_refused_with_a_reason(self):
        with pytest.raises(service.BirthSkyError, match="between the years 1000 and 3000"):
            service.build_moment(date(999, 1, 1), None, 0)


# ======================================================================================
# Gating, in the style of test_billing.py: each reader asserted independently
# ======================================================================================


def _post(client, headers=None, **body):
    payload = {"date": "1990-10-04", "local_time": "12:00", "utc_offset_minutes": 0, **body}
    return client.post(URL, json=payload, headers=headers or {})


def _open(response) -> list[str]:
    return [p["key"] for p in response.json()["panels"] if not p["locked"]]


class TestGating:
    def test_anonymous_readers_see_the_babylonian_panel_only(self, client):
        response = _post(client)
        assert response.status_code == 200
        assert _open(response) == ["babylonian"]

    def test_free_accounts_see_the_babylonian_panel_only(self, client, auth_headers):
        headers, user = auth_headers()
        assert user.tier is Tier.FREE
        assert _open(_post(client, headers)) == ["babylonian"]

    @pytest.mark.parametrize("tier", [Tier.PAID, Tier.BYOK])
    def test_paid_accounts_see_all_six(self, client, auth_headers, db, tier):
        headers, user = auth_headers()
        db.merge(user).tier = tier
        db.commit()
        assert _open(_post(client, headers)) == list(BIRTH_SKY_PANELS)

    def test_an_admin_on_the_free_tier_sees_all_six(self, client, auth_headers):
        headers, admin = auth_headers(Role.ADMIN)
        assert admin.tier is Tier.FREE
        assert _open(_post(client, headers)) == list(BIRTH_SKY_PANELS)

    def test_the_function_answers_the_same_as_the_route(self, user_factory):
        assert birth_sky_panels_unlocked(None) == BIRTH_SKY_FREE_PANELS
        assert birth_sky_panels_unlocked(user_factory()) == BIRTH_SKY_FREE_PANELS
        assert birth_sky_panels_unlocked(user_factory(role=Role.ADMIN)) == ALL

    def test_locking_is_not_deletion(self, client):
        """Every panel keeps its key, label, home and order; only the items go."""
        panels = _post(client).json()["panels"]
        assert [p["key"] for p in panels] == list(BIRTH_SKY_PANELS)
        for panel in panels:
            assert panel["label"] and panel["home"]
            if panel["locked"]:
                assert panel["items"] == []
                assert panel["status"] == "locked"
        assert panels[0]["status"] == "free"

    def test_an_unlocked_paid_panel_is_marked_paid(self, client, auth_headers):
        headers, _ = auth_headers(Role.ADMIN)
        statuses = [p["status"] for p in _post(client, headers).json()["panels"]]
        assert statuses == ["free", "paid", "paid", "paid", "paid", "paid"]


# ======================================================================================
# Privacy: nothing is kept
# ======================================================================================


class TestPrivacy:
    def _row_counts(self, db) -> dict[str, int]:
        db.expire_all()
        return {
            table.name: db.execute(select(func.count()).select_from(table)).scalar_one()
            for table in Base.metadata.sorted_tables
        }

    def test_a_request_writes_no_row_anywhere(self, client, db, auth_headers):
        headers, _ = auth_headers()
        before = self._row_counts(db)
        assert _post(client).status_code == 200
        assert _post(client, headers, local_time=None, utc_offset_minutes=-300).status_code == 200
        assert self._row_counts(db) == before

    def test_bad_input_is_refused_with_a_reason(self, client):
        assert _post(client, date="0999-01-01").status_code == 422
        assert _post(client, local_time="25:00").status_code == 422
        assert _post(client, utc_offset_minutes=900).status_code == 422
