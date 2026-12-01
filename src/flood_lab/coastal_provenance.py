"""Provenance of the coastal stages' inputs (stage C7): ``site/flood/data/coastal/provenance.json``.

    python -m flood_lab.coastal_provenance

Merges what the fetches left behind, one entry per downloaded file: the committed source list
``src/flood_lab/coastal/data/sources.json`` (NOAA, CHS), the CHS fetch's
``data/cache/flood/coastal/chs/provenance.json``, the Sandy fetch's
``data/cache/flood/coastal/provenance_sandy.json`` (MOTF depth grid, CUDEM), the USGS STN answers
under ``data/cache/flood/coastal/usgs_stn/`` and the NOAA gauge answers under
``data/cache/flood/coastal/noaa/``. Checksums and sizes of the cached files are computed here; urls
are those the fetches or the C1 / C2 records recorded, never made up (a file whose address was not
recorded says so). ``used_in`` lists the coastal stages whose record names the file, or the
committed copy made from it, among its inputs.

The cache is git-ignored and absent in CI: this generator needs it, the committed JSON does not.
``faults`` checks the committed JSON's shape and that every dataset of requirements §5 is either
present or listed under ``not_obtained`` with its reason; the C7 record and the tests call it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

from . import paths
from .facts import load_all
from .records import sha256_file

OUT = paths.SITE / "data" / "coastal" / "provenance.json"
COASTAL_DATA = Path(__file__).resolve().parent / "coastal" / "data"
SOURCES = COASTAL_DATA / "sources.json"
CACHE = paths.CACHE / "coastal"
REQUIREMENTS = paths.DOCS / "coastal_requirements.md"
DATA_HEADING = "## 5. Data requirements"
#: the coastal records whose inputs say where each file went
STAGES = ("c0", "c1", "c2", "c3", "c4", "c5", "c6")
#: the USGS STN answers (addresses as fetched, from the C2 fetch; event 24 is "2012 Sandy")
STN = "https://api.waterdata.usgs.gov/stnservices"
STN_FILES = {
    "events.json": (f"{STN}/events/", "list of STN events"),
    "filteredhwms_sandy_NY.json": (
        f"{STN}/hwms/filteredhwms/?event=24&states=NY",
        "high-water marks, event 24, New York, filtered view",
    ),
    "hwms_sandy_raw.json": (f"{STN}/hwms/?event=24", "high-water marks, event 24, raw records"),
}
STN_LICENCE = (
    "not stated in the STN answers; USGS data are generally public domain with attribution "
    "asked (not confirmed for STN)"
)
REQUIRED = ("id", "dataset", "file", "url", "retrieved_utc", "vintage", "sha256", "bytes")
REQUIRED += ("licence", "ids", "used_in")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
#: datasets of requirements §5 that no file here carries, and why (read by ``build``)
NOT_OBTAINED = (
    {
        "dataset": "FEMA flood study",
        "item": "FEMA preliminary FIS (2013/2015) transects K-48 and K-49; effective 2007 FIS",
        "reason": "planning values read from requirements §12.1 (tag P) and used for the low "
        "hazard curve; not re-read from the FIS PDF",
        "used_in": ["c1", "c5", "c6"],
    },
    {
        "dataset": "Sandy high-water marks",
        "item": "USGS SIR 2015-5036 Table 7; USGS OFR 2013-1043 Table 6",
        "reason": "mark names, positions and heights above ground quoted from requirements §12.2; "
        "the report PDFs were not downloaded (the marks themselves were read from the STN "
        "database)",
        "used_in": ["c2"],
    },
    {
        "dataset": "Design levels",
        "item": "Con Edison 2015 capital filing, Appendix I (Case 13-E-0030); Climate Change "
        "Resilience Plan, Feb 2025 (Case 22-E-0222)",
        "reason": "Con Edison filings quoted from the requirements (§12.3, §12.5, §12.6), not "
        "downloaded: the design level +14.0 ft NAVD88, the Sandy statements and the project "
        "costs",
        "used_in": ["c5", "c6", "c7"],
    },
)
#: datasets of §5 that are inputs the rain study already holds (facts file id, committed file)
EXISTING = (
    ("Asset table", "osm-substations", "site/flood/data/substations.geojson"),
    (None, "usgs-3dep-1m", None),
)


def section5_datasets(path: Path = REQUIREMENTS) -> list[str]:
    """The first column of the table under requirements §5, as written there."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index(DATA_HEADING) + 1
    out: list[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("|") and not line.startswith("|---"):
            cell = line.strip("|").split("|")[0].strip()
            if cell and cell != "Dataset":
                out.append(cell)
    if not out:
        raise ValueError(f"no table under {DATA_HEADING!r} in {path}")
    return out


# --- inputs of the records ----------------------------------------------------------------------


def _record_inputs(root: Path) -> dict[str, set[str]]:
    """sha256 to the coastal stages whose record lists a file with it among its inputs."""
    found: dict[str, set[str]] = {}
    folder = root / paths.RECORDS.relative_to(paths.ROOT)
    for stage in STAGES:
        path = folder / f"{stage}.json"
        if not path.is_file():
            continue
        for item in json.loads(path.read_text(encoding="utf-8"))["inputs"]:
            found.setdefault(item["sha256"], set()).add(stage)
    return found


def _record_urls(root: Path) -> dict[str, str]:
    """Input path (from the repository root) to the url a record gave it, where one did."""
    found: dict[str, str] = {}
    folder = root / paths.RECORDS.relative_to(paths.ROOT)
    for stage in STAGES:
        path = folder / f"{stage}.json"
        if not path.is_file():
            continue
        for item in json.loads(path.read_text(encoding="utf-8"))["inputs"]:
            url = item.get("url", "")
            # the longest address wins: C1 gives the gauge request in full, C2 its base only
            if url and len(url) > len(found.get(item["path"], "")):
                found[item["path"]] = url
    return found


def _used(sha: str, inputs: dict[str, set[str]], copies: list[str] = ()) -> list[str]:
    stages = set(inputs.get(sha, set()))
    for c in copies:
        stages |= inputs.get(c, set())
    return sorted(stages, key=STAGES.index)


# --- entries ------------------------------------------------------------------------------------


def _file_facts(path: Path, root: Path) -> dict[str, Any]:
    return {
        "file": path.relative_to(root).as_posix(),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def _chs(root: Path, cache: Path, sources: dict, inputs: dict) -> list[dict[str, Any]]:
    prov = json.loads((cache / "chs" / "provenance.json").read_text(encoding="utf-8"))
    # the committed copy made from each downloaded file (sources.json "derived_from")
    copies: dict[str, list[tuple[str, str]]] = {}
    for name, s in sources["files"].items():
        derived = s.get("derived_from")
        for d in derived if isinstance(derived, list) else [derived] if derived else []:
            copies.setdefault(d["sha256"], []).append((name, s["sha256"]))
    out = []
    for p in prov:
        path = cache / "chs" / p["file"]
        facts = _file_facts(path, root)
        if facts["sha256"] != p["sha256"]:
            raise ValueError(f"{p['file']}: the cached file differs from the CHS fetch's record")
        made = copies.get(p["sha256"], [])
        vintage = "; ".join(
            x for x in (p.get("version"), f"file of {p['http_last_modified']}") if x
        )
        out.append(
            {
                "id": f"chs/{p['file']}",
                "dataset": "Hazard curves",
                "label": f"USACE CHS / NACCS, save point {p['save_point']}"
                if p.get("save_point")
                else f"USACE CHS / NACCS, {p['file']}",
                "url": p["url"],
                "retrieved_utc": p["retrieved_utc"],
                "vintage": vintage,
                "sea_level_epoch": "not stated in the files",
                "licence": p["licence"],
                "ids": {"save_point": p["save_point"]} if p.get("save_point") else {},
                "committed_copy": [
                    {"file": f"src/flood_lab/coastal/data/{n}", "sha256": s} for n, s in made
                ],
                "used_in": _used(p["sha256"], inputs, [s for _, s in made]),
                **facts,
            }
        )
    return out


def _noaa(root: Path, cache: Path, sources: dict, inputs: dict, urls: dict) -> list[dict]:
    folder = cache / "noaa"
    retrieved = (folder / "retrieved_utc.txt").read_text(encoding="utf-8").strip()
    files = sources["files"]
    licence = files["datums_8518750.json"]["licence"]
    out = []
    for path in sorted(folder.glob("*.json")):
        facts = _file_facts(path, root)
        doc = json.loads(path.read_text(encoding="utf-8"))
        name = path.name
        station = re.search(r"_(\d{7})", name)[1]
        committed = files.get(name)
        url = committed["url"] if committed else urls.get(facts["file"])
        if committed and committed["sha256"] != facts["sha256"]:
            raise ValueError(f"{name}: the committed copy differs from the cached download")
        if name.startswith("datums_"):
            vintage = f"tidal datum epoch {doc['epoch']}, accepted {doc['accepted']}"
            what = "published tidal datums"
        elif name.startswith("ewl_levels_"):
            vintage = "NOAA extreme water levels as served on the retrieval date (GEV, high)"
            what = "extreme water levels, exceedance levels"
        elif name.startswith("ewl_annuals_"):
            vintage = f"annual extremes, detrended, trend {doc['trendStartDate']} to "
            vintage += f"{doc['trendEndDate']}"
            what = "extreme water levels, annual extremes"
        elif name.startswith("wl6_"):
            data = doc["data"]
            vintage = f"6-minute water levels, quality '{data[0]['q']}' (verified), "
            vintage += f"{data[0]['t']} to {data[-1]['t']} GMT"
            what = "6-minute water levels, Sandy"
        else:
            vintage, what = "not stated", "NOAA CO-OPS answer"
        entry = {
            "id": f"noaa/{name}",
            "dataset": "Gauge record",
            "label": f"NOAA CO-OPS {station}, {what}",
            "url": url,
            "retrieved_utc": retrieved,
            "vintage": vintage,
            "licence": licence,
            "ids": {"station": station},
            "committed_copy": [
                {"file": f"src/flood_lab/coastal/data/{name}", "sha256": facts["sha256"]}
            ]
            if committed
            else [],
            "used_in": _used(facts["sha256"], inputs),
            **facts,
        }
        if url is None:
            entry["url_note"] = "address not recorded at retrieval; no record names the file"
        out.append(entry)
    return out


def _stn(root: Path, cache: Path, inputs: dict) -> list[dict[str, Any]]:
    folder = cache / "usgs_stn"
    retrieved = (folder / "retrieved_utc.txt").read_text(encoding="utf-8").strip()
    events = json.loads((folder / "events.json").read_text(encoding="utf-8"))
    sandy = next(e for e in events if e["id"] == 24)
    out = []
    for path in sorted(folder.glob("*.json")):
        facts = _file_facts(path, root)
        doc = json.loads(path.read_text(encoding="utf-8"))
        url, what = STN_FILES.get(path.name, (None, "STN answer"))
        entry = {
            "id": f"usgs_stn/{path.name}",
            "dataset": "Sandy high-water marks",
            "label": f"USGS Short-Term Network, {what}",
            "url": url,
            "retrieved_utc": retrieved,
            "vintage": f"STN database as served on the retrieval date; {len(doc)} item(s)",
            "licence": STN_LICENCE,
            "ids": {"event": f"{sandy['id']} ({sandy['name']})"},
            "committed_copy": [],
            "used_in": _used(facts["sha256"], inputs),
            **facts,
        }
        if url is None:
            entry["url_note"] = "address not recorded at retrieval; no record names the file"
        out.append(entry)
    return out


def _sandy(root: Path, cache: Path, inputs: dict) -> list[dict[str, Any]]:
    prov = json.loads((cache / "provenance_sandy.json").read_text(encoding="utf-8"))
    out = []
    for p in prov:
        path = cache / p["file"]
        facts = _file_facts(path, root)
        if facts["sha256"] != p["sha256"]:
            raise ValueError(f"{p['file']}: the cached file differs from the fetch's record")
        is_motf = p["file"].startswith("motf/")
        entry = {
            "id": p["file"],
            "dataset": "Sandy depth grid" if is_motf else "Bathymetry",
            "label": "FEMA MOTF Hurricane Sandy depth grid"
            if is_motf
            else "NOAA NCEI CUDEM 1/9 arc-second topobathymetry",
            "url": p["url"],
            "retrieved_utc": p["retrieved_utc"],
            "vintage": p["vintage"],
            "licence": p["licence"],
            "ids": {"item" if is_motf else "tile": p["id"]},
            "committed_copy": [],
            "used_in": _used(facts["sha256"], inputs),
            **facts,
        }
        if not entry["used_in"]:
            entry["note"] = "fetched but not used in a run (coastal_questions.md, Q10)"
        out.append(entry)
    return out


def _existing(root: Path, inputs: dict) -> list[dict[str, Any]]:
    """Inputs the rain study already holds: one line each, pointing at its facts file."""
    sources = {s.id: s for s in load_all(root / paths.FACTS.relative_to(paths.ROOT))}
    folder = root / paths.RECORDS.relative_to(paths.ROOT)
    c2 = json.loads((folder / "c2.json").read_text(encoding="utf-8"))
    out = []
    for dataset, fid, file in EXISTING:
        s = sources[fid]
        lic = s.fact("licence")
        addr = s.fact("address")
        entry: dict[str, Any] = {
            "id": f"facts/{fid}",
            "dataset": dataset,
            "label": s.title,
            "facts_file": f"src/flood_lab/facts/{fid}.toml",
            "checked_on": s.checked_on,
            "url": addr.source_url if addr else "",
            "licence": lic.observed if lic else "",
        }
        if file:
            path = root / file
            entry.update(_file_facts(path, root))
            entry["used_in"] = _used(entry["sha256"], inputs)
        else:
            # the lidar: the large cached tile mosaic, by the checksum the C2 record gives
            item = next(i for i in c2["inputs"] if i["path"].endswith("terrain/dem_1m.tif"))
            entry.update({"file": item["path"], "sha256": item["sha256"], "bytes": item["bytes"]})
            entry["used_in"] = _used(item["sha256"], inputs)
        out.append(entry)
    return out


def build(root: Path = paths.ROOT, cache: Path | None = None) -> dict[str, Any]:
    cache = cache or root / CACHE.relative_to(paths.ROOT)
    if not cache.is_dir():
        raise FileNotFoundError(
            f"{cache}: the coastal download cache is needed to write the provenance (it is "
            "git-ignored; the committed provenance.json stays as it is)"
        )
    sources = json.loads((root / SOURCES.relative_to(paths.ROOT)).read_text(encoding="utf-8"))
    inputs = _record_inputs(root)
    urls = _record_urls(root)
    entries = [
        *_chs(root, cache, sources, inputs),
        *_noaa(root, cache, sources, inputs, urls),
        *_stn(root, cache, inputs),
        *_sandy(root, cache, inputs),
    ]
    for e in entries:
        if not e["used_in"] and "note" not in e:
            e["note"] = "fetched; no coastal record names it among its inputs"
    datasets = section5_datasets(root / REQUIREMENTS.relative_to(paths.ROOT))
    existing = _existing(root, inputs)
    cover: dict[str, dict[str, list[str]]] = {
        d: {"entries": [], "not_obtained": []} for d in datasets
    }
    for e in [*entries, *existing]:
        if e["dataset"] in cover:
            cover[e["dataset"]]["entries"].append(e["id"])
    for n in NOT_OBTAINED:
        cover[n["dataset"]]["not_obtained"].append(n["item"])
    return {
        "generated_by": "python -m flood_lab.coastal_provenance",
        "about": "One entry per downloaded file used or fetched by the coastal stages C0 to C6: "
        "address, retrieval time (UTC), vintage, SHA-256 and size of the file as downloaded, "
        "licence, station / save point / event / tile id and the stages whose records name it "
        "(used_in, through the committed copy where there is one). Datasets of requirements §5 "
        "that were not downloaded are listed under not_obtained with the reason; inputs the "
        "rain study already holds are under existing, each with its facts file.",
        "entries": entries,
        "existing": existing,
        "not_obtained": list(NOT_OBTAINED),
        "datasets": cover,
    }


def render(root: Path = paths.ROOT, cache: Path | None = None) -> str:
    return json.dumps(build(root, cache), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


# --- shape (the committed file; no cache needed) -----------------------------------------------


def faults(doc: Any, requirements: Path = REQUIREMENTS) -> list[str]:
    """What is wrong with a provenance document; empty when it is complete."""
    if not isinstance(doc, dict):
        return ["provenance: not a JSON object"]
    found = [
        f"provenance: missing {k!r}"
        for k in ("entries", "existing", "not_obtained")
        if k not in doc
    ]
    if found:
        return found
    for e in doc["entries"]:
        name = e.get("id", "?")
        found += [f"entry {name}: missing {k!r}" for k in REQUIRED if k not in e]
        if not HEX64.match(str(e.get("sha256", ""))):
            found.append(f"entry {name}: sha256 is not 64 hex digits")
        if not isinstance(e.get("bytes"), int) or e["bytes"] <= 0:
            found.append(f"entry {name}: bytes must be a positive whole number")
        if not e.get("url") and not e.get("url_note"):
            found.append(f"entry {name}: no url and no note saying why")
        if not e.get("licence"):
            found.append(f"entry {name}: no licence")
        for c in e.get("committed_copy", []):
            if not HEX64.match(str(c.get("sha256", ""))):
                found.append(f"entry {name}: committed copy {c.get('file')} has no sha256")
    for e in doc["existing"]:
        name = e.get("id", "?")
        for k in ("facts_file", "file", "sha256", "bytes", "used_in", "licence"):
            if k not in e:
                found.append(f"existing {name}: missing {k!r}")
        if not HEX64.match(str(e.get("sha256", ""))):
            found.append(f"existing {name}: sha256 is not 64 hex digits")
    for n in doc["not_obtained"]:
        if not n.get("dataset") or not n.get("reason"):
            found.append(f"not_obtained {n!r:.60}: needs a dataset and a reason")
    present = {e["dataset"] for e in [*doc["entries"], *doc["existing"]] if e.get("dataset")}
    absent = {n.get("dataset") for n in doc["not_obtained"]}
    for d in section5_datasets(requirements):
        if d not in present and d not in absent:
            found.append(f"dataset {d!r} of requirements §5: neither present nor not_obtained")
    return found


def main() -> int:
    try:
        text = render()
    except FileNotFoundError as error:
        print(f"Coastal provenance: {error}")
        return 1
    problems = faults(json.loads(text))
    for p in problems:
        print(p)
    if problems:
        return 1
    write_text_atomic(OUT, text)
    doc = json.loads(text)
    print(
        f"Coastal provenance: wrote {OUT.relative_to(paths.ROOT)} ({len(doc['entries'])} files, "
        f"{len(doc['existing'])} existing inputs, {len(doc['not_obtained'])} not obtained)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
