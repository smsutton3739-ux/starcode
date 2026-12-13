"""Astromythology: what six traditions called the same stars, and what they told about them.

Curated data as code (decision D2 of ``docs/prompts/astromythology-prompt.md``): pure, no
I/O, no configuration, so it is testable and diffable like the astronomy engine it sits
beside. The frontend reads a JSON export of it (``scripts/export_astromyth.py``); the
analysis pipeline imports it directly.

**The bibliography is a closed list.** Every citation key below resolves to an entry in
``BIBLIOGRAPHY`` or to a slug of the existing seed corpus (``CORPUS_SOURCE_KEYS``). If a
statement is not supported by one of them it is not here, and the gap is recorded
instead: a cell with ``status="none_attested"`` is a correct result, not a missing one.

**Two honesty flags, never merged** (decision D3):

* A citation's presence means "this work exists and is in our bibliography".
* ``reviewed`` means "a person has checked this summary against that work". Every entry
  in this file was written without the sources open, from the cell descriptions in the
  build plan, so every ``reviewed`` is ``False`` and the UI says so. Only a human sets it
  to ``True``, after checking.

**Claim types** (decision D1): an identification of stars with a name is a
``scholarly_interpretation``; an account (a story, a ritual use) is a
``traditional_interpretation``; anything computed is an ``astronomical_calculation``.

**Figure lines** are drawn only across stars the identification itself names. Where a
tradition's own figure (a wagon, a bear, a bull's foreleg) is not reconstructed from a
source, ``figure_basis`` says that the lines join the member stars and nothing more.

Copy rule for every user-facing string: plain sentences, no em dashes. Tested.
"""

from __future__ import annotations

from typing import Any

from app.astronomy.stars import BRIGHT_STARS


def _hr(designation: str) -> int:
    """HR number of the brightest catalogue star carrying this designation.

    Resolved from the star table rather than typed by hand, so a typo fails at import
    instead of drawing a line to the wrong star.
    """
    matches = [s for s in BRIGHT_STARS.values() if s.bayer == designation]
    if not matches:
        raise KeyError(
            f"{designation!r} is not in the star subset. Add it to EXTRA_DESIGNATIONS in "
            "scripts/build_star_subset.py and re-run that script."
        )
    return min(matches, key=lambda s: s.vmag).hr


# --------------------------------------------------------------------------------------
# Bibliography (closed list: exactly the table in the build plan)
# --------------------------------------------------------------------------------------

