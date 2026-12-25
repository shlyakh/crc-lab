"""``just site-flood``: the gallery of visual tests is complete and up to date.

    python -m flood_lab.check_site

Fails when the gallery is missing, a record lacks a required key, a record names a figure that does
not exist (or whose copy under ``site/flood/tests/figures/`` is missing or differs), that folder
holds a file no record names (an orphan copy), a judged check lacks a numeric value or a stated
limit or an unjudged one its reason (``gallery.condition_faults``), a facts file does not load,
or the committed gallery or data cards differ from what the generators would write now; and,
for the flood page (F11), when a page file is missing, ``site/flood/data/page.json`` differs from
what ``python -m flood_lab.page`` writes now, or the FP10 card ``site/flood/data/f11/rerun.json``
and its record ``f11-rerun`` disagree, or a schematic of the asset classes is missing from
``docs/flood/figures/assets/`` or its page copy under ``site/flood/figures/assets/`` differs;
and, for the Demo 2 page (F11b, ``site/flood/triggers/``), when one of its files is missing,
``site/flood/data/page2.json`` differs from what ``python -m flood_lab.page2`` writes now, or a
figure it shows is not a current gallery copy; and, for the page's coastal section (C7), when
``site/flood/data/coastal/section.json`` or ``docs/flood/coastal_slide.md`` differs from what the
generators write now, or the committed ``provenance.json`` is incomplete.
Stands alone like the other projects' ``check_site`` modules; offline, from committed files only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import (
    coastal_provenance,
    coastal_slide,
    data_cards,
    page,
    page2,
    page_about,
    page_analyse,
    page_coastal,
    page_mozambique,
    paths,
)
from .checks import asset_schematics as schematics
from .facts import load
from .gallery import CONDITION_EXEMPT, Layout, condition_faults, figure_copy, record_faults, render


def faults(root: Path = paths.ROOT) -> list[str]:
    layout = Layout(root)
    found: list[str] = []
    if not layout.page.exists():
        found.append("missing: site/flood/tests/index.html (run `python -m flood_lab.gallery`)")
    records_ok = True
    named: set[str] = set()
    for path in sorted(layout.records.glob("*.json")) if layout.records.is_dir() else []:
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            found.append(f"record {path.name}: not valid JSON ({error})")
            records_ok = False
            continue
        problems = record_faults(document, f"record {path.name}")
        if problems:
            found += problems
            records_ok = False
            continue
        found += condition_faults(document, f"record {path.name}")
        for figure in document["figures"]:
            try:
                original, address = figure_copy(figure, layout)
            except ValueError as error:
                found.append(f"record {path.name}: {error}")
                records_ok = False
                continue
            if not original.is_file():
                found.append(f"record {path.name}: figure {figure} does not exist")
                records_ok = False
                continue
            named.add(address)
            copy = layout.tests / address
            if not copy.is_file() or copy.read_bytes() != original.read_bytes():
                found.append(
                    f"stale: site/flood/tests/{address} is missing or differs from {figure}"
                )
    if records_ok and layout.copies.is_dir():
        for path in sorted(p for p in layout.copies.rglob("*") if p.is_file()):
            address = path.relative_to(layout.tests).as_posix()
            if address not in named:
                found.append(
                    f"orphan: site/flood/tests/{address} is named by no record (run `python -m "
                    "flood_lab.gallery`, which removes it)"
                )
    facts_ok = True
    for path in sorted(layout.facts.glob("*.toml")) if layout.facts.is_dir() else []:
        try:
            load(path)
        except ValueError as error:
            found.append(f"facts {error}")
            facts_ok = False
    if records_ok and facts_ok:
        if layout.page.exists() and layout.page.read_text(encoding="utf-8") != render(layout):
            found.append(
                "stale: site/flood/tests/index.html differs from what `python -m "
                "flood_lab.gallery` writes now"
            )
        expected = data_cards.documents(layout.facts, layout.records)
        for name, text in expected.items():
            card = layout.data_cards / name
            if not card.exists() or card.read_text(encoding="utf-8") != text:
                found.append(
                    f"stale: docs/flood/data-cards/{name} is missing or differs from what "
                    "`python -m flood_lab.data_cards` writes now"
                )
        for name in data_cards.stale(layout.data_cards, expected):
            found.append(f"stale: docs/flood/data-cards/{name} has no facts file any more")
    return found


#: the flood page's own files (F11), with its coastal section (C7)
PAGE_FILES = (
    "index.html",
    "flood.js",
    "flood.css",
    "charts.js",
    "data/page.json",
    "coastal.js",
    "data/coastal/section.json",
)
#: the Demo 2 page's own files (F11b)
PAGE2_FILES = (
    "triggers/index.html",
    "triggers/triggers.js",
    "triggers/triggers.css",
    "data/page2.json",
)


def page_faults(root: Path = paths.ROOT) -> list[str]:
    """The flood page: its files exist, its data is current, the FP10 card matches its record."""
    site = root / paths.SITE.relative_to(paths.ROOT)
    found = [f"missing: site/flood/{name}" for name in PAGE_FILES if not (site / name).is_file()]
    if found:
        return found
    found += schematics.copies_faults(root)
    if (site / "data" / "page.json").read_text(encoding="utf-8") != page.render(root):
        found.append(
            "stale: site/flood/data/page.json differs from what `python -m flood_lab.page` "
            "writes now"
        )
    found += coastal_faults(root)
    card_path = site / "data" / "f11" / "rerun.json"
    record_path = site / "tests" / "records" / f"{page.RERUN_RECORD}.json"
    if card_path.is_file() != record_path.is_file():
        found.append("FP10: the re-run card and its record must be committed together")
    elif card_path.is_file():
        card = json.loads(card_path.read_text(encoding="utf-8"))
        numbers = json.loads(record_path.read_text(encoding="utf-8"))["numbers"]
        mid = {f: v["levels"]["mid"] for f, v in card["families"].items()}
        pairs = (
            ("site", card["site"]),
            ("height_m", card["height_m"]),
            ("eal_baseline_mid_usd", {f: v["eal_baseline"] for f, v in mid.items()}),
            ("avoided_eal_mid_usd", {f: v["avoided_eal"] for f, v in mid.items()}),
        )
        for key, value in pairs:
            if numbers.get(key) != value:
                found.append(f"FP10: record {page.RERUN_RECORD} {key} differs from rerun.json")
    return found


def coastal_faults(root: Path = paths.ROOT) -> list[str]:
    """The coastal section (C7): its data, the slide made from it and the provenance's shape."""
    site = root / paths.SITE.relative_to(paths.ROOT)
    found = []
    try:
        text = page_coastal.render(root)
    except (KeyError, ValueError, FileNotFoundError) as error:
        return [f"coastal: the section cannot be generated from the committed files ({error})"]
    if (site / "data" / "coastal" / "section.json").read_text(encoding="utf-8") != text:
        found.append(
            "stale: site/flood/data/coastal/section.json differs from what `python -m "
            "flood_lab.page` writes now"
        )
    slide = root / coastal_slide.OUT.relative_to(paths.ROOT)
    if not slide.is_file() or slide.read_text(encoding="utf-8") != coastal_slide.render(
        json.loads(text)
    ):
        found.append(
            "stale: docs/flood/coastal_slide.md differs from what `python -m "
            "flood_lab.coastal_slide` writes now"
        )
    prov = site / "data" / "coastal" / "provenance.json"
    if not prov.is_file():
        found.append("missing: site/flood/data/coastal/provenance.json")
    else:
        requirements = root / coastal_provenance.REQUIREMENTS.relative_to(paths.ROOT)
        doc = json.loads(prov.read_text(encoding="utf-8"))
        found += [f"provenance: {f}" for f in coastal_provenance.faults(doc, requirements)]
    return found


