"""The stories' smooth maps of the forward trial's flood depths, from the committed cell files.

    uv run --extra flood python -m flood_lab.mozambique.story_surfaces [--check]

CRC Open stores river and coastal flood depth on H3 resolution 7 cells of about 6 km². The Risk
Explorer shows those cells. The Outlook and the Full Story show a drawing of them instead (owner,
24 Dec 2026): the same depth classes with the hexagon corners rounded off.

Reads only committed files (``site/mozambique/forward/data/``: ``decades_cells.json``,
``country.json``; ``site/mozambique/data/provinces.geojson``; the Beira box of
``site/mozambique/coastal/coastal.json``) and writes, under ``forward/data/surfaces/``,

- ``rflood_rp<rp>_<year>.png``: river flood depth, whole country, one image for each return period
  and climate of the chapter "By decade";
- ``rflood_joins_rp<rp>.png``: where the drawn footprint of ``footprint_m`` or deeper is in the
  first climate, and the climate in which each other place joins it;
- ``rflood_south.png``: the Limpopo and the south, more finely, for the chapter "The future";
- ``cflood_beira.png``: coastal flood depth round Beira in the last climate;
- ``surfaces.json``: where each image lies, its classes and the statement below.

Statement (``drawing``). A grid point takes the depth class of the cell it lies in (the nearest
cell centre within ``REACH`` of a cell's corner distance). Two Gaussians of ``SMOOTH_DEG`` degrees
are then run over the grid: one over wet (1) against not wet (0), one over the class number of the
wet points. The drawing is wet where the first is ``WET_SHARE`` or more, and its class there is
the second divided by the first, rounded. It is cut to the province outlines. ``WET_SHARE`` is
below one half so that a river one cell wide stays on the map; the price is that the drawing is a
little wider than the cells (``drawn_over_cells`` in the file says by how much). No figure of the
text is read from a drawing: every one is computed from the cell values.

The images follow ``layers.json``'s conventions (indexed PNG in the colours of ``tokens.css``, rows
repeated to be even in Web Mercator), so the stories repaint them in their own colours. The joins
images carry code colours (``join_codes``), one for each climate, which the story turns into its
change colours up to the climate picked.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import paths

DATA = Path("site/mozambique/forward/data")
FOLDER = DATA / "surfaces"
OUT = FOLDER / "surfaces.json"
PROVINCES = Path("site/mozambique/data/provinces.geojson")
COASTAL = Path("site/mozambique/coastal/coastal.json")

SEA = "crc:cflood"
DEPTH_TOKENS = ("--c0", "--c1", "--c2", "--c3", "--c4")
SEA_TOKENS = ("--sea-1", "--sea-2", "--sea-3", "--sea-4", "--sea-5")
#: grid of the whole-country images and of the two close ones, degrees
COUNTRY_DEG = 0.01
CLOSE_DEG = 0.004
BEIRA_DEG = 0.002
#: the Gaussian's width, degrees: about two thirds of the distance between two cell centres
SMOOTH_DEG = 0.015
#: the drawing is wet where the smoothed share of wet ground is at least this
WET_SHARE = 0.33
#: a grid point belongs to the nearest cell when within this share of the cell's corner distance
REACH = 0.93
#: the Limpopo and the south (west, south, east, north): this study's choice of view
SOUTH = (31.2, -26.9, 35.8, -21.0)
DRAWING_TOLERANCE = 0.002


def join_code(k: int) -> str:
    """The colour that stands for "joins in climate ``k``" in a joins image; no token has it."""
    return f"#fa00{k:02x}"


def cell_grid(
    lon: np.ndarray, lat: np.ndarray, corner_deg: float, bounds: tuple[float, ...], step: float
) -> np.ndarray:
    """For each grid point of ``bounds`` (north first) the index of the cell it lies in, -1 where
    it lies in none: the nearest centre, within ``REACH`` of the corner distance."""
    from scipy.spatial import cKDTree

    west, south, east, north = bounds
    cols, rows = int(round((east - west) / step)), int(round((north - south) / step))
    x = west + (np.arange(cols) + 0.5) * step
    y = north - (np.arange(rows) + 0.5) * step
    k = float(np.cos(np.radians((south + north) / 2)))
    gx, gy = np.meshgrid(x, y)
    distance, index = cKDTree(np.column_stack([lon * k, lat])).query(
        np.column_stack([gx.ravel() * k, gy.ravel()]), distance_upper_bound=REACH * corner_deg
    )
    return np.where(np.isfinite(distance), index, -1).reshape(rows, cols)


def drawing(classes: np.ndarray, step: float) -> np.ndarray:
    """A grid of depth classes (0 not wet, 1... the classes) with its edges rounded: the statement
    of the module."""
    from scipy.ndimage import gaussian_filter

    wet = (classes > 0).astype(np.float32)
    sigma = SMOOTH_DEG / step
    share = gaussian_filter(wet, sigma)
    level = gaussian_filter(classes.astype(np.float32), sigma)
    out = np.zeros(classes.shape, dtype=np.uint8)
    on = share >= WET_SHARE
    top = int(classes.max()) if classes.size else 0
    out[on] = np.clip(np.rint(level[on] / share[on]), 1, max(top, 1)).astype(np.uint8)
    return out


def joins(drawn: list[np.ndarray], deep_from: int) -> np.ndarray:
    """From the drawings of one return period, climate by climate: 1 where the first is at the
    footprint's class or deeper, 1 + k where climate k is the first that is, 0 elsewhere."""
    out = np.zeros(drawn[0].shape, dtype=np.uint8)
    out[drawn[0] >= deep_from] = 1
    for k in range(1, len(drawn)):
        out[(out == 0) & (drawn[k] >= deep_from)] = 1 + k
    return out


