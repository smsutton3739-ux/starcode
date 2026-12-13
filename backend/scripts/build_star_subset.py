"""Build ``app/astronomy/bsc5_subset.py`` from the Bright Star Catalogue.

Usage (from ``backend/``)::

    python scripts/build_star_subset.py                    # download, then write
    python scripts/build_star_subset.py --catalog FILE.gz  # use a copy you already have
    python scripts/build_star_subset.py --check            # exit 1 if the table is stale

Source: Hoffleit, D. & Warren, W. H., *The Bright Star Catalogue, 5th Revised Ed.*, 1991
(bibliography key ``bsc5``), file ``catalog.gz`` of VizieR ``V/50``. NASA HEASARC lists
the same catalogue (``bsc5p``) with ``table_security = public``.

The engine never fetches this at runtime: the generated module is committed, so a
deployment needs no network, and a change to it shows up in review as a diff.

Two download locations are tried in order. CDS is the catalogue's home; the Harvard
Telescope Data Center copy is the same fixed-width ``V/50`` file (byte layout identical,
trailing blanks trimmed), kept because CDS served an error page to automated clients when
this was first built (13 Dec 2026). The table header records which one was used and the
SHA-256 of the bytes, so the build is checkable.

Selection: every star brighter than ``V_LIMIT``, which takes in the whole of the v1 sky
objects' figures and everything brighter than V = 1.5, plus ``EXTRA_DESIGNATIONS`` for
fainter stars a figure needs. Part 2 of the astromythology plan adds to that list and
re-runs this script; it never edits the generated module by hand.

Names: the BSC5 data file carries designations, not proper names. ``PROPER_NAMES`` maps a
designation to its IAU Working Group on Star Names name. Stars not in that map are named
by their designation (e.g. ``θ1 Ori``). A name here is a catalogue label only; what any
tradition called the star is a separate, cited question handled in
``app/knowledge/astromyth.py``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
OUTPUT = BACKEND / "app" / "astronomy" / "bsc5_subset.py"

SOURCES = [
    "https://cdsarc.cds.unistra.fr/ftp/V/50/catalog.gz",
    "http://tdc-www.harvard.edu/catalogs/bsc5.dat.gz",
]

V_LIMIT = 4.0

#: Fainter stars a figure needs, by BSC5 designation (Flamsteed/Bayer + constellation),
#: or by HR number where several catalogue entries share one designation.
EXTRA_DESIGNATIONS: list[str | int] = [
    # The Pleiades fainter than V 4.0: Merope, Taygeta, Pleione, Celaeno, Asterope.
    "23 Tau",
    "19 Tau",
    "28 Tau",
    "16 Tau",
    "21 Tau",
    # Nakṣatra junction stars and Chinese lodge determinative stars fainter than V 4.0
    # (app/knowledge/astromyth.py, ECLIPTIC_BELTS). The identifications are that
    # module's to cite; this list only makes sure the catalogue carries the stars.
    "35 Ari",
    361,  # ζ Psc A; BSC5 also lists the fainter B component under the same designation
    "θ Cnc",
    "υ1 Hya",
    "ζ And",
    "κ Vir",
    "δ Hya",
    "α Crt",
    # θ1 Ori C, the brightest Trapezium star, used as the marker for M42. Four BSC5
    # entries share the θ1 Ori designation, hence the HR number.
    1895,
]

GREEK = {
    "Alp": "α",
    "Bet": "β",
    "Gam": "γ",
    "Del": "δ",
    "Eps": "ε",
    "Zet": "ζ",
    "Eta": "η",
    "The": "θ",
    "Iot": "ι",
    "Kap": "κ",
    "Lam": "λ",
    "Mu": "μ",
    "Nu": "ν",
    "Xi": "ξ",
    "Omi": "ο",
    "Pi": "π",
    "Rho": "ρ",
    "Sig": "σ",
    "Tau": "τ",
    "Ups": "υ",
    "Phi": "φ",
    "Chi": "χ",
    "Psi": "ψ",
    "Ome": "ω",
}

#: IAU WGSN proper names, keyed by the designation this script derives (Greek letter,
#: optional superscript digit, constellation; or Flamsteed number and constellation).
PROPER_NAMES = {
    "α CMa": "Sirius",
    "α Car": "Canopus",
    "α Boo": "Arcturus",
    "α Lyr": "Vega",
    "α Aur": "Capella",
    "β Ori": "Rigel",
    "α CMi": "Procyon",
    "α Eri": "Achernar",
    "α Ori": "Betelgeuse",
    "β Cen": "Hadar",
    "α Aql": "Altair",
    "α Tau": "Aldebaran",
    "α Sco": "Antares",
    "α Vir": "Spica",
    "β Gem": "Pollux",
    "α PsA": "Fomalhaut",
    "α Cyg": "Deneb",
    "β Cru": "Mimosa",
    "α Leo": "Regulus",
    "ε CMa": "Adhara",
    "α Gem": "Castor",
    "γ Cru": "Gacrux",
    "λ Sco": "Shaula",
    "γ Ori": "Bellatrix",
    "β Tau": "Elnath",
    "β Car": "Miaplacidus",
    "ε Ori": "Alnilam",
    "α Gru": "Alnair",
    "ζ Ori": "Alnitak",
    "ε UMa": "Alioth",
    "α UMa": "Dubhe",
    "α Per": "Mirfak",
    "δ CMa": "Wezen",
    "θ Sco": "Sargas",
    "ε Sgr": "Kaus Australis",
    "ε Car": "Avior",
    "η UMa": "Alkaid",
    "β Aur": "Menkalinan",
    "α TrA": "Atria",
    "γ Gem": "Alhena",
    "α Pav": "Peacock",
    "α UMi": "Polaris",
    "β CMa": "Mirzam",
    "α Hya": "Alphard",
    "α Ari": "Hamal",
    "β Cet": "Diphda",
    "σ Sgr": "Nunki",
    "θ Cen": "Menkent",
    "α And": "Alpheratz",
    "β And": "Mirach",
    "κ Ori": "Saiph",
    "β UMi": "Kochab",
    "γ UMi": "Pherkad",
    "α Oph": "Rasalhague",
    "β Per": "Algol",
    "β Leo": "Denebola",
    "ζ Pup": "Naos",
    "α CrB": "Alphecca",
    "ζ UMa": "Mizar",
    "β UMa": "Merak",
    "γ UMa": "Phecda",
    "δ UMa": "Megrez",
    "δ Ori": "Mintaka",
    "λ Ori": "Meissa",
    "ι Ori": "Hatysa",
    "α Dra": "Thuban",
    "γ Dra": "Eltanin",
    "β Dra": "Rastaban",
    "η Tau": "Alcyone",
    "27 Tau": "Atlas",
    "17 Tau": "Electra",
    "20 Tau": "Maia",
    "23 Tau": "Merope",
    "19 Tau": "Taygeta",
    "28 Tau": "Pleione",
    "16 Tau": "Celaeno",
    "21 Tau": "Asterope",
    "ε Tau": "Ain",
    "δ Sco": "Dschubba",
    "π Sco": "Fang",
    "σ Sco": "Alniyat",
    "υ Sco": "Lesath",
    "α Peg": "Markab",
    "β Peg": "Scheat",
    "γ Peg": "Algenib",
    "ε Peg": "Enif",
    "α Cas": "Schedar",
    "β Cas": "Caph",
    "γ Cyg": "Sadr",
    "β1 Cyg": "Albireo",
    "γ Aql": "Tarazed",
    "β Lyr": "Sheliak",
    "γ Lyr": "Sulafat",
    "β CMi": "Gomeisa",
    "η CMa": "Aludra",
    "α2 Lib": "Zubenelgenubi",
    "β Lib": "Zubeneschamali",
    "α Ser": "Unukalhai",
    "α Aqr": "Sadalmelik",
    "β Aqr": "Sadalsuud",
    "δ Cap": "Deneb Algedi",
    "ε Vir": "Vindemiatrix",
    "γ Vir": "Porrima",
    "γ1 Leo": "Algieba",
    "δ Leo": "Zosma",
    "α Lep": "Arneb",
    "β Eri": "Cursa",
    "α Cet": "Menkar",
    "β Ari": "Sheratan",
    "α1 Her": "Rasalgethi",
    "β Her": "Kornephoros",
    "ε Boo": "Izar",
    "α Col": "Phact",
}


def _designation(raw: str) -> str:
    flamsteed = raw[4:7].strip()
    bayer = raw[7:10].strip()
    superscript = raw[10:11].strip()
    constellation = raw[11:14].strip()
    if bayer:
        return f"{GREEK.get(bayer, bayer)}{superscript} {constellation}"
    if flamsteed:
        return f"{flamsteed} {constellation}"
    return ""


def _float(text: str) -> float | None:
    text = text.strip()
    return float(text) if text else None


def parse(lines: list[str]) -> list[dict]:
    """Parse the fixed-width V/50 records (byte positions from the catalogue ReadMe)."""
    stars = []
    for raw in lines:
        raw = raw.rstrip("\n").ljust(197)
        if not raw[75:77].strip():
            continue  # the handful of non-stellar entries carry no position
        hr = int(raw[0:4])
        ra = (int(raw[75:77]) + int(raw[77:79]) / 60 + float(raw[79:83]) / 3600) * 15.0
        dec = int(raw[84:86]) + int(raw[86:88]) / 60 + int(raw[88:90]) / 3600
        if raw[83] == "-":
            dec = -dec
        stars.append(
            {
                "hr": hr,
                "designation": _designation(raw),
                "ra": ra,
                "dec": dec,
                "pm_ra": _float(raw[148:154]) or 0.0,
                "pm_dec": _float(raw[154:160]) or 0.0,
                "vmag": _float(raw[102:107]),
            }
        )
    return stars


def select(stars: list[dict]) -> list[dict]:
    by_designation: dict[str, list[dict]] = {}
    for star in stars:
        by_designation.setdefault(star["designation"], []).append(star)
    by_hr = {s["hr"]: s for s in stars}

    chosen = {s["hr"]: s for s in stars if s["vmag"] is not None and s["vmag"] <= V_LIMIT}
    for extra in EXTRA_DESIGNATIONS:
        if isinstance(extra, int):
            chosen[extra] = by_hr[extra]
            continue
        matches = by_designation.get(extra, [])
        if len(matches) != 1:
            raise SystemExit(
                f"EXTRA_DESIGNATIONS entry {extra!r} matched {len(matches)} catalogue "
                "records. Give the HR number instead."
            )
        chosen[matches[0]["hr"]] = matches[0]

    missing = [d for d in PROPER_NAMES if d not in by_designation]
    if missing:
        raise SystemExit(f"PROPER_NAMES designations not found in BSC5: {missing}")
    return sorted(chosen.values(), key=lambda s: s["hr"])


def render(rows: list[dict], source: str, sha256: str, fetched: str) -> str:
    out = [
        '"""Bright Star Catalogue subset. GENERATED by scripts/build_star_subset.py; do not edit.',
        "",
        "Source: Hoffleit, D. & Warren, W. H., The Bright Star Catalogue, 5th Revised Ed.,",
        "1991 (bibliography key ``bsc5``), VizieR V/50 catalog.gz. NASA HEASARC lists the",
        "same catalogue (bsc5p) as public access.",
        f"Downloaded from: {source}",
        f"Downloaded on: {fetched}",
        f"SHA-256 of the downloaded file: {sha256}",
        "",
        "Columns: HR, designation, IAU proper name ('' if none), RA J2000 (deg),",
        "Dec J2000 (deg), proper motion in RA as BSC5 gives it (arcsec/yr, already",
        "multiplied by cos Dec), proper motion in Dec (arcsec/yr), V magnitude.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "ROWS: tuple[tuple[int, str, str, float, float, float, float, float], ...] = (",
    ]
    # A few designations cover two catalogue records (Castor, Mizar and Porrima are
    # resolved doubles). The proper name goes to the brighter record only, so a name
    # always resolves to one star.
    named: dict[str, int] = {}
    for s in sorted(rows, key=lambda r: r["vmag"]):
        if s["designation"] in PROPER_NAMES:
            named.setdefault(s["designation"], s["hr"])
    for s in rows:
        name = PROPER_NAMES[s["designation"]] if named.get(s["designation"]) == s["hr"] else ""
        out.append(
            f"    ({s['hr']}, {json.dumps(s['designation'], ensure_ascii=False)}, "
            f"{json.dumps(name)}, {s['ra']:.6f}, {s['dec']:.6f}, "
            f"{s['pm_ra']:.3f}, {s['pm_dec']:.3f}, {s['vmag']:.2f}),"
        )
    out.append(")")
    out.append("")
    return "\n".join(out)