BIBLIOGRAPHY: dict[str, dict[str, Any]] = {
    "hunger-steele-2019": {
        "citation_text": (
            "Hunger, H. & Steele, J. M., The Babylonian Astronomical Compendium MUL.APIN, "
            "Routledge, 2019"
        ),
        "authors": ["Hermann Hunger", "John M. Steele"],
        "year": 2019,
        "publication": "Routledge",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": (
            "Primary authority for Babylonian identifications. MUL.APIN was composed "
            "before the 8th century BCE. Some catalogues date the first printing 2018."
        ),
    },
    "white-2014": {
        "citation_text": "White, G., Babylonian Star-lore, 3rd ed., Solaria Publications, 2014",
        "authors": ["Gavin White"],
        "year": 2014,
        "publication": "Solaria Publications",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": (
            "Independent author, not peer reviewed. Used for figure shapes and myth links; "
            "identifications follow hunger-steele-2019."
        ),
    },
    "hard-2015": {
        "citation_text": (
            "Hard, R. (trans.), Eratosthenes and Hyginus: Constellation Myths, with "
            "Aratus's Phaenomena, Oxford World's Classics, 2015"
        ),
        "authors": ["Robin Hard"],
        "year": 2015,
        "publication": "Oxford University Press (Oxford World's Classics)",
        "url": None,
        "public_domain": False,
        "kind": "primary_translation",
        "note": "Greek catasterisms.",
    },
    "evelyn-white-1914": {
        "citation_text": "Hesiod, Works and Days, trans. H. G. Evelyn-White, Loeb, 1914",
        "authors": ["Hesiod", "Hugh G. Evelyn-White"],
        "year": 1914,
        "publication": "Loeb Classical Library",
        # The public-domain text, used to check the one quotation taken from it.
        "url": "https://www.gutenberg.org/ebooks/348",
        "public_domain": True,
        "kind": "primary_translation",
        "note": "Pleiades rising and setting as farming markers (Works and Days 383 ff.).",
    },
    "mair-1921": {
        "citation_text": "Aratus, Phaenomena, trans. G. R. Mair, Loeb, 1921",
        "authors": ["Aratus", "G. R. Mair"],
        "year": 1921,
        "publication": "Loeb Classical Library",
        "url": None,
        "public_domain": True,
        "kind": "primary_translation",
        "note": "",
    },
    "quack-2018": {
        "citation_text": (
            "Quack, J. F., 'Astronomy in Ancient Egypt', in J. Scarborough (ed.), The "
            "Oxford Handbook of Science and Medicine in the Classical World, 2018, "
            "pp. 61–70"
        ),
        "authors": ["Joachim Friedrich Quack"],
        "year": 2018,
        "publication": "The Oxford Handbook of Science and Medicine in the Classical World",
        "url": "https://archiv.ub.uni-heidelberg.de/propylaeumdok/5336/",
        "public_domain": False,
        "kind": "scholarly",
        "note": (
            "Orion as Osiris, Sirius as Isis, the Big Dipper as Seth. Volume details from "
            "the repository record (doi:10.11588/propylaeumdok.00005336), not yet checked "
            "against the PDF's first page, which refused automated access."
        ),
    },
    "aea-db": {
        "citation_text": (
            "Ancient Egyptian Astronomy database, companion to Neugebauer & Parker, "
            "Egyptian Astronomical Texts, 1960–69"
        ),
        "authors": [],
        "year": None,
        "publication": "McMaster University",
        "url": "https://aea.mcmaster.ca",
        "public_domain": False,
        "kind": "reference_db",
        "note": "",
    },
    "allen-2005": {
        "citation_text": "Allen, J. P., The Ancient Egyptian Pyramid Texts, SBL, 2005",
        "authors": ["James P. Allen"],
        "year": 2005,
        "publication": "Society of Biblical Literature",
        "url": None,
        "public_domain": False,
        "kind": "primary_translation",
        "note": "",
    },
    "gautschy-2011": {
        "citation_text": (
            "Gautschy, R., 'Der Stern Sirius im Alten Ägypten', ZÄS 138 (2011), from p. 116"
        ),
        "authors": ["Rita Gautschy"],
        "year": 2011,
        "publication": "Zeitschrift für Ägyptische Sprache und Altertumskunde 138",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Arcus visionis of Sirius about 10°, plausible 9–11°.",
    },
    "dejong-2006": {
        "citation_text": (
            "de Jong, T., 'The Heliacal Rising of Sirius', in Hornung, Krauss & Warburton "
            "(eds.), Ancient Egyptian Chronology, Brill, 2006, pp. 432–438"
        ),
        "authors": ["Teije de Jong"],
        "year": 2006,
        "publication": "Ancient Egyptian Chronology (Brill)",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Ptolemy's implied arcus visionis for Sirius about 11°.",
    },
    "censorinus": {
        "citation_text": "Censorinus, De Die Natali (238 CE), chs. 18 and 21",
        "authors": ["Censorinus"],
        "year": 238,
        "publication": None,
        "url": None,
        "public_domain": True,
        "kind": "primary_translation",
        "note": (
            "Sirius rising on 1 Thoth in 139 CE (20 or 21 July Julian, depending on the "
            "reading). Public domain in the Latin."
        ),
    },
    "schoch-1924": {
        "citation_text": (
            'Schoch, C., \'The "Arcus Visionis" of the Planets in the Babylonian '
            "Observations', MNRAS 84 (1924) 731"
        ),
        "authors": ["Carl Schoch"],
        "year": 1924,
        "publication": "Monthly Notices of the Royal Astronomical Society 84",
        "url": "https://ui.adsabs.harvard.edu/abs/1924MNRAS..84..731S",
        "public_domain": False,
        "kind": "scholarly",
        "note": "Source for planetary arcus visionis values (not yet transcribed).",
    },
    "schaefer-ae25": {
        "citation_text": (
            "Schaefer, B. E., 'Heliacal Rising: Definitions, Calculations, and Some Specific "
            "Cases', Archaeoastronomy & Ethnoastronomy News 25"
        ),
        "authors": ["Bradley E. Schaefer"],
        "year": None,
        "publication": "Archaeoastronomy & Ethnoastronomy News 25",
        "url": "https://terpconnect.umd.edu/~tlaloc/archastro/ae25.html",
        "public_domain": False,
        "kind": "scholarly",
        "note": "Definitions.",
    },
    "robinson-ucl": {
        "citation_text": (
            "Robinson, M., 'Ardua et Astra: On the Calculation of the Dates of the Rising "
            "and Setting of Stars', Classical Philology (accepted 2007)"
        ),
        "authors": ["Matthew Robinson"],
        "year": 2007,
        "publication": "Classical Philology",
        "url": "https://discovery-pp.ucl.ac.uk/4840/1/4840.pdf",
        "public_domain": False,
        "kind": "scholarly",
        "note": "Terminology table; may give per-magnitude values.",
    },
    "vondrak-2011": {
        "citation_text": (
            "Vondrák, J., Capitaine, N. & Wallace, P., 'New precession expressions, valid "
            "for long time intervals', A&A 534 (2011) A22"
        ),
        "authors": ["Jan Vondrák", "Nicole Capitaine", "Patrick Wallace"],
        "year": 2011,
        "publication": "Astronomy & Astrophysics 534",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Precession model implemented in app/astronomy/coordinates.py.",
    },
    "bsc5": {
        "citation_text": (
            "Hoffleit, D. & Warren, W. H., The Bright Star Catalogue, 5th Revised Ed., 1991, "
            "VizieR V/50"
        ),
        "authors": ["Dorrit Hoffleit", "Wayne H. Warren Jr."],
        "year": 1991,
        "publication": "NASA Astronomical Data Center",
        "url": None,
        "public_domain": False,
        "kind": "reference_db",
        "note": "Star positions and proper motions. NASA HEASARC lists it as public access.",
    },
    "keith-1920": {
        "citation_text": (
            "Keith, A. B. (trans.), Rigveda Brahmanas: The Aitareya and Kauṣītaki "
            "Brāhmaṇas, Harvard Oriental Series 25, 1920"
        ),
        "authors": ["Arthur Berriedale Keith"],
        "year": 1920,
        "publication": "Harvard Oriental Series 25",
        "url": None,
        "public_domain": True,
        "kind": "primary_translation",
        "note": "Aitareya Brāhmaṇa 3.33: Prajāpati as a stag pierced by an archer. PD (US).",
    },
    "eggeling-1882": {
        "citation_text": (
            "Eggeling, J. (trans.), The Śatapatha-Brāhmaṇa, Part I, Sacred Books of the "
            "East 12, 1882"
        ),
        "authors": ["Julius Eggeling"],
        "year": 1882,
        "publication": "Sacred Books of the East 12",
        "url": None,
        "public_domain": True,
        "kind": "primary_translation",
        "note": (
            "ŚB 2.1.2: the Kṛttikās do not swerve from the east; Mṛgaśiras as Prajāpati's "
            "head; the three-jointed arrow."
        ),
    },
    "witzel-1999": {
        "citation_text": (
            "Witzel, M., 'The Pleiades and the Bears viewed from inside the Vedic texts', "
            "Electronic Journal of Vedic Studies 5(2) (1999) 17–26"
        ),
        "authors": ["Michael Witzel"],
        "year": 1999,
        "publication": "Electronic Journal of Vedic Studies 5(2)",
        "url": "https://doi.org/10.11588/ejvs.1999.2.1513",
        "public_domain": False,
        "kind": "scholarly",
        "note": "Free to read.",
    },
    "macdonell-keith-1912": {
        "citation_text": (
            "Macdonell, A. A. & Keith, A. B., Vedic Index of Names and Subjects, 1912, "
            "s.v. nakṣatra"
        ),
        "authors": ["Arthur Anthony Macdonell", "Arthur Berriedale Keith"],
        "year": 1912,
        "publication": None,
        "url": None,
        "public_domain": True,
        "kind": "scholarly",
        "note": "",
    },
    "sun-kistemaker-1997": {
        "citation_text": (
            "Sun Xiaochun & Kistemaker, J., The Chinese Sky during the Han: Constellating "
            "Stars and Society, Brill (Sinica Leidensia 38), 1997"
        ),
        "authors": ["Sun Xiaochun", "Jacob Kistemaker"],
        "year": 1997,
        "publication": "Brill (Sinica Leidensia 38)",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Lodges and determinative stars; maps drawn for 100 BCE.",
    },
    "pankenier-2013": {
        "citation_text": (
            "Pankenier, D. W., Astrology and Cosmology in Early China: Conforming Earth to "
            "Heaven, CUP, 2013"
        ),
        "authors": ["David W. Pankenier"],
        "year": 2013,
        "publication": "Cambridge University Press",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": ("Appendix translates the Tianguan shu; ch. 13 'The sky river and cosmography'."),
    },
    "pankenier-2023": {
        "citation_text": (
            "Pankenier, D. W., 'A Legendary Sibling Rivalry and Competing Astral Traditions "
            "in Early China', Asia Major 3rd ser. 36.1 (2023) 137–193"
        ),
        "authors": ["David W. Pankenier"],
        "year": 2023,
        "publication": "Asia Major, 3rd series, 36.1",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Shen and Shang.",
    },
    "legge-1871": {
        "citation_text": ("Legge, J. (trans.), The She King, The Chinese Classics vol. IV, 1871"),
        "authors": ["James Legge"],
        "year": 1871,
        "publication": "The Chinese Classics, vol. IV",
        "url": None,
        "public_domain": True,
        "kind": "primary_translation",
        "note": "Mao 203 'Da Dong': the Weaving Maid and the Ox, with no love story.",
    },
    "milbrath-1999": {
        "citation_text": (
            "Milbrath, S., Star Gods of the Maya: Astronomy in Art, Folklore, and "
            "Calendars, University of Texas Press, 1999"
        ),
        "authors": ["Susan Milbrath"],
        "year": 1999,
        "publication": "University of Texas Press",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "Standard reference. Ch. 7 covers stars and the Milky Way.",
    },
    "tedlock-1996": {
        "citation_text": "Tedlock, D. (trans.), Popol Vuh, rev. ed., Simon & Schuster, 1996",
        "authors": ["Dennis Tedlock"],
        "year": 1996,
        "publication": "Simon & Schuster",
        "url": None,
        "public_domain": False,
        "kind": "primary_translation",
        "note": "Seven Macaw as the Big Dipper (modern K'iche'); hearthstones in Orion.",
    },
    "freidel-schele-parker-1993": {
        "citation_text": (
            "Freidel, D., Schele, L. & Parker, J., Maya Cosmos, William Morrow, 1993"
        ),
        "authors": ["David Freidel", "Linda Schele", "Joy Parker"],
        "year": 1993,
        "publication": "William Morrow",
        "url": None,
        "public_domain": False,
        "kind": "scholarly",
        "note": "",
    },
    "schele-villela": {
        "citation_text": (
            "Schele, L. & Villela, K. D., 'Creation, Cosmos, and the Imagery of Palenque "
            "and Copan', PARI"
        ),
        "authors": ["Linda Schele", "Khristaan D. Villela"],
        "year": None,
        "publication": "Pre-Columbian Art Research Institute",
        "url": "https://mesoweb.org/pari/publications/RT10/Creation.pdf",
        "public_domain": False,
        "kind": "scholarly",
        "note": (
            "Traces the hearthstone identification to D. Tedlock (1985) and K'iche' usage. "
            "Free to read."
        ),
    },
}