def _land() -> Any:
    import shapely

    features = json.loads((paths.ROOT / PROVINCES).read_text(encoding="utf-8"))["features"]
    return shapely.union_all(
        [
            shapely.geometry.shape(f["geometry"])
            for f in features
            if f["properties"]["kind"] == "outline"
        ]
    )


def _snap(bounds: tuple[float, ...], step: float) -> tuple[float, float, float, float]:
    w, s, e, n = bounds
    return (
        round(float(np.floor(w / step) * step), 6),
        round(float(np.floor(s / step) * step), 6),
        round(float(np.ceil(e / step) * step), 6),
        round(float(np.ceil(n / step) * step), 6),
    )


class Frame:
    """One image's place: its grid, which cell each grid point lies in, and the land."""

    def __init__(
        self, rings: list[list[float]], bounds: tuple[float, ...], step: float, land: Any
    ) -> None:
        import shapely

        from flood_lab.page_mozambique import row_repeats

        corners = [np.asarray(r, float).reshape(-1, 2) for r in rings]
        centres = np.array([c.mean(axis=0) for c in corners])
        k = np.cos(np.radians(centres[:, 1]))
        reach = [
            np.hypot((c[0, 0] - m[0]) * q, c[0, 1] - m[1])
            for c, m, q in zip(corners, centres, k, strict=True)
        ]
        corner_deg = float(np.median(reach))
        self.step = step
        self.bounds = _snap(bounds, step)
        self.cell = cell_grid(centres[:, 0], centres[:, 1], corner_deg, self.bounds, step)
        rows, cols = self.cell.shape
        x = self.bounds[0] + (np.arange(cols) + 0.5) * step
        y = self.bounds[3] - (np.arange(rows) + 0.5) * step
        self.land = shapely.contains_xy(land, *np.meshgrid(x, y))
        self.repeats = row_repeats(self.bounds[3], step, rows)
        # the area of a grid point, relative: for the share the drawing adds to the cells
        self.weight = np.cos(np.radians(y))[:, None] * np.ones((1, cols))

    def draw(self, classes: np.ndarray) -> tuple[np.ndarray, float]:
        """The drawing of one class per cell, and its wet area over that of the cells on land."""
        grid = np.where(self.cell >= 0, classes[self.cell], 0).astype(np.uint8)
        out = np.where(self.land, drawing(grid, self.step), 0).astype(np.uint8)
        cells = float(self.weight[(grid > 0) & self.land].sum())
        return out, (float(self.weight[out > 0].sum()) / cells if cells else 0.0)

    def png(self, index: np.ndarray, colours: list[tuple[int, int, int]]) -> bytes:
        from flood_lab.page_mozambique import _image

        return _image(index, self.repeats, [(0, 0, 0, 0)] + [(*c, 255) for c in colours])

    def where(self) -> dict[str, Any]:
        from flood_lab.page_mozambique import _corners

        rows, cols = self.cell.shape
        return {
            "bounds": list(self.bounds),
            "coordinates": _corners(self.bounds),
            "grid": {
                "rows": rows,
                "cols": cols,
                "row_deg": self.step,
                "col_deg": self.step,
                "row_repeats": "".join(str(r) for r in self.repeats),
            },
        }