def page2_faults(root: Path = paths.ROOT) -> list[str]:
    """The Demo 2 page: its files exist and its data is current. Its figures are the gallery's
    copies, which ``faults`` holds equal to their originals; ``page2.build`` fails if one is not
    named by its record or the copy is missing."""
    site = root / paths.SITE.relative_to(paths.ROOT)
    found = [f"missing: site/flood/{name}" for name in PAGE2_FILES if not (site / name).is_file()]
    if found:
        return found
    try:
        text = page2.render(root)
    except (KeyError, ValueError) as error:
        return [f"page2: cannot be generated from the committed files ({error})"]
    if (site / "data" / "page2.json").read_text(encoding="utf-8") != text:
        found.append(
            "stale: site/flood/data/page2.json differs from what `python -m flood_lab.page2` "
            "writes now"
        )
    return found


#: the Analyse page's own files (design step 2, docs/design-guide.md)
ANALYSE_FILES = (
    "analyse/index.html",
    "analyse/analyse.js",
    "analyse/analyse.css",
    "data/analyse/area.json",
    "data/analyse/buildings.json",
)


#: what ``page_analyse.render`` raises on a missing or malformed input: a missing file, key or
#: ``usecols`` column (FileNotFoundError, KeyError, ValueError, with JSON and pandas parse errors),
#: a column read by attribute from a row (AttributeError), an empty list such as the outline's
#: features (IndexError), a lookup by ``next`` that finds nothing (StopIteration)
ANALYSE_ERRORS = (
    KeyError,
    ValueError,
    FileNotFoundError,
    AttributeError,
    IndexError,
    StopIteration,
)