#: Existing seed-corpus works this module cites by slug, not duplicated here.
CORPUS_SOURCE_KEYS: tuple[str, ...] = (
    "enuma-anu-enlil",
    "venus-tablet-ammisaduqa",
    "dresden-codex",
    "shiji-tianguan-shu",
    "surya-siddhanta",
    "ptolemy-almagest",
)

REVIEWED_NOTE = "This summary hasn't been checked against its source yet."


# --------------------------------------------------------------------------------------
# Traditions and their home places
# --------------------------------------------------------------------------------------

TRADITIONS: list[dict[str, Any]] = [
    {
        "key": "babylonian",
        "label": "Babylonian",
        "source_tradition": "mesopotamian",
        "home": {"name": "Babylon", "latitude": 32.54, "longitude": 44.42},
        "reference_epoch": -1000,
        "reference_epoch_range": None,
        "epoch_reason": "MUL.APIN was compiled before the 8th century BCE.",
        "epoch_contested": False,
    },
    {
        "key": "greco_roman",
        "label": "Greco-Roman",
        "source_tradition": "greek",
        "home": {"name": "Athens", "latitude": 37.97, "longitude": 23.72},
        "reference_epoch": -300,
        "reference_epoch_range": None,
        "epoch_reason": (
            "Aratus wrote the Phaenomena around 275 BCE. Hesiod's farming calendar is "
            "older, around 700 BCE."
        ),
        "epoch_contested": False,
    },
    {
        "key": "egyptian",
        "label": "Egyptian",
        "source_tradition": "egyptian",
        "home": {"name": "Memphis", "latitude": 29.85, "longitude": 31.25},
        "reference_epoch": -2350,
        "reference_epoch_range": None,
        "epoch_reason": "The Pyramid Texts of Unas.",
        "epoch_contested": False,
    },
    {
        "key": "vedic",
        "label": "Vedic",
        "source_tradition": "hindu",
        "home": {"name": "Kurukshetra", "latitude": 29.97, "longitude": 76.85},
        "reference_epoch": -800,
        "reference_epoch_range": [-1000, -500],
        "epoch_reason": (
            "The Brāhmaṇa period. Its dates are contested; 1000 to 500 BCE covers the "
            "usual range, and 800 BCE is a midpoint, not a finding."
        ),
        "epoch_contested": True,
    },
    {
        "key": "chinese",
        "label": "Chinese",
        "source_tradition": "chinese",
        "home": {"name": "Chang'an (Xi'an)", "latitude": 34.26, "longitude": 108.94},
        "reference_epoch": -100,
        "reference_epoch_range": None,
        "epoch_reason": "Sun and Kistemaker draw their Han sky maps for 100 BCE.",
        "epoch_contested": False,
    },
    {
        "key": "maya",
        "label": "Maya",
        "source_tradition": "mayan",
        "home": {"name": "Tikal", "latitude": 17.22, "longitude": -89.62},
        "reference_epoch": 700,
        "reference_epoch_range": None,
        "epoch_reason": (
            "The Classic period. The Popol Vuh was written down much later, around 1554 to 1558."
        ),
        "epoch_contested": False,
    },
]

TRADITION_KEYS: tuple[str, ...] = tuple(t["key"] for t in TRADITIONS)


def reference_year(tradition_record: dict[str, Any]) -> int:
    """The engine (astronomical) year of a tradition's reference epoch.

    ``reference_epoch`` is a round historical date as the build plan's table gives it,
    negative for BCE: -1000 is "1000 BCE". The engine counts a year 0, so 1000 BCE is
    astronomical -999. Kept as a function, not a second stored field, so the two
    numbers cannot disagree.
    """
    return historical_to_astronomical(tradition_record["reference_epoch"])


def historical_to_astronomical(year: int) -> int:
    """-1000 (1000 BCE) becomes -999; CE years are unchanged."""
    if year == 0:
        raise ValueError("There is no year 0 in BCE/CE numbering: use -1 (1 BCE) or 1 (1 CE).")
    return year + 1 if year < 0 else year


# --------------------------------------------------------------------------------------
# Sky objects
# --------------------------------------------------------------------------------------

_PLEIADES = [
    _hr(d)
    for d in (
        "η Tau",
        "27 Tau",
        "17 Tau",
        "20 Tau",
        "23 Tau",
        "19 Tau",
        "28 Tau",
        "16 Tau",
        "21 Tau",
    )
]
_ORION = {
    name: _hr(d)
    for name, d in {
        "betelgeuse": "α Ori",
        "rigel": "β Ori",
        "bellatrix": "γ Ori",
        "mintaka": "δ Ori",
        "alnilam": "ε Ori",
        "alnitak": "ζ Ori",
        "saiph": "κ Ori",
        "meissa": "λ Ori",
    }.items()
}
M42_MARKER = 1895  # θ1 Ori C, the brightest Trapezium star, stands in for the nebula
_DIPPER = [_hr(d) for d in ("α UMa", "β UMa", "γ UMa", "δ UMa", "ε UMa", "ζ UMa", "η UMa")]
_TAURUS = {
    name: _hr(d)
    for name, d in {
        "aldebaran": "α Tau",
        "gamma": "γ Tau",
        "delta1": "δ1 Tau",
        "epsilon": "ε Tau",
        "theta2": "θ2 Tau",
        "elnath": "β Tau",
        "zeta": "ζ Tau",
    }.items()
}
_SCORPIUS = [
    _hr(d)
    for d in (
        "β1 Sco",
        "δ Sco",
        "π Sco",
        "σ Sco",
        "α Sco",
        "τ Sco",
        "ε Sco",
        "μ1 Sco",
        "ζ2 Sco",
        "η Sco",
        "θ Sco",
        "ι1 Sco",
        "κ Sco",
        "λ Sco",
    )
]
_ANTARES = _hr("α Sco")
_SIRIUS = _hr("α CMa")
_VEGA, _ALTAIR, _DENEB = _hr("α Lyr"), _hr("α Aql"), _hr("α Cyg")


def _chain(*hrs: int) -> list[list[int]]:
    return [[a, b] for a, b in zip(hrs, hrs[1:], strict=False)]


_O = _ORION
_ORION_OUTLINE = (
    _chain(_O["betelgeuse"], _O["alnitak"], _O["alnilam"], _O["mintaka"], _O["bellatrix"])
    + [[_O["betelgeuse"], _O["bellatrix"]]]
    + _chain(_O["alnitak"], _O["saiph"])
    + _chain(_O["mintaka"], _O["rigel"])
)
_D = _DIPPER
_DIPPER_LINES = _chain(_D[6], _D[5], _D[4], _D[3], _D[2], _D[1], _D[0], _D[3])
_T = _TAURUS
_HYADES_V = _chain(_T["aldebaran"], _T["theta2"], _T["gamma"], _T["delta1"], _T["epsilon"])
_BULL_LINES = _HYADES_V + [[_T["epsilon"], _T["elnath"]], [_T["aldebaran"], _T["zeta"]]]
_SCORPION_LINES = [
    [_SCORPIUS[0], _SCORPIUS[1]],
    [_SCORPIUS[2], _SCORPIUS[1]],
    [_SCORPIUS[1], _SCORPIUS[3]],
] + _chain(*_SCORPIUS[3:])

MEMBER_STARS_BASIS = (
    "Lines join the stars the identification names. The tradition's own drawing of the "
    "figure is not reconstructed here."
)

SKY_OBJECTS: list[dict[str, Any]] = [
    {
        "slug": "pleiades",
        "label": "Pleiades",
        "kind": "asterism",
        "member_stars": _PLEIADES,
        "reference_star": _hr("η Tau"),
    },
    {
        "slug": "orion",
        "label": "Orion",
        "kind": "asterism",
        "member_stars": [*_ORION.values(), M42_MARKER],
        "reference_star": _O["alnilam"],
    },
    {
        "slug": "sirius",
        "label": "Sirius",
        "kind": "star",
        "member_stars": [_SIRIUS],
        "reference_star": _SIRIUS,
    },
    {
        "slug": "big-dipper",
        "label": "Big Dipper",
        "kind": "asterism",
        "member_stars": _DIPPER,
        "reference_star": _D[0],
    },
    {
        "slug": "taurus-hyades",
        "label": "Taurus, the Hyades and Aldebaran",
        "kind": "asterism",
        "member_stars": list(_TAURUS.values()),
        "reference_star": _T["aldebaran"],
    },
    {
        "slug": "scorpius-antares",
        "label": "Scorpius and Antares",
        "kind": "asterism",
        "member_stars": _SCORPIUS,
        "reference_star": _ANTARES,
    },
    {
        "slug": "milky-way",
        "label": "Milky Way",
        "kind": "band",
        "member_stars": [_VEGA, _ALTAIR, _DENEB],
        "reference_star": None,
    },
    {
        "slug": "venus",
        "label": "Venus",
        "kind": "planet",
        "member_stars": [],
        "reference_star": None,
    },
]