def build(tokens_path: Path | None = None) -> tuple[dict[str, Any], dict[str, bytes]]:
    from flood_lab.page_mozambique import TOKENS, rgb, token_colours

    text = (tokens_path or TOKENS).read_text(encoding="utf-8")
    colour = token_colours(text, [*DEPTH_TOKENS, *SEA_TOKENS])
    depth_rgb = [rgb(colour[t]) for t in DEPTH_TOKENS]
    sea_rgb = [rgb(colour[t]) for t in SEA_TOKENS]

    cells = json.loads((paths.ROOT / DATA / "decades_cells.json").read_text(encoding="utf-8"))
    country = json.loads((paths.ROOT / DATA / "country.json").read_text(encoding="utf-8"))
    coastal_file = paths.ROOT / COASTAL
    land = _land()
    rps, periods = cells["return_periods"], cells["periods"]
    m = len(periods)
    deep_from = 1 + sum(1 for b in cells["breaks"] if cells["footprint_m"] >= b)
    text_of = np.array([[ord(ch) for ch in c] for c in cells["classes"]], dtype=np.int16)
    classes = np.where((text_of >= ord("1")) & (text_of <= ord("9")), text_of - ord("0"), 0)

    pngs: dict[str, bytes] = {}
    whole = Frame(cells["rings"], land.bounds, COUNTRY_DEG, land)
    files: dict[str, list[str]] = {}
    join_files: dict[str, str] = {}
    over: list[float] = []
    codes = [join_code(k) for k in range(1, m)]
    join_rgb = [depth_rgb[1], *(rgb(c) for c in codes)]
    for r, rp in enumerate(rps):
        drawn = []
        files[str(rp)] = []
        for k, period in enumerate(periods):
            index, share = whole.draw(classes[:, r * m + k])
            drawn.append(index)
            over.append(share)
            name = f"rflood_rp{rp}_{period['start']}.png"
            files[str(rp)].append(name)
            pngs[name] = whole.png(index, depth_rgb)
        join_files[str(rp)] = f"rflood_joins_rp{rp}.png"
        pngs[join_files[str(rp)]] = whole.png(joins(drawn, deep_from), join_rgb)

    rp = country["return_period"]
    at = rps.index(rp) * m + (m - 1)
    south = Frame(cells["rings"], SOUTH, CLOSE_DEG, land)
    index, south_over = south.draw(classes[:, at])
    pngs["rflood_south.png"] = south.png(index, depth_rgb)

    data: dict[str, Any] = {
        "page": "mozambique-story-surfaces",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.mozambique.story_surfaces",
        "from": ["decades_cells.json", "country.json"],
        "source_built_at": cells["built_at"],
        "method": {
            "smooth_deg": SMOOTH_DEG,
            "wet_share": WET_SHARE,
            "reach": REACH,
            "cut_to": "the province outlines",
        },
        "how": (
            "The source stores one depth for an H3 cell of about 6 km². The map is a drawing of "
            "those cells: each cell's depth class, with the edges rounded by a Gaussian of "
            f"{SMOOTH_DEG}° and cut to the country. It is a little wider than the cells along "
            "thin rivers. Every figure in the text is computed from the cell values, not from the "
            "drawing."
        ),
        "rflood": {
            "variable": cells["variable"],
            "return_periods": rps,
            "periods": periods,
            "footprint_m": cells["footprint_m"],
            "classes": [{"index": k + 1, "token": t} for k, t in enumerate(DEPTH_TOKENS)],
            "image": {**whole.where(), "files": files},
            "joins": {
                "files": join_files,
                "first": {"index": 1, "token": DEPTH_TOKENS[1]},
                "join_codes": codes,
            },
            "drawn_over_cells": {
                "least": round(min(over), 2),
                "most": round(max(over), 2),
            },
            "south": {
                "box": list(SOUTH),
                "return_period": rp,
                "period": periods[-1]["label"],
                "image": {**south.where(), "file": "rflood_south.png"},
                "drawn_over_cells": round(south_over, 2),
            },
        },
        "beira": None,
    }

    sea = next((v for v in country["variables"] if v["id"] == SEA), None)
    if sea is not None and coastal_file.is_file():
        box = json.loads(coastal_file.read_text(encoding="utf-8"))["beira"]["box"]
        edges = np.asarray(sea["breaks"], float)
        last = np.array(
            [np.nan if row[-1] is None else row[-1] for row in sea["cells"]["values"]], float
        )
        sea_classes = np.where(
            np.isnan(last) | (last <= 0), 0, 1 + np.searchsorted(edges, last, side="right")
        )
        beira = Frame(sea["cells"]["rings"], tuple(box), BEIRA_DEG, land)
        index, beira_over = beira.draw(sea_classes)
        pngs["cflood_beira.png"] = beira.png(index, sea_rgb)
        data["beira"] = {
            "variable": SEA,
            "box": box,
            "return_period": rp,
            "period": sea["periods"][-1]["label"],
            "classes": [{"index": k + 1, "token": t} for k, t in enumerate(SEA_TOKENS)],
            "image": {**beira.where(), "file": "cflood_beira.png"},
            "drawn_over_cells": round(beira_over, 2),
        }
    return data, pngs