def analyse_faults(root: Path = paths.ROOT) -> list[str]:
    """The Analyse page: its files exist and its data is what ``page_analyse`` writes now."""
    site = root / paths.SITE.relative_to(paths.ROOT)
    found = [f"missing: site/flood/{name}" for name in ANALYSE_FILES if not (site / name).is_file()]
    if found:
        return found
    try:
        texts = page_analyse.render(root)
    except ANALYSE_ERRORS as error:
        return [
            f"analyse: cannot be generated from the committed files "
            f"({type(error).__name__}: {error})"
        ]
    for name, text in texts.items():
        if (site / "data" / "analyse" / name).read_text(encoding="utf-8") != text:
            found.append(
                f"stale: site/flood/data/analyse/{name} differs from what "
                "`python -m flood_lab.page_analyse` writes now"
            )
    return found


#: the "my building" page's own files (docs/flood/my-building-brief.md); its data needs the
#: citywide tables in the cache, so it is checked for completeness here, not rebuilt
MINE_FILES = (
    "mine/index.html",
    "mine/mine.js",
    "mine/calc.js",
    "mine/mine.css",
    "mine/map.js",
    "data/mine/meta.json",
    "data/mine/curves.json",
    "data/mine/map/index.json",
)


def mine_faults(root: Path = paths.ROOT) -> list[str]:
    """The "my building" page: its files exist and every shard ``meta.json`` lists is there."""
    site = root / paths.SITE.relative_to(paths.ROOT)
    found = [f"missing: site/flood/{name}" for name in MINE_FILES if not (site / name).is_file()]
    if found:
        return found
    meta = json.loads((site / "data" / "mine" / "meta.json").read_text(encoding="utf-8"))
    listed = {f"{p}.json" for p in meta["shards"]}
    present = {f.name for f in (site / "data" / "mine" / "b").glob("*.json")}
    found += [f"missing: site/flood/data/mine/b/{n}" for n in sorted(listed - present)]
    found += [f"not in meta.json: site/flood/data/mine/b/{n}" for n in sorted(present - listed)]
    coastal = {f.stem for f in (site / "data" / "mine" / "coastal").glob("*.json")}
    if len(coastal) != meta["coastal"]["counts"]["save_points_used"]:
        found.append(
            f"site/flood/data/mine/coastal/: {len(coastal)} files, meta.json says "
            f"{meta['coastal']['counts']['save_points_used']}"
        )
    index = json.loads((site / "data" / "mine" / "map" / "index.json").read_text(encoding="utf-8"))
    tiles = {f.stem for f in (site / "data" / "mine" / "map").glob("*.json")} - {"index"}
    cells = set(index["cells"])
    found += [f"missing: site/flood/data/mine/map/{c}.json" for c in sorted(cells - tiles)]
    found += [
        f"not in map/index.json: site/flood/data/mine/map/{c}.json" for c in sorted(tiles - cells)
    ]
    return found