SKY_OBJECT_SLUGS: tuple[str, ...] = tuple(o["slug"] for o in SKY_OBJECTS)

#: The IAU (1958) north galactic pole, J2000, for drawing the Milky Way's centre line.
NORTH_GALACTIC_POLE_J2000 = {"ra_deg": 192.8595, "dec_deg": 27.1283}


# --------------------------------------------------------------------------------------
# Entries: one per (sky object, tradition)
# --------------------------------------------------------------------------------------


def _entry(
    obj: str,
    tradition: str,
    *,
    native_name: str,
    transliteration: str | None,
    meaning: str | None,
    stars: list[int],
    confidence: str,
    id_citations: list[str],
    identification_note: str,
    accounts: list[dict[str, Any]],
    figure_lines: list[list[int]] | None = None,
    figure_basis: str | None = None,
    highlight_stars: list[int] | None = None,
    quote: dict[str, str] | None = None,
    period: str | None = None,
) -> dict[str, Any]:
    return {
        "id": f"{obj}:{tradition}",
        "sky_object": obj,
        "tradition": tradition,
        "status": "attested",
        "native_name": native_name,
        "transliteration": transliteration,
        "meaning": meaning,
        "period": period,
        "identification": {
            "stars": stars,
            "confidence": confidence,
            "citations": id_citations,
            "note": identification_note,
        },
        "accounts": accounts,
        "figure_lines": figure_lines or [],
        "figure_basis": figure_basis if figure_lines else None,
        "highlight_stars": highlight_stars or [],
        "quote": quote,
        "reviewed": False,
    }


def _none(obj: str, tradition: str, note: str) -> dict[str, Any]:
    return {
        "id": f"{obj}:{tradition}",
        "sky_object": obj,
        "tradition": tradition,
        "status": "none_attested",
        "note": note,
        "reviewed": False,
    }


def _account(
    summary: str,
    citations: list[str],
    *,
    earliest: str | None = None,
    later: str | None = None,
    period: str | None = None,
) -> dict[str, Any]:
    return {
        "summary": summary,
        "earliest_attestation": earliest,
        "later_tellings": later,
        "period": period,
        "citations": citations,
    }


_NONE_NOTE = "None securely attested in our sources."