def _download() -> tuple[bytes, str]:
    errors = []
    for url in SOURCES:
        try:
            with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310
                data = response.read()
            gzip.decompress(data)  # an HTML error page fails here, not later
            return data, url
        except Exception as exc:  # noqa: BLE001 - report every failure, then give up
            errors.append(f"{url}: {exc}")
    raise SystemExit(
        "Could not download BSC5 from any source. Download catalog.gz from VizieR V/50 "
        "by hand and pass it with --catalog.\n" + "\n".join(errors)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--catalog", type=Path, help="a local copy of V/50 catalog.gz")
    parser.add_argument(
        "--source-label", help="where the local copy came from (recorded in the header)"
    )
    parser.add_argument("--check", action="store_true", help="exit 1 if the table is stale")
    args = parser.parse_args()

    if args.catalog:
        data = args.catalog.read_bytes()
        source = args.source_label or f"local file {args.catalog.name}"
    else:
        data, source = _download()
    sha256 = hashlib.sha256(data).hexdigest()
    lines = gzip.decompress(data).decode("latin-1").splitlines()
    rows = select(parse(lines))

    if args.check:
        current = OUTPUT.read_text(encoding="utf-8")
        header_free = current.split("ROWS:", 1)[1]
        fresh = render(rows, source, sha256, "").split("ROWS:", 1)[1]
        if header_free != fresh:
            print(f"{OUTPUT} is stale: re-run scripts/build_star_subset.py", file=sys.stderr)
            return 1
        print(f"{OUTPUT} is up to date ({len(rows)} stars).")
        return 0

    fetched = dt.date.today().isoformat()
    OUTPUT.write_text(render(rows, source, sha256, fetched), encoding="utf-8")
    print(f"Wrote {len(rows)} stars to {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