def _atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def _same(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return {**a, "built_at": ""} == {**b, "built_at": ""}


def faults(root: Path = paths.ROOT) -> list[str]:
    """The committed files are what the generator writes now. The build time is left out and the
    images are compared with a tolerance (``DRAWING_TOLERANCE`` of their pixels): smoothing may
    round differently on another machine, and a drawing carries no figure of the text."""
    from flood_lab.page_mozambique import png_read

    out = root / OUT
    again = "run python -m flood_lab.mozambique.story_surfaces"
    if not out.is_file():
        return [f"missing: {OUT}; {again}"]
    data, pngs = build()
    have = json.loads(out.read_text(encoding="utf-8"))
    found = []
    if not _same(have, json.loads(json.dumps(data))):
        found.append(f"{OUT}: not current; {again}")
    for name, png in pngs.items():
        file = root / FOLDER / name
        if not file.is_file():
            found.append(f"missing: {FOLDER / name}; {again}")
            continue
        old, new = png_read(file.read_bytes()), png_read(png)
        if old.shape != new.shape or float((old != new).mean()) > DRAWING_TOLERANCE:
            found.append(f"{FOLDER / name}: not current; {again}")
    extra = sorted(p.name for p in (root / FOLDER).glob("*.png") if p.name not in pngs)
    found += [f"{FOLDER / name}: not written by the generator; delete it" for name in extra]
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with the committed files")
    args = parser.parse_args(argv)
    if args.check:
        found = faults()
        for line in found:
            print(line)
        print("story_surfaces: " + ("not current" if found else "current"))
        return 1 if found else 0
    data, pngs = build()
    out = paths.ROOT / OUT
    old = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None
    if old and _same(old, json.loads(json.dumps(data))):
        data["built_at"] = old["built_at"]  # nothing changed: keep the file as it is
    for name, png in pngs.items():
        _atomic(paths.ROOT / FOLDER / name, png)
    _atomic(out, (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    size = sum(len(p) for p in pngs.values())
    span = data["rflood"]["drawn_over_cells"]
    print(
        f"story_surfaces: {len(pngs)} images ({size / 1e6:.1f} MB) in {FOLDER}; the drawing covers "
        f"{span['least']} to {span['most']} times the area of the cells"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