ENTRIES: list[dict[str, Any]] = [
    # ---- Pleiades --------------------------------------------------------------------
    _entry(
        "pleiades",
        "babylonian",
        native_name="MUL.MUL",
        transliteration="mul.mul",
        meaning="the Stars",
        stars=_PLEIADES,
        confidence="secure",
        id_citations=["hunger-steele-2019"],
        identification_note=(
            "MUL.APIN names the Pleiades MUL.MUL, and the identification is not in doubt."
        ),
        accounts=[
            _account(
                "In the astronomical compendium MUL.APIN the Pleiades are simply 'the "
                "Stars', a cluster important enough to need no other name.",
                ["hunger-steele-2019"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
    ),
    _entry(
        "pleiades",
        "greco_roman",
        native_name="Πλειάδες",
        transliteration="Pleiades",
        meaning="the Pleiades, daughters of Atlas",
        stars=_PLEIADES,
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="The Greek Pleiades are the same cluster as today's.",
        accounts=[
            _account(
                "Hesiod tells the farmer to reap when the Pleiades rise at dawn and to "
                "plough when they set. The rising and setting of the cluster work as a "
                "calendar for the farming year. Later catasterism collections tell how "
                "the daughters of Atlas came to be placed among the stars.",
                ["evelyn-white-1914", "hard-2015"],
                earliest="Hesiod, Works and Days 383 ff., around 700 BCE",
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
        quote={
            "text": (
                "When the Pleiades, daughters of Atlas, are rising, begin your harvest, "
                "and your ploughing when they are going to set."
            ),
            "source": "evelyn-white-1914",
            "locator": "Works and Days 383 ff.",
        },
    ),
    _none(
        "pleiades",
        "egyptian",
        "No securely attested Egyptian name for these stars in the sources we use.",
    ),
    _entry(
        "pleiades",
        "vedic",
        native_name="कृत्तिका",
        transliteration="Kṛttikā",
        meaning="the Kṛttikās",
        stars=_PLEIADES,
        confidence="secure",
        id_citations=["witzel-1999", "eggeling-1882"],
        identification_note="Kṛttikā is the Pleiades in the Vedic texts.",
        accounts=[
            _account(
                "The Śatapatha Brāhmaṇa says the Kṛttikās do not swerve from the east, a "
                "line much discussed because it ties the cluster to the eastern point of "
                "the horizon. The Kṛttikās are also told as the wives of the Seven Ṛṣis, "
                "the stars of the Big Dipper.",
                ["eggeling-1882", "witzel-1999"],
                earliest="Śatapatha Brāhmaṇa 2.1.2",
            )
        ],
        period="Brāhmaṇa period",
    ),
    _entry(
        "pleiades",
        "chinese",
        native_name="昴",
        transliteration="Mǎo",
        meaning="the Mǎo lodge",
        stars=_PLEIADES,
        confidence="secure",
        id_citations=["sun-kistemaker-1997"],
        identification_note="Mǎo is one of the 28 lodges, and its stars are the Pleiades.",
        accounts=[
            _account(
                "Mǎo is one of the 28 lunar lodges and belongs to the White Tiger of the "
                "West, one of the four quadrants of the Han sky.",
                ["sun-kistemaker-1997"],
                period="Han dynasty",
            )
        ],
        period="Han dynasty",
    ),
    _entry(
        "pleiades",
        "maya",
        native_name="Motz",
        transliteration="Motz (K'iche'); tzab (Yucatec)",
        meaning="'handful' (K'iche'); 'rattle' (Yucatec)",
        stars=_PLEIADES,
        confidence="probable",
        id_citations=["milbrath-1999", "tedlock-1996"],
        identification_note=(
            "The names are recorded in Maya languages; linking the Popol Vuh story to the "
            "cluster is an interpretation."
        ),
        accounts=[
            _account(
                "In K'iche' the cluster is Motz, a handful; in Yucatec it is tzab, the "
                "rattle of a rattlesnake. In the Popol Vuh four hundred boys die and are "
                "placed in the sky, and they are read as the Pleiades.",
                ["milbrath-1999", "tedlock-1996"],
                earliest="Popol Vuh, written down around 1554 to 1558",
                later="Modern K'iche' and Yucatec usage",
            )
        ],
    ),
    # ---- Orion -----------------------------------------------------------------------
    _entry(
        "orion",
        "babylonian",
        native_name="MUL.SIPA.ZI.AN.NA",
        transliteration="mul.sipa.zi.an.na",
        meaning="the True Shepherd of Anu",
        stars=list(_ORION.values()),
        confidence="secure",
        id_citations=["hunger-steele-2019", "white-2014"],
        identification_note="MUL.APIN's True Shepherd of Anu is Orion.",
        accounts=[
            _account(
                "MUL.APIN calls Orion the True Shepherd of Anu, a shepherd belonging to "
                "the sky god.",
                ["hunger-steele-2019", "white-2014"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
        figure_lines=_ORION_OUTLINE,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "orion",
        "greco_roman",
        native_name="Ὠρίων",
        transliteration="Orion",
        meaning="Orion the hunter",
        stars=list(_ORION.values()),
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="The Greek constellation is the same pattern as today's.",
        accounts=[
            _account(
                "Orion is a hunter killed by the Scorpion. Both were set among the stars, "
                "on opposite sides of the sky, so that Orion sets as the Scorpion rises.",
                ["hard-2015"],
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
        figure_lines=_ORION_OUTLINE,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "orion",
        "egyptian",
        native_name="Sah",
        transliteration="Sꜣḥ",
        meaning="Sah, linked with Osiris",
        stars=list(_ORION.values()),
        confidence="secure",
        id_citations=["quack-2018", "allen-2005"],
        identification_note="Sah is identified with Orion.",
        accounts=[
            _account(
                "Sah is linked with Osiris. In the Pyramid Texts the dead king rises to "
                "the sky and joins Sah.",
                ["allen-2005", "quack-2018"],
                earliest="The Pyramid Texts, from the reign of Unas",
            )
        ],
        figure_lines=_ORION_OUTLINE,
        figure_basis=MEMBER_STARS_BASIS,
        period="Old Kingdom",
    ),
    _entry(
        "orion",
        "vedic",
        native_name="मृगशिरस्",
        transliteration="Mṛgaśiras; Ārdrā",
        meaning="the deer's head; Ārdrā, Betelgeuse, linked with Rudra",
        stars=[_O["meissa"], _O["betelgeuse"], _O["mintaka"], _O["alnilam"], _O["alnitak"]],
        confidence="probable",
        id_citations=["keith-1920", "eggeling-1882"],
        identification_note=(
            "Mṛgaśiras and Ārdrā sit in Orion. Reading the three-jointed arrow as the belt "
            "is a suggestion, not a settled identification."
        ),
        accounts=[
            _account(
                "Prajāpati takes the form of a stag and is pierced by an archer. The "
                "Śatapatha Brāhmaṇa names Mṛgaśiras as Prajāpati's head and speaks of a "
                "three-jointed arrow, which some readers see in the belt of Orion.",
                ["keith-1920", "eggeling-1882"],
                earliest="Aitareya Brāhmaṇa 3.33; Śatapatha Brāhmaṇa",
            )
        ],
        figure_lines=_chain(_O["mintaka"], _O["alnilam"], _O["alnitak"]),
        figure_basis=(
            "The line joins the belt stars only, as the possible arrow. The head and "
            "Ārdrā are ringed."
        ),
        highlight_stars=[_O["meissa"], _O["betelgeuse"]],
        period="Brāhmaṇa period",
    ),
    _entry(
        "orion",
        "chinese",
        native_name="參",
        transliteration="Shēn",
        meaning="the Shēn lodge",
        stars=list(_ORION.values()),
        confidence="secure",
        id_citations=["pankenier-2013", "pankenier-2023"],
        identification_note="The Shēn lodge lies in Orion.",
        accounts=[
            _account(
                "Two quarrelling brothers were sent to opposite ends of the sky as the "
                "stars Shen and Shang, so that one sets as the other rises and they never "
                "meet. Shang is Antares.",
                ["pankenier-2023", "pankenier-2013"],
            )
        ],
        figure_lines=_ORION_OUTLINE,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "orion",
        "maya",
        native_name="Three hearthstones",
        transliteration=None,
        meaning="the three hearthstones, with the Orion Nebula as the fire",
        stars=[_O["alnitak"], _O["saiph"], _O["rigel"]],
        confidence="probable",
        id_citations=[
            "tedlock-1996",
            "schele-villela",
            "freidel-schele-parker-1993",
            "milbrath-1999",
        ],
        identification_note=(
            "The hearthstone reading goes back to Dennis Tedlock's work with K'iche' "
            "speakers. Orion is also read as a turtle."
        ),
        accounts=[
            _account(
                "Three stars of Orion are the hearthstones of creation, and the smudge of "
                "the Orion Nebula between them is the fire. Orion is also read as a "
                "turtle in Classic Maya imagery.",
                ["schele-villela", "freidel-schele-parker-1993", "milbrath-1999"],
                later="Modern K'iche' usage recorded by Dennis Tedlock",
            )
        ],
        figure_lines=_chain(_O["alnitak"], _O["saiph"], _O["rigel"], _O["alnitak"]),
        figure_basis="The triangle joins the three hearthstones.",
        highlight_stars=[_O["alnitak"], _O["saiph"], _O["rigel"]],
    ),
    # ---- Sirius ----------------------------------------------------------------------
    _entry(
        "sirius",
        "babylonian",
        native_name="KAK.SI.SÁ",
        transliteration="kak.si.sá",
        meaning="the Arrow",
        stars=[_SIRIUS],
        confidence="secure",
        id_citations=["hunger-steele-2019"],
        identification_note="MUL.APIN's Arrow is Sirius.",
        accounts=[
            _account(
                "MUL.APIN names Sirius the Arrow.",
                ["hunger-steele-2019"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
        highlight_stars=[_SIRIUS],
    ),
    _entry(
        "sirius",
        "greco_roman",
        native_name="Σείριος",
        transliteration="Seirios",
        meaning="the scorching one, Orion's dog",
        stars=[_SIRIUS],
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="Seirios is Sirius.",
        accounts=[
            _account(
                "Sirius is the dog of Orion. Its dawn rising marked the hottest part of "
                "the summer, the dog days.",
                ["hard-2015"],
            )
        ],
        highlight_stars=[_SIRIUS],
    ),
    _entry(
        "sirius",
        "egyptian",
        native_name="Sopdet",
        transliteration="Spdt; Greek Sothis",
        meaning="Sopdet, linked with Isis",
        stars=[_SIRIUS],
        confidence="secure",
        id_citations=["quack-2018", "gautschy-2011"],
        identification_note="Sopdet is Sirius.",
        accounts=[
            _account(
                "Sopdet is linked with Isis. Its first appearance at dawn heralded the "
                "new year and the coming of the Nile flood. Censorinus records that it "
                "rose on the first day of the Egyptian year in 139 CE.",
                ["quack-2018", "gautschy-2011", "censorinus"],
                later="Censorinus, De Die Natali (238 CE)",
            )
        ],
        highlight_stars=[_SIRIUS],
    ),
    _entry(
        "sirius",
        "vedic",
        native_name="मृगव्याध",
        transliteration="Mṛgavyādha",
        meaning="the deer-hunter",
        stars=[_SIRIUS],
        confidence="probable",
        id_citations=["keith-1920"],
        identification_note=(
            "Sirius as the archer of the Prajāpati story is the usual reading, not a "
            "statement in the text."
        ),
        accounts=[
            _account(
                "The deer-hunter is the archer who shoots Prajāpati when he takes the form "
                "of a stag.",
                ["keith-1920"],
                earliest="Aitareya Brāhmaṇa 3.33",
            )
        ],
        highlight_stars=[_SIRIUS],
        period="Brāhmaṇa period",
    ),
    _entry(
        "sirius",
        "chinese",
        native_name="天狼",
        transliteration="Tiānláng",
        meaning="the Celestial Wolf",
        stars=[_SIRIUS],
        confidence="secure",
        id_citations=["sun-kistemaker-1997", "pankenier-2013"],
        identification_note="Tiānláng is Sirius.",
        accounts=[
            _account(
                "Sirius is the Celestial Wolf, and the stars of the Bow and Arrow to its "
                "south are aimed at it.",
                ["sun-kistemaker-1997", "pankenier-2013"],
            )
        ],
        highlight_stars=[_SIRIUS],
    ),
    _none("sirius", "maya", "No securely attested Maya name for this star in the sources we use."),
    # ---- Big Dipper ------------------------------------------------------------------
    _entry(
        "big-dipper",
        "babylonian",
        native_name="MUL.MAR.GÍD.DA",
        transliteration="mul.mar.gíd.da",
        meaning="the Wagon",
        stars=_DIPPER,
        confidence="secure",
        id_citations=["hunger-steele-2019"],
        identification_note="MUL.APIN's Wagon is the Big Dipper.",
        accounts=[
            _account(
                "MUL.APIN names the seven stars the Wagon.",
                ["hunger-steele-2019"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "big-dipper",
        "greco_roman",
        native_name="Ἄρκτος",
        transliteration="Arktos",
        meaning="the Bear",
        stars=_DIPPER,
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="The Bear's brightest stars are the Big Dipper.",
        accounts=[
            _account(
                "The Bear is Callisto, set in the sky. It circles the pole and never "
                "sinks to bathe in the Ocean, the river the Greeks imagined around the "
                "world.",
                ["hard-2015"],
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "big-dipper",
        "egyptian",
        native_name="Meskhetyu",
        transliteration="Msḫtjw",
        meaning="the foreleg of a bull",
        stars=_DIPPER,
        confidence="secure",
        id_citations=["quack-2018", "aea-db"],
        identification_note="Meskhetyu is the Big Dipper.",
        accounts=[
            _account(
                "The seven stars are a bull's foreleg, and the constellation is linked with Seth.",
                ["quack-2018", "aea-db"],
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "big-dipper",
        "vedic",
        native_name="ऋक्षाः",
        transliteration="Ṛkṣāḥ; Saptarṣayaḥ",
        meaning="the Bears; the Seven Ṛṣis",
        stars=_DIPPER,
        confidence="secure",
        id_citations=["witzel-1999"],
        identification_note="The Bears and the Seven Ṛṣis are the Big Dipper.",
        accounts=[
            _account(
                "The seven stars are first the Bears and later the Seven Ṛṣis, the seers. "
                "The Kṛttikās, the Pleiades, are told as their wives.",
                ["witzel-1999"],
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "big-dipper",
        "chinese",
        native_name="北斗",
        transliteration="Běidǒu",
        meaning="the Northern Dipper",
        stars=_DIPPER,
        confidence="secure",
        id_citations=["pankenier-2013"],
        identification_note="Běidǒu is the Big Dipper.",
        accounts=[
            _account(
                "The Northern Dipper is the carriage of the Thearch, the supreme deity at "
                "the pole.",
                ["pankenier-2013"],
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "big-dipper",
        "maya",
        native_name="Wuqub' Kaqix",
        transliteration="Wuqub' Kaqix",
        meaning="Seven Macaw",
        stars=_DIPPER,
        confidence="probable",
        id_citations=["tedlock-1996"],
        identification_note=(
            "The identification with the Big Dipper comes from modern K'iche' usage."
        ),
        accounts=[
            _account(
                "Seven Macaw is a boastful bird who claims to be the sun, and the Hero "
                "Twins shoot him down with a blowgun.",
                ["tedlock-1996"],
                earliest="Popol Vuh, written down around 1554 to 1558",
                later="Modern K'iche' usage",
            )
        ],
        figure_lines=_DIPPER_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    # ---- Taurus, the Hyades and Aldebaran --------------------------------------------
    _entry(
        "taurus-hyades",
        "babylonian",
        native_name="MUL.GU4.AN.NA",
        transliteration="mul.gu4.an.na",
        meaning="the Bull of Heaven",
        stars=list(_TAURUS.values()),
        confidence="secure",
        id_citations=["hunger-steele-2019", "white-2014"],
        identification_note=(
            "The Bull of Heaven is Taurus. Linking it to the bull Gilgamesh kills is an "
            "interpretation, not part of the identification."
        ),
        accounts=[
            _account(
                "MUL.APIN names the constellation the Bull of Heaven. Some writers connect "
                "it with the bull of the Gilgamesh story; that link is a reading, not a "
                "statement of the astronomical texts.",
                ["hunger-steele-2019", "white-2014"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
        figure_lines=_BULL_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "taurus-hyades",
        "greco_roman",
        native_name="Ταῦρος",
        transliteration="Tauros; Hyades",
        meaning="the Bull; the Hyades",
        stars=list(_TAURUS.values()),
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="The Greek Bull and Hyades are today's Taurus and Hyades.",
        accounts=[
            _account(
                "The Bull is the form Zeus took to carry off Europa. The V of stars on its "
                "face is the Hyades.",
                ["hard-2015"],
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
        figure_lines=_BULL_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _none(
        "taurus-hyades",
        "egyptian",
        "No securely attested Egyptian name for these stars in the sources we use.",
    ),
    _entry(
        "taurus-hyades",
        "vedic",
        native_name="रोहिणी",
        transliteration="Rohiṇī",
        meaning="Rohiṇī",
        stars=[_T["aldebaran"]],
        confidence="secure",
        id_citations=["witzel-1999", "macdonell-keith-1912"],
        identification_note="Rohiṇī is Aldebaran.",
        accounts=[
            _account(
                "Rohiṇī is one of the nakṣatras, the lunar mansions of the Vedic sky.",
                ["macdonell-keith-1912", "witzel-1999"],
            )
        ],
        highlight_stars=[_T["aldebaran"]],
    ),
    _entry(
        "taurus-hyades",
        "chinese",
        native_name="畢",
        transliteration="Bì",
        meaning="the Net",
        stars=[_T["aldebaran"], _T["gamma"], _T["delta1"], _T["epsilon"], _T["theta2"]],
        confidence="secure",
        id_citations=["sun-kistemaker-1997"],
        identification_note="The Bì lodge is the Hyades.",
        accounts=[
            _account(
                "Bì, the Net, is one of the 28 lunar lodges, formed by the V of the Hyades.",
                ["sun-kistemaker-1997"],
                period="Han dynasty",
            )
        ],
        figure_lines=_HYADES_V,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _none(
        "taurus-hyades",
        "maya",
        "No securely attested Maya name for these stars in the sources we use.",
    ),
    # ---- Scorpius and Antares --------------------------------------------------------
    _entry(
        "scorpius-antares",
        "babylonian",
        native_name="MUL.GÍR.TAB",
        transliteration="mul.gír.tab",
        meaning="the Scorpion",
        stars=_SCORPIUS,
        confidence="secure",
        id_citations=["hunger-steele-2019"],
        identification_note="MUL.APIN's Scorpion is Scorpius.",
        accounts=[
            _account(
                "MUL.APIN names the constellation the Scorpion, much as it is seen today.",
                ["hunger-steele-2019"],
                earliest="MUL.APIN, compiled before the 8th century BCE",
            )
        ],
        figure_lines=_SCORPION_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _entry(
        "scorpius-antares",
        "greco_roman",
        native_name="Σκορπίος",
        transliteration="Skorpios",
        meaning="the Scorpion",
        stars=_SCORPIUS,
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="The Greek Scorpion is Scorpius.",
        accounts=[
            _account(
                "The Scorpion killed Orion, and the two were placed on opposite sides of the sky.",
                ["hard-2015"],
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
        figure_lines=_SCORPION_LINES,
        figure_basis=MEMBER_STARS_BASIS,
    ),
    _none(
        "scorpius-antares",
        "egyptian",
        "No securely attested Egyptian name for these stars in the sources we use.",
    ),
    _entry(
        "scorpius-antares",
        "vedic",
        native_name="ज्येष्ठा",
        transliteration="Jyeṣṭhā",
        meaning="the eldest",
        stars=[_ANTARES],
        confidence="secure",
        id_citations=["macdonell-keith-1912"],
        identification_note=(
            "Jyeṣṭhā is Antares; its neighbours Anurādhā and Mūla are nakṣatras in the "
            "same constellation."
        ),
        accounts=[
            _account(
                "Jyeṣṭhā, the eldest, is a nakṣatra between Anurādhā and Mūla.",
                ["macdonell-keith-1912"],
            )
        ],
        highlight_stars=[_ANTARES],
    ),
    _entry(
        "scorpius-antares",
        "chinese",
        native_name="心",
        transliteration="Xīn; Antares as Dàhuǒ 大火",
        meaning="the Heart; Antares as the Great Fire",
        stars=[_hr("σ Sco"), _ANTARES, _hr("τ Sco")],
        confidence="secure",
        id_citations=["pankenier-2013", "pankenier-2023"],
        identification_note="The Xīn lodge is the heart of Scorpius, with Antares at its centre.",
        accounts=[
            _account(
                "Xīn, the Heart, is a lodge of the Azure Dragon of the East. Antares is "
                "the Great Fire, and it is Shang in the story of the brothers Shen and "
                "Shang, who never meet.",
                ["pankenier-2013", "pankenier-2023"],
            )
        ],
        figure_lines=_chain(_hr("σ Sco"), _ANTARES, _hr("τ Sco")),
        figure_basis=MEMBER_STARS_BASIS,
        highlight_stars=[_ANTARES],
    ),
    _entry(
        "scorpius-antares",
        "maya",
        native_name="Scorpion",
        transliteration=None,
        meaning="a scorpion in the Paris Codex 'zodiac'",
        stars=_SCORPIUS,
        confidence="disputed",
        id_citations=["milbrath-1999"],
        identification_note=(
            "Whether the Paris Codex animal sequence is a zodiac at all, and where its "
            "scorpion sits in the sky, are both argued."
        ),
        accounts=[
            _account(
                "A scorpion appears in a sequence of animals in the Paris Codex that some "
                "scholars read as a Maya zodiac.",
                ["milbrath-1999"],
                earliest="The Paris Codex, Postclassic",
            )
        ],
    ),
    # ---- Milky Way -------------------------------------------------------------------
    _none("milky-way", "babylonian", _NONE_NOTE),
    _entry(
        "milky-way",
        "greco_roman",
        native_name="Γαλαξίας",
        transliteration="Galaxias",
        meaning="the milky one",
        stars=[],
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="Galaxias is the Milky Way.",
        accounts=[
            _account(
                "The band of light is milk spilled from Hera.",
                ["hard-2015"],
                later="The catasterisms of Eratosthenes and Hyginus",
            )
        ],
    ),
    _none(
        "milky-way",
        "egyptian",
        "None securely attested in our sources. A link with the sky goddess Nut is argued "
        "elsewhere, but no source in our bibliography supports it yet.",
    ),
    _none("milky-way", "vedic", "None securely attested for the Vedic period in our sources."),
    _entry(
        "milky-way",
        "chinese",
        native_name="天河",
        transliteration="Tiānhé; Yúnhàn 雲漢",
        meaning="the Sky River",
        stars=[_VEGA, _ALTAIR],
        confidence="secure",
        id_citations=["legge-1871", "pankenier-2013"],
        identification_note=(
            "The Sky River is the Milky Way; the Weaving Maid is Vega and the Ox is Altair."
        ),
        accounts=[
            _account(
                "The Milky Way is a river in the sky, with the Weaving Maid on one bank and "
                "the Ox on the other. The earliest mention, an ode in the Book of Songs, "
                "names them without a love story. The romance of the parted lovers who "
                "meet once a year is told centuries later.",
                ["legge-1871", "pankenier-2013"],
                earliest="Book of Songs, Mao 203, 'Da Dong'",
                later="The love story of the Weaving Maid and the Cowherd",
            )
        ],
        highlight_stars=[_VEGA, _ALTAIR],
    ),
    _entry(
        "milky-way",
        "maya",
        native_name="Sak beh",
        transliteration="sak beh",
        meaning="the white road",
        stars=[],
        confidence="probable",
        id_citations=["milbrath-1999", "tedlock-1996", "freidel-schele-parker-1993"],
        identification_note="The white road is the Milky Way.",
        accounts=[
            _account(
                "The Milky Way is a white road, and in the Popol Vuh a road leads down to "
                "Xibalba, the underworld.",
                ["milbrath-1999", "tedlock-1996", "freidel-schele-parker-1993"],
            )
        ],
    ),
    # ---- Venus -----------------------------------------------------------------------
    _entry(
        "venus",
        "babylonian",
        native_name="Dilbat",
        transliteration="dili-bat",
        meaning="Venus, the star of Ištar",
        stars=[],
        confidence="secure",
        id_citations=["venus-tablet-ammisaduqa", "white-2014"],
        identification_note="Dilbat is Venus.",
        accounts=[
            _account(
                "Venus is the star of the goddess Ištar. The Venus Tablet of Ammisaduqa "
                "records the dates of its first and last visibility over twenty-one years.",
                ["venus-tablet-ammisaduqa", "white-2014"],
                earliest="The Venus Tablet of Ammisaduqa",
            )
        ],
    ),
    _entry(
        "venus",
        "greco_roman",
        native_name="Φωσφόρος, Ἕσπερος",
        transliteration="Phosphoros; Hesperos",
        meaning="the light-bringer at dawn; the evening star",
        stars=[],
        confidence="secure",
        id_citations=["hard-2015"],
        identification_note="Both names are Venus.",
        accounts=[
            _account(
                "The morning star and the evening star have separate names, and the Greeks "
                "came to know they were one and the same.",
                ["hard-2015"],
            )
        ],
    ),
    _none(
        "venus",
        "egyptian",
        "None entered yet. The plan allows a Venus entry only if quack-2018 supports it, "
        "and that has not been checked.",
    ),
    _entry(
        "venus",
        "vedic",
        native_name="शुक्र",
        transliteration="Śukra",
        meaning="the bright one",
        stars=[],
        confidence="secure",
        id_citations=["surya-siddhanta"],
        identification_note="Śukra is Venus in the Jyotiṣa texts.",
        accounts=[
            _account(
                "Śukra is the name of Venus in the later astronomical texts. It belongs to "
                "the post-Vedic Jyotiṣa tradition, not to the Vedic texts themselves.",
                ["surya-siddhanta"],
                period="Post-Vedic (Jyotiṣa)",
            )
        ],
        period="Post-Vedic (Jyotiṣa)",
    ),
    _entry(
        "venus",
        "chinese",
        native_name="太白",
        transliteration="Tàibái",
        meaning="the Great White",
        stars=[],
        confidence="secure",
        id_citations=["pankenier-2013", "shiji-tianguan-shu"],
        identification_note="Tàibái is Venus.",
        accounts=[
            _account(
                "Venus, the Great White, was watched for military omens.",
                ["shiji-tianguan-shu", "pankenier-2013"],
                earliest="Sima Qian, Shiji, Treatise on the Celestial Offices",
            )
        ],
    ),
    _entry(
        "venus",
        "maya",
        native_name="Venus table",
        transliteration=None,
        meaning="Venus in the Dresden Codex",
        stars=[],
        confidence="secure",
        id_citations=["dresden-codex", "milbrath-1999"],
        identification_note="The Dresden Codex Venus table tracks the planet's cycle.",
        accounts=[
            _account(
                "The Dresden Codex contains a table of Venus' cycle. Its first appearance "
                "as the morning star was treated as a dangerous time.",
                ["dresden-codex", "milbrath-1999"],
                earliest="The Dresden Codex",
            )
        ],
    ),
]


# --------------------------------------------------------------------------------------
# Ecliptic belts (Part 4 places the Sun, Moon and planets among them)
# --------------------------------------------------------------------------------------

_UNCHECKED_BELT = (
    "Entered without the source open. Check every identifying star against the cited "
    "work before relying on it."
)

_PATH_OF_THE_MOON = [
    ("MUL.MUL", "the Stars", ["η Tau"]),
    ("MUL.GU4.AN.NA", "the Bull of Heaven", ["α Tau"]),
    ("MUL.SIPA.ZI.AN.NA", "the True Shepherd of Anu", ["α Ori", "β Ori"]),
    ("MUL.ŠU.GI", "the Old Man", ["α Per"]),
    ("MUL.GÀM", "the Crook", ["α Aur"]),
    ("MUL.MAŠ.TAB.BA.GAL.GAL", "the Great Twins", ["α Gem", "β Gem"]),
    ("MUL.AL.LUL", "the Crab", []),
    ("MUL.UR.GU.LA", "the Lion", ["α Leo"]),
    ("MUL.AB.SÍN", "the Furrow", ["α Vir"]),
    ("MUL.zi-ba-ni-tum", "the Scales", ["α2 Lib", "β Lib"]),
    ("MUL.GÍR.TAB", "the Scorpion", ["α Sco"]),
    ("MUL.PA.BIL.SAG", "Pabilsag", []),
    ("MUL.SUḪUR.MAŠ", "the Goat-Fish", []),
    ("MUL.GU.LA", "the Great One", []),
    ("MUL.KUN.MEŠ", "the Tails", []),
    ("MUL.ŠIM.MAḪ", "the Swallow", []),
    ("MUL.A-nu-ni-tum", "Anunītu", []),
    ("MUL.LÚ.ḪUN.GÁ", "the Hired Man", ["α Ari"]),
]

# Nakṣatra junction stars as usually identified from the Sūrya Siddhānta. Not a Vedic
# identification: the Vedic texts name the nakṣatras but do not fix junction stars.
_NAKSATRAS = [
    ("Aśvinī", "the horsemen", "β Ari"),
    ("Bharaṇī", "the bearer", "35 Ari"),
    ("Kṛttikā", "the Kṛttikās", "η Tau"),
    ("Rohiṇī", "the red one", "α Tau"),
    ("Mṛgaśiras", "the deer's head", "λ Ori"),
    ("Ārdrā", "the moist one", "α Ori"),
    ("Punarvasu", "the two good again", "β Gem"),
    ("Puṣya", "the nourisher", "δ Cnc"),
    ("Āśleṣā", "the embrace", "ε Hya"),
    ("Maghā", "the bountiful", "α Leo"),
    ("Pūrva Phalgunī", "the former Phalgunī", "δ Leo"),
    ("Uttara Phalgunī", "the latter Phalgunī", "β Leo"),
    ("Hasta", "the hand", "δ Crv"),
    ("Citrā", "the bright one", "α Vir"),
    ("Svāti", "Svāti", "α Boo"),
    ("Viśākhā", "the forked one", "α2 Lib"),
    ("Anurādhā", "following Rādhā", "δ Sco"),
    ("Jyeṣṭhā", "the eldest", "α Sco"),
    ("Mūla", "the root", "λ Sco"),
    ("Pūrva Āṣāḍhā", "the former unconquered", "δ Sgr"),
    ("Uttara Āṣāḍhā", "the latter unconquered", "σ Sgr"),
    ("Abhijit", "the victorious", "α Lyr"),
    ("Śravaṇa", "the ear", "α Aql"),
    ("Dhaniṣṭhā", "the wealthiest", "β Del"),
    ("Śatabhiṣaj", "a hundred physicians", "λ Aqr"),
    ("Pūrva Bhādrapadā", "the former lucky feet", "α Peg"),
    ("Uttara Bhādrapadā", "the latter lucky feet", "γ Peg"),
    ("Revatī", "the wealthy", "ζ Psc"),
]

# The 28 lodges in order with their determinative stars. Lodges are bounded in right
# ascension: each runs from its determinative star to the next one's.
_LODGES = [
    ("角", "Jiǎo", "the Horn", "α Vir"),
    ("亢", "Kàng", "the Neck", "κ Vir"),
    ("氐", "Dǐ", "the Root", "α2 Lib"),
    ("房", "Fáng", "the Chamber", "π Sco"),
    ("心", "Xīn", "the Heart", "σ Sco"),
    ("尾", "Wěi", "the Tail", "μ1 Sco"),
    ("箕", "Jī", "the Winnowing Basket", "γ2 Sgr"),
    ("斗", "Dǒu", "the Dipper", "φ Sgr"),
    ("牛", "Niú", "the Ox", "β Cap"),
    ("女", "Nǚ", "the Girl", "ε Aqr"),
    ("虛", "Xū", "Emptiness", "β Aqr"),
    ("危", "Wēi", "Rooftop", "α Aqr"),
    ("室", "Shì", "the Encampment", "α Peg"),
    ("壁", "Bì", "the Wall", "γ Peg"),
    ("奎", "Kuí", "the Legs", "ζ And"),
    ("婁", "Lóu", "the Bond", "β Ari"),
    ("胃", "Wèi", "the Stomach", "35 Ari"),
    ("昴", "Mǎo", "the Hairy Head", "17 Tau"),
    ("畢", "Bì", "the Net", "ε Tau"),
    ("觜", "Zī", "the Turtle Beak", "λ Ori"),
    ("參", "Shēn", "Three Stars", "δ Ori"),
    ("井", "Jǐng", "the Well", "μ Gem"),
    ("鬼", "Guǐ", "the Ghost", "θ Cnc"),
    ("柳", "Liǔ", "the Willow", "δ Hya"),
    ("星", "Xīng", "the Star", "α Hya"),
    ("張", "Zhāng", "the Extended Net", "υ1 Hya"),
    ("翼", "Yì", "the Wings", "α Crt"),
    ("軫", "Zhěn", "the Chariot", "γ Crv"),
]

ECLIPTIC_BELTS: dict[str, dict[str, Any]] = {
    "babylonian": {
        "label": "The path of the Moon (MUL.APIN)",
        "citations": ["hunger-steele-2019"],
        "defined_by": "constellations along the Moon's path",
        "note": (
            "MUL.APIN lists the constellations the Moon passes through. Those with no "
            "identifying star entered here are left empty until checked."
        ),
        "reviewed": False,
        "review_note": _UNCHECKED_BELT,
        "members": [
            {"name": name, "meaning": meaning, "stars": [_hr(d) for d in stars]}
            for name, meaning, stars in _PATH_OF_THE_MOON
        ],
    },
    "vedic": {
        "label": "The nakṣatras",
        "citations": ["surya-siddhanta", "macdonell-keith-1912"],
        "defined_by": "nearest junction star in ecliptic longitude of date",
        "note": (
            "The junction-star identifications follow the later Sūrya Siddhānta and the "
            "Vedic Index, not the Vedic texts themselves, which name the nakṣatras "
            "without fixing these stars."
        ),
        "reviewed": False,
        "review_note": _UNCHECKED_BELT,
        "members": [
            {"name": name, "meaning": meaning, "stars": [_hr(d)]} for name, meaning, d in _NAKSATRAS
        ],
    },
    "chinese": {
        "label": "The 28 lodges",
        "citations": ["sun-kistemaker-1997"],
        "defined_by": "right ascension of date, from each determinative star to the next",
        "note": "Lodges are bounded in right ascension, not ecliptic longitude.",
        "reviewed": False,
        "review_note": _UNCHECKED_BELT,
        "members": [
            {"name": f"{hanzi} {pinyin}", "meaning": meaning, "stars": [_hr(d)]}
            for hanzi, pinyin, meaning, d in _LODGES
        ],
    },
}


# --------------------------------------------------------------------------------------
# Lookups
# --------------------------------------------------------------------------------------


def entry(sky_object: str, tradition: str) -> dict[str, Any] | None:
    return next(
        (e for e in ENTRIES if e["sky_object"] == sky_object and e["tradition"] == tradition),
        None,
    )


def entries_for(sky_object: str) -> list[dict[str, Any]]:
    """The six entries for one object, in tradition order."""
    return [e for t in TRADITION_KEYS if (e := entry(sky_object, t)) is not None]


def tradition(key: str) -> dict[str, Any] | None:
    return next((t for t in TRADITIONS if t["key"] == key), None)


def sky_object(slug: str) -> dict[str, Any] | None:
    return next((o for o in SKY_OBJECTS if o["slug"] == slug), None)


def citation_keys(record: dict[str, Any]) -> set[str]:
    """Every citation key used anywhere in an entry."""
    keys: set[str] = set()
    if record.get("status") != "attested":
        return keys
    keys.update(record["identification"]["citations"])
    for account in record["accounts"]:
        keys.update(account["citations"])
    if record.get("quote"):
        keys.add(record["quote"]["source"])
    return keys


__all__ = [
    "BIBLIOGRAPHY",
    "CORPUS_SOURCE_KEYS",
    "ECLIPTIC_BELTS",
    "ENTRIES",
    "M42_MARKER",
    "NORTH_GALACTIC_POLE_J2000",
    "REVIEWED_NOTE",
    "SKY_OBJECTS",
    "SKY_OBJECT_SLUGS",
    "TRADITIONS",
    "TRADITION_KEYS",
    "citation_keys",
    "entries_for",
    "entry",
    "sky_object",
    "tradition",
]