CITYWIDE_FILES = (
    "index.html",
    "citywide.js",
    "citywide.css",
    "data/meta.json",
    "data/nta.geojson",
)


def citywide_faults(root: Path = paths.ROOT) -> list[str]:
    """The citywide map page: its files exist, every building file ``meta.json`` names is there and
    no other, and the neighbourhood counts add up to the release's building count."""
    site = root / "site" / "citywide"
    found = [
        f"missing: site/citywide/{name}" for name in CITYWIDE_FILES if not (site / name).is_file()
    ]
    if found:
        return found
    meta = json.loads((site / "data" / "meta.json").read_text(encoding="utf-8"))
    geo = json.loads((site / "data" / "nta.geojson").read_text(encoding="utf-8"))
    listed = {n["file"] for n in meta["ntas"].values() if "file" in n}
    present = {f"b/{f.name}" for f in (site / "data" / "b").glob("*.json")}
    found += [f"missing: site/citywide/data/{n}" for n in sorted(listed - present)]
    found += [f"not in meta.json: site/citywide/data/{n}" for n in sorted(present - listed)]
    codes = {f["properties"]["nta"] for f in geo["features"]}
    if codes != set(meta["ntas"]):
        found.append("site/citywide/data/: nta.geojson and meta.json list different neighbourhoods")
    in_ntas = sum(f["properties"]["buildings"] for f in geo["features"])
    if in_ntas + meta["counts"]["nta_missing"] != meta["counts"]["buildings"]:
        found.append(
            f"site/citywide/data/nta.geojson: {in_ntas} buildings in neighbourhoods + "
            f"{meta['counts']['nta_missing']} without one != "
            f"{meta['counts']['buildings']} in the release"
        )
    return found


# the folder's index.html forwards to the Outlook; the Risk Explorer is in explorer/ (24 Dec 2026)
MOZAMBIQUE_FILES = (
    "index.html",
    "explorer/index.html",
    "explorer/mozambique.js",
    "explorer/mozambique.css",
    "design.css",
    "design.js",
)


def mozambique_faults(root: Path = paths.ROOT) -> list[str]:
    """The Mozambique river flood page: its files exist, every file the manifest names is there
    and no other, each image has the size and palette the manifest and tokens say, and every
    number ``meta.json`` takes from the M1 record still equals it. The images themselves need the
    JRC tiles in the cache, so they are checked, not rebuilt."""
    site = root / "site" / "mozambique"
    data = site / "data"
    found = [f"missing: site/mozambique/{n}" for n in MOZAMBIQUE_FILES if not (site / n).is_file()]
    found += [
        f"missing: site/mozambique/data/{n}"
        for n in ("layers.json", "meta.json")
        if not (data / n).is_file()
    ]
    if found:
        return found
    return page_mozambique.faults(data, root)


FORWARD_FILES = ("index.html", "data/forward.json", "data/loss.json")


def forward_faults(root: Path = paths.ROOT) -> list[str]:
    """The forward trial's files: the Chókwè page's files exist and its two data files agree on
    the cells, and so do the two whole-country files the Explorer reads. The data needs the
    trial's cache, so it is checked, not rebuilt."""
    site = root / "site" / "mozambique" / "forward"
    found = [
        f"missing: site/mozambique/forward/{n}" for n in FORWARD_FILES if not (site / n).is_file()
    ]
    if found:
        return found
    forward = json.loads((site / "data" / "forward.json").read_text())
    loss = json.loads((site / "data" / "loss.json").read_text())
    river = {c["id"] for c in forward["variables"][0]["cells"]}
    if {c["id"] for c in loss["variable"]["cells"]} != river:
        found.append("site/mozambique/forward/data/loss.json: cells differ from forward.json")
    # the whole-country files the Explorer's "Future climate (trial)" datasets read
    country_file, country_loss_file = (
        site / "data" / "country.json",
        site / "data" / "country_loss.json",
    )
    # all committed and read by the pages, so each is required (a missing one passed before the
    # review of 22 Dec 2026)
    missing = [
        f"missing: site/mozambique/forward/data/{f.name}"
        for f in (country_file, country_loss_file)
        if not f.is_file()
    ]
    if missing:
        return [*found, *missing]
    cells = json.loads(country_file.read_text())["variables"][0]["cells"]["ids"]
    if json.loads(country_loss_file.read_text())["layer"]["ids"] != cells:
        found.append(
            "site/mozambique/forward/data/country_loss.json: cells differ from country.json"
        )
    # the story's chapter "The future" is drawn from these files: its data file is current
    from flood_lab.mozambique import story_future

    found += story_future.faults(root)
    # the story's chapter "By decade": both files there, and the summary agrees with its cells
    from flood_lab.mozambique import forward_country

    found += forward_country.decades_faults(site / "data")
    # the stories' smooth maps are drawn from those cells: the images are current
    from flood_lab.mozambique import story_surfaces

    found += story_surfaces.faults(root)
    return found


