"""Map tiles of the "my building" page (flood_lab.page_mine_map): grid, cutting, written files."""

from __future__ import annotations

import json

import geopandas as gpd
import pytest
import shapely

from flood_lab import page_mine_map as pm

GRID = pm.Grid(origin=(-74.0, 40.0), cell=0.01)


def test_cell_names_round_trip_with_the_grid() -> None:
    for col, row in [(0, 0), (3, 7), (-2, 5), (59, 44)]:
        name = GRID.name(col, row)
        assert GRID.parse(name) == (col, row)
        west, south, east, north = GRID.bounds(col, row)
        assert GRID.index(west + 1e-6, south + 1e-6) == (col, row)
        assert GRID.index(east - 1e-6, north - 1e-6) == (col, row)
        assert GRID.index(west, south) == (col, row)  # an edge belongs to the cell east and north
    assert GRID.index(-73.985, 40.015) == (1, 1)


def test_polygons_are_cut_to_cells_and_keep_short_properties() -> None:
    # a square across four cells, and a small square inside cell 1_1 only
    big = shapely.box(-73.995, 40.005, -73.985, 40.015)
    small = shapely.box(-73.988, 40.012, -73.987, 40.013)
    props = [{"k": "r", "s": 2, "c": 1}, {"k": "f", "a": "1"}]
    tiles = pm.tile([big, small], props, GRID, decimals=5)
    assert sorted(tiles) == ["0_0", "0_1", "1_0", "1_1"]
    for name, feats in tiles.items():
        box = shapely.box(*GRID.bounds(*GRID.parse(name)))
        for f in feats:
            assert f["type"] == "Feature"
            geom = shapely.geometry.shape(f["geometry"])
            assert geom.is_valid and box.buffer(1e-9).contains(geom)
    assert [f["properties"] for f in tiles["0_0"]] == [{"k": "r", "s": 2, "c": 1}]
    assert [f["properties"] for f in tiles["1_1"]] == props
    total = sum(
        shapely.geometry.shape(f["geometry"]).area
        for feats in tiles.values()
        for f in feats
        if f["properties"]["k"] == "r"
    )
    assert total == pytest.approx(big.area, rel=1e-6)


def test_pieces_of_one_class_in_a_cell_are_one_feature_and_rounded() -> None:
    a = shapely.box(-73.9991234567, 40.0011234567, -73.998, 40.002)
    b = shapely.box(-73.997, 40.003, -73.996, 40.004)
    tiles = pm.tile([a, b], [{"k": "r", "s": 0, "c": 2}] * 2, GRID, decimals=5)
    (feat,) = tiles["0_0"]
    assert feat["geometry"]["type"] == "MultiPolygon"
    coords = shapely.get_coordinates(shapely.geometry.shape(feat["geometry"]))
    assert all(round(v, 5) == v for v in coords.ravel())


def test_empty_cells_are_not_written(tmp_path) -> None:
    far = shapely.box(-73.955, 40.035, -73.954, 40.036)
    near = shapely.box(-73.999, 40.001, -73.998, 40.002)
    tiles = pm.tile([near, far], [{"k": "f", "a": "2"}] * 2, GRID)
    assert sorted(tiles) == ["0_0", "4_3"]  # the cells between hold nothing
    (tmp_path / "9_9.json").write_text("{}")  # a stale tile of an earlier run
    index = pm.write(tiles, tmp_path, {"tolerance_m": 1.0}, GRID)
    assert sorted(p.name for p in tmp_path.glob("*.json")) == ["0_0.json", "4_3.json", "index.json"]
    assert index["cells"] == ["0_0", "4_3"]
    assert index["grid"]["origin"] == [-74.0, 40.0] and index["grid"]["cell_deg"] == 0.01
    on_disk = json.loads((tmp_path / "4_3.json").read_text())
    assert on_disk["type"] == "FeatureCollection" and len(on_disk["features"]) == 1
    assert index["bytes"]["total"] == sum(
        (tmp_path / f"{c}.json").stat().st_size for c in index["cells"]
    )


def test_simplified_needs_feet_and_returns_degrees() -> None:
    square = shapely.box(985000, 190000, 985100, 190100)
    frame = gpd.GeoDataFrame({"code": [1]}, geometry=[square], crs="EPSG:2263")
    out = pm.simplified(frame, 1.0)
    assert out.crs.to_epsg() == 4326 and len(out) == 1
    with pytest.raises(ValueError):
        pm.simplified(frame.to_crs(4326), 1.0)


INDEX = pm.OUT / "index.json"


@pytest.mark.skipif(not INDEX.exists(), reason="map tiles not built")
def test_built_tiles_exist_and_keep_the_budget() -> None:
    index = json.loads(INDEX.read_text())
    assert index["cells"], "no tile listed"
    sizes = {}
    for name in index["cells"]:
        path = pm.OUT / f"{name}.json"
        assert path.exists(), name
        sizes[name] = path.stat().st_size
    assert max(sizes.values()) <= pm.MAX_TILE_BYTES
    assert index["bytes"]["total"] == sum(sizes.values())
    assert set(p.stem for p in pm.OUT.glob("*_*.json")) == set(index["cells"])
    assert [s["s"] for s in index["scenarios"]] == list(range(4))
    assert index["tolerance_m"] <= 3.0 and index["decimals"] >= 5
