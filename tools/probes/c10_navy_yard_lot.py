"""Probe behind coastal questions Q50 to Q53: C10's coastal building loss on MapPLUTO lot 3020230001.

Read-only; prints figures, writes nothing. Run from the repository root:
    uv run --extra flood python tools/probes/c10_navy_yard_lot.py
Every figure quoted in Q50 to Q53 of docs/flood/coastal_questions.md is a line of this output.
"""

import json

import numpy as np
import pandas as pd
from flood_lab import paths
from flood_lab.checks import c10_buildings_loss as c10
from flood_lab.coastal import buildings as cb, buildings_loss as bl
from flood_lab.coastal.hazard import hazard_band
from flood_lab.curves import hazus
from flood_lab.risk import crc_adapter, event_loss as el

LOT = 3020230001.0
DOCK72 = "B-3426946"
cache = paths.CACHE
ex = el.read_exposures()
blds = ex[ex["asset_type"] == "building"].reset_index(drop=True)
table = pd.read_csv(c10.TRANSFER, dtype={"doitt_id": str}, low_memory=False)
lad_all = cb.load(c10.TRANSFER)
row_of = {loc: i for i, loc in enumerate(lad_all.ids)}
locs = blds["LocNumber"].tolist()
pos = np.array([row_of.get(x, -1) for x in locs])
wl_all = lad_all.wetting_levels()
wl = np.array([wl_all[p] if p >= 0 else np.nan for p in pos])
lut_a = hazus.read_assignment(cache / c10.LUT_A)
sphere = hazus.read_sphere_library(cache / c10.SPHERE)
yaml_curves = crc_adapter.load()
rain_ids = blds["curve_id"].fillna("").tolist()
coast_ids, coast_table = bl.coastal_assignment(blds, lut_a)
points = bl.curve_points(rain_ids + coast_ids, yaml_curves, sphere)
value = blds["value_mid_usd_2026"].to_numpy(float)
ffh = blds["ffh_m"].to_numpy(float)
flags = blds["basement"].to_numpy(dtype=object)
pub = pd.read_csv("site/flood/data/coastal/buildings/coastal_building_eal.csv")
insum = set(pub.loc[pub["in_coastal_sums"].astype(str) == "True", "LocNumber"])
sel_idx = np.array([j for j, x in enumerate(locs) if x in insum and np.isfinite(wl[j])])
lad = cb.BuildingLadder.from_rungs(
    lad_all.peaks, lad_all.depths[pos[sel_idx]], [locs[j] for j in sel_idx]
)
lot = blds["lot_bbl"].to_numpy(float)[sel_idx] == LOT
occ = blds["occupancy"].astype(str).to_numpy()[sel_idx]
res = np.array([o.startswith("RES") for o in occ])
is72 = np.array([locs[j] == DOCK72 for j in sel_idx])
band = hazard_band()
curves, _ = bl.building_curves(band)
u, _ = bl.draws()


def run(ids, val=None, f=None):
    b = bl.Buildings.of(
        lad,
        ffh_m=ffh[sel_idx] if f is None else f,
        basement=flags[sel_idx],
        curve_ids=[ids[j] for j in sel_idx],
        value=value[sel_idx] if val is None else val,
    )
    return {s: bl.year_table(b, curves[s], points, u)["loss"].mean(axis=1) for s in c10.SOURCES}


def show(tag, e):
    print(
        f"{tag:58s}",
        "  ".join(
            f"{s}: ${e[s].sum() / 1e6:6.2f}M (lot ${e[s][lot].sum() / 1e6:5.2f}M)"
            for s in c10.SOURCES
        ),
    )


base = run(coast_ids)
show("as published", base)
for s in c10.SOURCES:
    ref = pub.set_index("LocNumber").loc[[locs[j] for j in sel_idx], f"eal_{s}_usd"].to_numpy(float)
    assert np.allclose(base[s], ref, rtol=1e-5, atol=1), (s, abs(base[s] - ref).max())
print("reproduces the published per-building figures: yes")
v = value[sel_idx].copy()
v[is72] = 0.0
show("Dock 72 (B-3426946) left out", run(coast_ids, val=v))

mix = list(coast_ids)
for k, j in enumerate(sel_idx):
    if lot[k] and occ[k].startswith("RES"):
        mix[j] = "hazus_struct_559"  # the lot's own IND2 curve


print(
    "lot: buildings",
    int(lot.sum()),
    "RES",
    int((lot & res).sum()),
    "value $M",
    round(value[sel_idx][lot].sum() / 1e6, 1),
    "of which RES",
    round(value[sel_idx][lot & res].sum() / 1e6, 1),
)
# Sandy on the lot at replay depths
sd = table["sandy_replay_m"].to_numpy(float)[pos[sel_idx]]
md = table["motf_sandy_m"].to_numpy(float)[pos[sel_idx]]


def event(ids, depth, val):
    b = bl.Buildings.of(
        lad,
        ffh_m=ffh[sel_idx],
        basement=flags[sel_idx],
        curve_ids=[ids[j] for j in sel_idx],
        value=val,
    )
    d = np.where(np.isfinite(depth) & (depth >= cb.DRY_M), depth, 0.0)
    return np.nan_to_num(b.ratios_at(d[:, None], points)[:, 0]) * val