COASTAL_RECORD = "site/flood/tests/records/m15a.json"


def coastal_mozambique_faults(root: Path = paths.ROOT) -> list[str]:
    """The present-day coastal screening (stage M15a): ``site/mozambique/coastal/coastal.json``
    equals what ``m15a_coastal.page_data`` makes of the record, and every image it lists is there.
    Both are offline: the record is committed, and the images need the cache, so they are only
    looked for, not rebuilt."""
    site = root / "site" / "mozambique" / "coastal"
    record_file, page_file = root / COASTAL_RECORD, site / "coastal.json"
    found = [f"missing: {f.relative_to(root)}" for f in (record_file, page_file) if not f.is_file()]
    if found:
        return found
    from flood_lab.checks import m15a_coastal

    page = json.loads(page_file.read_text())
    # through JSON, as the writer does, so tuples and lists compare equal
    want = json.loads(json.dumps(m15a_coastal.page_data(json.loads(record_file.read_text()))))
    if page != want:
        differ = sorted(k for k in set(page) | set(want) if page.get(k) != want.get(k))
        found.append(
            "site/mozambique/coastal/coastal.json differs from what m15a_coastal.page_data makes "
            f"of {COASTAL_RECORD} (keys: {', '.join(differ)}); run "
            "`python -m flood_lab.checks.m15a_coastal --page-only`"
        )
    found += [
        f"missing: site/mozambique/coastal/{i['file']} (listed in coastal.json)"
        for i in page.get("images", [])
        if not (site / i["file"]).is_file()
    ]
    return found


def main(root: Path = paths.ROOT) -> int:
    found = faults(root)
    found += page_faults(root) if not found else []
    found += page2_faults(root) if not found else []
    found += page_about.faults(root) if not found else []
    found += analyse_faults(root) if not found else []
    found += mine_faults(root) if not found else []
    found += citywide_faults(root) if not found else []
    found += mozambique_faults(root) if not found else []
    found += forward_faults(root) if not found else []
    found += coastal_mozambique_faults(root) if not found else []
    for line in found:
        print(line)
    if found:
        print(f"Flood lab: site check failed ({len(found)} problem(s))")
        return 1
    layout = Layout(root)
    records = len(list(layout.records.glob("*.json"))) if layout.records.is_dir() else 0
    sources = len(list(layout.facts.glob("*.toml"))) if layout.facts.is_dir() else 0
    print(f"Flood lab: gallery complete and current, {records} record(s), {sources} source(s)")
    print(
        f"Flood lab: every judged check states its value and limit; {len(CONDITION_EXEMPT)} "
        "record(s) exempt (flood_lab.gallery.CONDITION_EXEMPT)"
    )
    print("Flood lab: page data current, FP10 card and record agree")
    print("Flood lab: Analyse page data current (site/flood/data/analyse/)")
    print("Flood lab: Demo 2 page data current (site/flood/triggers/)")
    print("Flood lab: About page data and diagrams current (site/flood/about/)")
    print("Flood lab: citywide map data complete and adds up (site/citywide/data/)")
    print("Flood lab: Mozambique map data complete and agrees with the M1 record")
    print("Flood lab: Mozambique forward trial files present and agree (country, loss, decades)")
    print("Flood lab: Mozambique coastal page data equals its M15a record")
    return 0


if __name__ == "__main__":
    sys.exit(main())
