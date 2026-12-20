"""M15a: sea maps on the JRC grid, the tally, sea against river, Beira's overlap, the LZW reader
and the page data (offline, synthetic)."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np
import pytest

from flood_lab.checks import m15a_coastal as m15a
from flood_lab.mozambique import coastal as co
from flood_lab.mozambique import coastal_sources as cs

NAN = np.nan


# ---------------------------------------------------------------------------- grids
def test_a_centre_on_an_edge_goes_east_and_south() -> None:
    g = co.CoarseGrid(west=0.0, north=0.0, dx=1.0, dy=1.0, height=3, width=3)
    assert g.col_of(np.array([0.5, 1.0, 2.0, 2.999])).tolist() == [0, 1, 2, 2]
    assert g.row_of(np.array([-0.5, -1.0, -2.0])).tolist() == [0, 1, 2]
    # within rounding of an edge, still east
    assert g.col_of(np.array([1.0 - 1e-12])).tolist() == [1]


def test_window_and_grid_of_window_agree() -> None:
    transform = (0.5, 0.0, -10.0, 0.0, -0.5, 10.0)
    window = co.window_of(transform, (-9.0, 8.0, -8.0, 9.5))
    assert window == (2, 1, 4, 4)
    g = co.grid_of_window(transform, window)
    assert g.bounds == (-9.0, 8.0, -8.0, 9.5)


def test_grid_of_centres_and_north_up() -> None:
    lat = np.array([-2.5, -1.5, -0.5])  # south first, as Deltares stores it
    values = np.arange(6).reshape(3, 2)
    flipped, lat_n = co.north_up(values, lat)
    assert lat_n.tolist() == [-0.5, -1.5, -2.5]
    assert flipped[0].tolist() == [4, 5]
    g = co.grid_of_centres(lat_n, np.array([10.5, 11.5]))
    assert (g.west, g.north, g.dx, g.dy, g.height, g.width) == (10.0, 0.0, 1.0, 1.0, 3, 2)


def test_sample_takes_the_containing_cell_and_nan_off_the_grid() -> None:
    coarse = np.array([[1.0, 2.0], [3.0, 4.0]], dtype=np.float32)
    out = co.sample(coarse, np.array([0, 1, 2]), np.array([-1, 0, 1]))
    assert np.isnan(out[:, 0]).all() and np.isnan(out[2]).all()
    assert out[:2, 1:].tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_sea_depth_keeps_only_depths_over_zero() -> None:
    raw = np.array([-9999.0, 0.0, 0.2, np.inf, 3.0], dtype=np.float32)
    d = co.sea_depth(raw, -9999.0)
    assert np.isnan(d[[0, 1, 3]]).all()
    assert d[[2, 4]].tolist() == pytest.approx([0.2, 3.0])


def test_edge_distance_in_cells() -> None:
    assert co.edge_distance(np.array([0.5, 1.25]), 0.0, 1.0) == pytest.approx(0.25)


def test_classes_are_half_open() -> None:
    assert co.classes(np.array([0.1, 0.5, 0.99, 1.0, 2.0, 7.0])).tolist() == [0, 1, 1, 2, 3, 3]
    shown = np.array([True, True, False, True])
    idx = co.display_index(np.array([0.1, 6.0, 1.0, NAN]), shown)
    assert idx.tolist() == [1, 5, 0, 0]


# ---------------------------------------------------------------------------- the tally
def hand_strip() -> dict:
    """Two provinces in a 2 x 3 strip; one pixel outside ADM0, one in permanent water."""
    sea = np.array([[[0.3, 1.5, NAN], [2.5, 0.7, 0.4]]], dtype=np.float32)  # one period
    sea = np.concatenate([sea, sea + 0.1])  # periods 10 and 100
    river = np.array([[True, False, True], [False, True, False]])
    water = np.array([[False, False, False], [False, True, False]])
    region = np.array([[1, 1, 2], [2, 2, 0]], dtype=np.uint8)
    adm0 = np.array([[True, True, True], [True, True, False]])
    area = np.full((2, 3), 2.0)
    people = np.array([[10.0, 20.0, 30.0], [40.0, 50.0, 60.0]])
    zero = np.zeros((2, 3))
    t = co.SeaTally(2, (10, 100), 100)
    counted = t.add(sea, river, water, region, adm0, [area, people, zero, zero])
    return {"t": t, "counted": counted}


def test_tally_counts_land_only_by_class_and_province() -> None:
    case = hand_strip()
    t: co.SeaTally = case["t"]
    # counted at 10 years: (0,0) 0.3, (0,1) 1.5, (1,0) 2.5; (1,1) in water, (1,2) outside ADM0
    assert case["counted"][0].tolist() == [[True, True, False], [True, False, False]]
    people = t.national[0, :, 1]
    assert people.tolist() == [10.0, 0.0, 20.0, 40.0]  # under 0.5, 0.5-1, 1-2, over 2
    assert t.flooded[1, 0, :, 1].sum() == 30.0  # province 1
    assert t.flooded[2, 0, :, 1].sum() == 40.0  # province 2
    assert t.sea_in_permanent_water_km2[0] == 2.0
    assert t.sea_outside_adm0_km2[0] == 2.0
    assert t.national_totals[1] == 150.0  # ADM0 people, (1,2) outside


def test_sea_against_river_at_100_years() -> None:
    t: co.SeaTally = hand_strip()["t"]
    sea_only, river_only, both = (t.overlap_national[c, 1] for c in range(3))
    # sea at 100: (0,0) (0,1) (1,0); river on land: (0,0) (0,2); (1,1) is permanent water
    assert (sea_only, river_only, both) == (60.0, 30.0, 10.0)
    assert sea_only + both == t.national[t.k100, :, 1].sum()


def test_cell_flags_mark_cells_with_a_counted_pixel() -> None:
    counted = np.array([[True, False, False, False], [False, False, False, True]])
    flags = co.cell_flags(counted, np.array([0, 0]), np.array([0, 0, 1, 1]), (1, 2))
    assert flags.tolist() == [[True, True]]


# ---------------------------------------------------------------------------- Beira
def test_csi_and_depth_summary() -> None:
    a = np.array([[True, True], [False, False]])
    b = np.array([[True, False], [True, False]])
    got = co.csi(a, b, np.ones((2, 1)))
    assert got == {"csi": pytest.approx(1 / 3), "both": 1.0, "first_only": 1.0, "second_only": 1.0}
    depth = np.array([[0.2, 6.0], [1.5, NAN]], dtype=np.float32)
    land = np.array([[True, True], [True, True]])
    s = co.depth_summary(depth, land, np.ones((2, 1)))
    assert s["wet_land_km2"] == 3.0
    assert s["share_over_5m"] == pytest.approx(1 / 3)
    assert s["km2_by_class"]["over 5 m"] == 1.0
    assert s["depth_max_m"] == pytest.approx(6.0)
    n = co.native_summary(depth)
    assert (n["wet_cells"], n["cells_over_5m"]) == (3, 1)


# ---------------------------------------------------------------------------- readers
def _lzw_encode(data: bytes) -> bytes:
    """A plain TIFF LZW encoder for the test (clear code first, early change)."""
    table = {bytes([i]): i for i in range(256)}
    codes, width, nxt, w = [256], 9, 258, b""
    widths = [9]
    for byte in data:
        wc = w + bytes([byte])
        if wc in table:
            w = wc
            continue
        codes.append(table[w])
        widths.append(width)
        table[wc] = nxt
        nxt += 1
        if nxt >= (1 << width) and width < 12:
            width += 1
        w = bytes([byte])
    codes.append(table[w])
    widths.append(width)
    codes.append(257)
    widths.append(width)
    bits = "".join(format(c, f"0{n}b") for c, n in zip(codes, widths, strict=True))
    bits += "0" * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


def test_lzw_round_trip() -> None:
    data = (np.array([0.0, -9999.0, 1.25, 1.25, 1.25, 7.5] * 200, dtype="<f4")).tobytes()
    # varied bytes so that the code width grows past 9 and 10 bits (under 4094 entries)
    data += np.random.default_rng(0).integers(0, 256, 1500, dtype=np.uint8).tobytes()
    assert cs.lzw_decode(_lzw_encode(data)) == data


def _tiff(path: Path, rows: np.ndarray) -> None:
    """A two-row LZW GeoTIFF, one row per strip, float32, nodata -9999."""
    h, w = rows.shape
    strips = [_lzw_encode(r.astype("<f4").tobytes()) for r in rows]
    entries = []
    body = b""
    base = 8
    offsets = []
    for s in strips:
        offsets.append(base + len(body))
        body += s
    extra_at = base + len(body)
    scale = struct.pack("<3d", 1.0, 1.0, 0.0)
    tie = struct.pack("<6d", 0, 0, 0, 10.0, 20.0, 0.0)
    nodata = b"-9999\0"
    so = struct.pack(f"<{h}I", *offsets)
    sc = struct.pack(f"<{h}I", *map(len, strips))
    extras = scale + tie + nodata + so + sc
    at = extra_at
    pos = {}
    for name, blob in (("scale", scale), ("tie", tie), ("nodata", nodata), ("so", so),
                       ("sc", sc)):  # fmt: skip
        pos[name] = at
        at += len(blob)
    entries = [
        (256, 3, 1, w), (257, 3, 1, h), (258, 3, 1, 32), (259, 3, 1, 5), (273, 4, h, pos["so"]),
        (277, 3, 1, 1), (278, 3, 1, 1), (279, 4, h, pos["sc"]), (339, 3, 1, 3),
        (33550, 12, 3, pos["scale"]), (33922, 12, 6, pos["tie"]), (42113, 2, 6, pos["nodata"]),
    ]  # fmt: skip
    ifd = struct.pack("<H", len(entries))
    for tag, kind, count, value in entries:
        ifd += struct.pack("<HHI", tag, kind, count) + struct.pack("<I", value)
    ifd += struct.pack("<I", 0)
    head = b"II" + struct.pack("<HI", 42, at)
    path.write_bytes(head + body + extras + ifd)


def test_lzw_strips_reads_a_window(tmp_path: Path) -> None:
    rows = np.array([[0.0, -9999.0, 1.5, 2.0], [3.0, 4.0, -9999.0, 0.25]], dtype=np.float32)
    path = tmp_path / "t.tif"
    _tiff(path, rows)
    with cs.LzwStrips(path) as t:
        assert (t.width, t.height, t.left, t.top, t.nodata) == (4, 2, 10.0, 20.0, -9999.0)
        assert t.read((1, 0, 4, 2)).tolist() == rows[:, 1:].tolist()


def test_index_window_uses_cell_centres() -> None:
    lat = np.array([-1.5, -0.5, 0.5])
    lon = np.array([9.5, 10.5, 11.5, 12.5])
    assert cs.index_window(lat, lon, (10.0, -1.0, 12.0, 1.0)) == (1, 3, 1, 3)
    with pytest.raises(ValueError):
        cs.index_window(lat, lon, (20.0, -1.0, 21.0, 1.0))


def test_range_file_reads_across_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = bytes(range(256)) * 4

    class Response:
        def __init__(self, content: bytes) -> None:
            self.content = content

        def raise_for_status(self) -> None:
            return None

    seen: list[str] = []

    def get(url: str, timeout: float, headers: dict) -> Response:
        seen.append(url)
        start, end = map(int, headers["Range"].removeprefix("bytes=").split("-"))
        return Response(payload[start : end + 1])

    import requests

    monkeypatch.setattr(requests, "get", get)
    f = cs.RangeFile("https://x/f.nc", "sig=secret", len(payload), block=100)
    f.seek(95)
    assert f.read(10) == payload[95:105]
    assert f.requests == 2 and f.read_bytes == 200
    assert all(u.endswith("?sig=secret") for u in seen)


# ---------------------------------------------------------------------------- page data
def fake_doc() -> dict:
    labels = co.SEA_LABELS
    row = {"area_km2": 1.0, "people": 2.0, "buildings": 3.0, "cropland_ha": 4.0}
    per = {"total": row, "by_class": {c: row for c in labels}}
    periods = {str(p): per for p in (2, 100, 1000)}
    over = {c: row for c in co.CATEGORIES}
    summary = co.depth_summary(np.array([[1.0, 6.0]]), np.array([[True, True]]), np.ones((1, 1)))
    native = co.native_summary(np.array([[1.0, 6.0]]))
    return {
        "created_at": "2026-12-20T00:00:00Z", "passed": None,
        "numbers": {"images": [{"file": "coastal_country_rp2.png", "view": "country",
                                "map": "aqueduct_1km", "return_period": 2, "bounds": [0, 0, 1, 1],
                                "coordinates": [], "grid": {}, "bytes": 1, "sha256": "x",
                                "cells_by_class": [1]}]},
        "tables": {
            "national": periods, "by_province": {"Sofala": periods},
            "sea_vs_river_rp100": {"national": over, "by_province": {"Sofala": over}},
            "beira": {"box": list(m15a.BEIRA),
                      "on_common_grid": {k: summary for k in ("aqueduct_1km", "deltares_90m")},
                      "native": {k: native for k in ("aqueduct_1km", "deltares_90m")},
                      "csi": {"aqueduct_1km|deltares_90m": {"csi": 0.5, "both": 1.0,
                                                            "first_only": 0.5,
                                                            "second_only": 0.5}}},
            "water_level_check": {"derived": False, "why": "files give depth", "depth_range_m": {}},
        },
    }  # fmt: skip


def test_page_data_is_self_describing_and_ordered(tmp_path: Path) -> None:
    page = json.loads(m15a.write_page(fake_doc(), tmp_path).read_text(encoding="utf-8"))
    assert page["label"] == "screening"
    assert page["return_periods"] == [2, 100, 1000]
    assert page["depth_classes"]["placeholder"] is True
    assert [c["token"] for c in page["legend"]["classes"]] == list(m15a.TOKENS)
    assert list(page["national"][0]["by_class"]) == list(co.SEA_LABELS)
    assert page["images"][0]["kind"] == "image" and "sha256" not in page["images"][0]
    assert page["beira"]["csi"][0]["pair"] == ["aqueduct_1km", "deltares_90m"]
    assert list(page["beira"]["maps"][0]["km2_by_class"]) == list(co.DISPLAY_LABELS)
    assert page["water_level_check"]["derived"] is False
    assert {"sources", "limits", "how_computed"} <= set(page)


def test_sea_tokens_are_in_tokens_css() -> None:
    from flood_lab.page_mozambique import TOKENS, token_colours

    colours = token_colours(TOKENS.read_text(encoding="utf-8"), m15a.TOKENS)
    river = token_colours(TOKENS.read_text(encoding="utf-8"), ("--c1", "--c2", "--c3", "--c4"))
    assert len(set(colours.values())) == len(m15a.TOKENS)
    assert not set(colours.values()) & set(river.values())