for tag, ids, val in (("as published", coast_ids, value[sel_idx]), ("both changes", mix, v)):
    for nm, dep in (("replay", sd), ("MOTF", md)):
        L = event(ids, dep, val)
        print(
            f"Sandy {nm:6s} {tag:14s}: all selected ${L.sum() / 1e6:6.1f}M, lot ${L[lot].sum() / 1e6:6.1f}M, wet on lot {int(((dep >= cb.DRY_M) & lot).sum())}, median depth on lot {np.nanmedian(dep[lot]):.2f} m"
        )

gl = bl.year_table(
    bl.Buildings.of(
        lad,
        ffh_m=ffh[sel_idx],
        basement=flags[sel_idx],
        curve_ids=[coast_ids[j] for j in sel_idx],
        value=value[sel_idx],
    ),
    curves["central_gauge"],
    points,
    u,
)
lv = np.asarray(gl["levels"]["level"])
loss = gl["loss"]
lotY = loss[lot].sum(axis=0)
print(
    "years (of %d) with a loss on the lot: %d; lot loss by year percentile 50/80/90/96/99: %s"
    % (
        lotY.size,
        int((lotY > 0).sum()),
        [round(float(np.percentile(lotY, q)) / 1e6, 1) for q in (50, 80, 90, 96, 99)],
    )
)
for q in (2, 5, 10, 25, 100):
    L = float(np.quantile(lv, 1 - 1 / q))
    k = np.argmin(abs(lv - L))
    print(
        f"  about the {q}-year level {L:.2f} m: lot loss ${lotY[k] / 1e6:.1f}M, buildings on lot with a loss {int((loss[lot][:, k] > 0).sum())}"
    )
bins = [(0, 1.5), (1.5, 2.0), (2.0, 2.5), (2.5, 3.0), (3.0, 9)]
for a, b_ in bins:
    m = (lv >= a) & (lv < b_)
    print(
        f"  level {a}-{b_} m: {int(m.sum())} years, share of lot EAL {lotY[m].sum() / lotY.sum():.2f}"
    )
g = table.set_index("LocNumber").loc[[locs[j] for j in sel_idx]]
print(
    "lot band ground median (m NAVD88) quartiles:",
    np.nanpercentile(g["band_ground_median_d5_m"].to_numpy(float)[lot], [0, 25, 50, 75, 100]).round(
        2
    ),
)

# --- the gauge record's own extreme-value curve (C8's fit on main), every return period ---
from flood_lab.coastal import parametric as pm

rec = pm.record_rows(pm.read_annual_csv())
tr = pm.sea_level_trend(rec)
print("trend keys", {k: v for k, v in tr.items() if not hasattr(v, "__len__")})
slope = [v for k, v in tr.items() if "slope" in k and "m_per_y" in k][0]
x = pm.at_sea_level(
    [r.year for r in rec],
    [r.max_m_navd88 if hasattr(r, "max_m_navd88") else r.max_m for r in rec],
    slope,
)
fit = pm.fit_gev(x)
print(
    "GEV on",
    fit.n if hasattr(fit, "n") else len(x),
    "years; 10/25/100/500-y levels:",
    [round(float(fit.level(t)), 3) for t in (10, 25, 100, 500)],
)
t = 1.0 / (1.0 - np.asarray(u, float))
lev = np.asarray(fit.level(np.clip(t, 1.01, 1e4)), float)
bb = bl.Buildings.of(
    lad,
    ffh_m=ffh[sel_idx],
    basement=flags[sel_idx],
    curve_ids=[coast_ids[j] for j in sel_idx],
    value=value[sel_idx],
)
L = np.nan_to_num(bb.losses(lev, points))
e = L.mean(axis=1)
print(
    f"gauge GEV at every return period: district ${e.sum() / 1e6:.2f}M a year, lot ${e[lot].sum() / 1e6:.2f}M, without Dock 72 ${e[~is72].sum() / 1e6:.2f}M"
)
cg = np.asarray(gl["levels"]["level"])
for q in (5, 10, 25, 50, 100, 500):
    print(
        f"  {q}-year level: gauge-joined curve {np.quantile(cg, 1 - 1 / q):.2f} m, gauge GEV {float(fit.level(q)):.2f} m"
    )

# --- an independent ground height: the City's footprint attribute (feet NAVD88) against the lidar band ---
fp = json.load(open(cache / "nyc-building-footprints" / "footprints-box.geojson"))
ge = {
    "B-" + str(f["properties"]["bin"]): f["properties"].get("ground_elevation")
    for f in fp["features"]
}
lid = g["band_ground_median_d5_m"].to_numpy(float)[lot]
city = np.array([float(ge.get(locs[j]) or np.nan) * 0.3048 for j in sel_idx])[lot]
ok = np.isfinite(city) & np.isfinite(lid)
d = lid[ok] - city[ok]
print(
    f"ground on the lot, lidar band median less the City footprint attribute: {int(ok.sum())} buildings, "
    f"median {np.median(d):+.2f} m, 10th to 90th percentile {np.percentile(d, 10):+.2f} to {np.percentile(d, 90):+.2f} m"
)
r72 = [f["properties"] for f in fp["features"] if str(f["properties"]["bin"]) == DOCK72[2:]][0]
print(
    "B-3426946 footprint attributes:",
    {k: r72.get(k) for k in ("construction_year", "height_roof", "ground_elevation")},
)
