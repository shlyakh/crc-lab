"""C9: depth at each building for each ladder rung, and the transfer function per building.

A coastal run is read through the rain route: the depth raster that ``at_assets.masked_depth``
makes from a run's ``zsmax.tif`` (same model, same grid, same masks: cells mostly under roofs and
cells holding water from the start are not read), and the 2 m band around each footprint's walls
of rule D-1 (``hazard.at_assets.building_wall_depths``).

* **Coastal depth rule (decision D7)** [P]: the still-water level at the building (highest peak
  level of the wet band pixels) less the median ground of its wall band, floored at 0
  (``wall_depths``), over the rain route's readable band pixels with the foreshore cut of D5
  (band pixels whose ground lies below NOAA's 1.01-year level at The Battery,
  ``buildings_loss.foreshore_level``, are not read). The deepest pixel with the cut (D5) and the
  rain study's rule D-1 are kept as comparisons. This is not the rain study's rule: rain and
  coastal depths at a building are not the same measure.

* **Transfer function** (plan C9 step 3): from the peak still-water level at the river boundary to
  depth at the building's walls, linear between rungs.
* **Dry threshold**: the rain study's, ``catalogue.WET_M`` (0.05 m) [P]. A building is wet at a
  rung when its depth there is at least that.
* **Wetting level**: the boundary peak at which the depth first reaches the dry threshold. Between
  the last dry and the first wet rung depth rises one for one with the level from that point up
  to the first wet rung's own depth (Q48, ``ONSET``), as below the lowest rung; where one for one
  would put water on the dry rung (``steep_onset``) the linear interpolation between the two
  rungs is kept. The plan's first rule (linear from the dry rung, ``onset="linear"``) is kept as a
  comparison. Below the wetting level the depth is 0. A building dry at the top rung has none.
* **Below the lowest rung** [P]: a building already wet at the lowest rung keeps that rung's
  difference between boundary peak and water at its walls, so depth falls one for one with the
  peak (as ``coastal.sites.Transfer`` does for the substations); its wetting level lies below the
  lowest rung and is flagged.
* **Above the top rung**: nothing is extrapolated; the depth is held at the top rung's and the
  levels so held are counted (plan C9 step 4).
* **Falls**: a run can give a building slightly less water on a higher rung (the solver's level
  at a wall moves by millimetres). The function uses the running maximum over the rungs, so it
  never falls; falls larger than ``FALL_TOL_M`` are counted by the check (plan's limit: none).
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from flood_lab.hazard.catalogue import WET_M

#: the dry threshold, m (the rain study's wet rule, ``catalogue.WET_M``) [P]
DRY_M = WET_M
#: a fall of depth between rungs larger than this is counted, m (plan C9's pass rule)
FALL_TOL_M = 0.01
#: decimals of a depth in the committed table (millimetres)
DECIMALS = 3
#: Q48: between the last dry and the first wet rung depth rises one for one with the level from
#: the point where it reaches the dry threshold ("one_for_one"), as below the lowest rung; the
#: plan's first rule interpolated linearly from the dry rung ("linear", kept as a comparison)
ONSET = "one_for_one"
ONSETS = ("one_for_one", "linear")
#: files a finished ladder run holds (the rain study's ``f4_catalogue.RUN_FILES`` and the record)
RUN_FILES = ("zsmax.tif", "balance.json", "run_run.json", "spec.json")


def column_of(peak_m: float) -> str:
    return f"depth_m_at_{round(peak_m * 100):03d}"


@dataclass(frozen=True)
class BuildingLadder:
    """Depth at the walls of every building on every rung (buildings x rungs, metres; NaN for a
    building whose wall band has no readable pixel)."""

    peaks: np.ndarray
    depths: np.ndarray
    ids: tuple[str, ...]
    dry_m: float = DRY_M
    onset: str = ONSET

    @classmethod
    def from_rungs(
        cls, peaks, depths, ids, dry_m: float = DRY_M, onset: str = ONSET
    ) -> BuildingLadder:
        if onset not in ONSETS:
            raise ValueError(f"onset must be one of {ONSETS}, got {onset!r}")
        p = np.asarray(peaks, float)
        d = np.asarray(depths, float)
        if d.ndim != 2 or d.shape != (len(ids), p.size):
            raise ValueError(f"depths {d.shape} for {len(ids)} buildings and {p.size} rungs")
        if p.size < 1 or np.any(np.diff(p) <= 0):
            raise ValueError("the rungs' peaks must rise")
        nan = np.isnan(d)
        partial = nan.any(axis=1) & ~nan.all(axis=1)
        if partial.any():
            first = [ids[i] for i in np.nonzero(partial)[0][:5]]
            raise ValueError(f"{int(partial.sum())} buildings read at some rungs only: {first}")
        if np.any(d[~nan] < 0):
            raise ValueError("a depth below 0")
        p.setflags(write=False)
        d.setflags(write=False)
        return cls(p, d, tuple(str(i) for i in ids), float(dry_m), onset)

    # --- per building --------------------------------------------------------------------------

    def read(self) -> np.ndarray:
        return ~np.isnan(self.depths).any(axis=1)

    @property
    def top_m(self) -> float:
        return float(self.peaks[-1])

    def monotone(self) -> np.ndarray:
        """The depths as the function uses them: the running maximum over the rungs."""
        return np.fmax.accumulate(self.depths, axis=1)

    def falls(self, tol_m: float = FALL_TOL_M) -> np.ndarray:
        """Per building: whether its depth falls by more than ``tol_m`` from one rung's running
        maximum to a higher rung."""
        d = self.depths
        if d.shape[1] < 2:
            return np.zeros(d.shape[0], bool)
        drop = self.monotone()[:, :-1] - d[:, 1:]
        return np.nan_to_num(drop, nan=0.0).max(axis=1) > tol_m

    def largest_fall_m(self) -> np.ndarray:
        if self.depths.shape[1] < 2:
            return np.zeros(self.depths.shape[0])
        drop = self.monotone()[:, :-1] - self.depths[:, 1:]
        return np.maximum(np.nan_to_num(drop, nan=0.0).max(axis=1), 0.0)

    def first_wet(self) -> np.ndarray:
        """Index of the first rung at which each building is wet; -1 when dry at the top, or not
        read."""
        wet = np.nan_to_num(self.monotone(), nan=0.0) >= self.dry_m
        return np.where(wet.any(axis=1), wet.argmax(axis=1), -1)

    def wet_at_lowest(self) -> np.ndarray:
        return self.first_wet() == 0

    def wetting_levels(self) -> np.ndarray:
        """The boundary peak at which each building's depth reaches the dry threshold; NaN when
        dry at the top rung or not read. Below the lowest rung, one for one. Between the last
        dry and the first wet rung: with ``onset="linear"`` interpolated linearly; with
        ``"one_for_one"`` (Q48) the first wet rung's depth less the dry threshold below that
        rung, but never below the linear rule's level (a steep onset, ``steep_onset``: one for
        one would wet the dry rung, so the linear rule holds)."""
        m = self.monotone()
        first = self.first_wet()
        out = np.full(len(self.ids), np.nan)
        p = self.peaks
        low = first == 0
        out[low] = p[0] - (m[low, 0] - self.dry_m)
        mid = first > 0
        j = np.nonzero(mid)[0]
        k = first[mid]
        d0, d1 = m[j, k - 1], m[j, k]
        lin = p[k - 1] + (self.dry_m - d0) / (d1 - d0) * (p[k] - p[k - 1])
        if self.onset == "one_for_one":
            lin = np.maximum(lin, p[k] - (d1 - self.dry_m))
        out[mid] = lin
        return out

    def steep_onset(self) -> np.ndarray:
        """Buildings whose first wet rung (above the lowest) holds more than the rise from the
        last dry rung plus the dry threshold: one for one from the onset would put water on the
        dry rung, so the linear rule is kept there."""
        m = self.monotone()
        first = self.first_wet()
        out = np.zeros(len(self.ids), bool)
        mid = first > 0
        j = np.nonzero(mid)[0]
        k = first[mid]
        out[j] = (m[j, k] - self.dry_m) > (self.peaks[k] - self.peaks[k - 1]) + 1e-12
        return out

    def depth(self, peak_m) -> np.ndarray:
        """Depth at every building for boundary peak(s) ``peak_m``: shape (buildings,) for one
        peak, (buildings, peaks) for several. Held at the top rung above it."""
        scalar = np.ndim(peak_m) == 0
        x = np.atleast_1d(np.asarray(peak_m, float))
        m = self.monotone()
        p = self.peaks
        xc = np.minimum(x, p[-1])
        if p.size == 1:
            inside = np.repeat(m[:, :1], x.size, axis=1)
        else:
            k = np.clip(np.searchsorted(p, xc, side="right") - 1, 0, p.size - 2)
            w = np.clip((xc - p[k]) / (p[k + 1] - p[k]), 0.0, 1.0)
            inside = m[:, k] + w * (m[:, k + 1] - m[:, k])
        below = m[:, :1] - (p[0] - xc)[None, :]
        d = np.where((xc < p[0])[None, :], below, inside)
        if self.onset == "one_for_one" and p.size > 1:
            first = self.first_wet()
            j = np.nonzero(first > 0)[0]
            k = first[j]
            pk = p[k][:, None]
            line = m[j, k][:, None] - (pk - xc[None, :])
            seg = xc[None, :] <= pk
            d[j] = np.where(seg, np.minimum(d[j], line), d[j])
        wl = self.wetting_levels()[:, None]
        d = np.where(np.isnan(wl), np.where(self.read()[:, None], 0.0, np.nan), d)
        d = np.where(np.isfinite(wl) & (x[None, :] < wl), 0.0, d)
        return d[:, 0] if scalar else d

    def above_top(self, levels) -> int:
        """How many of ``levels`` lie above the top rung (each is held at it)."""
        return int((np.asarray(levels, float) > self.top_m + 1e-9).sum())

    def wet_counts(self) -> np.ndarray:
        """Buildings wet at each rung (raw depths, the dry threshold)."""
        return (np.nan_to_num(self.depths, nan=0.0) >= self.dry_m).sum(axis=0)


# --- the committed table ----------------------------------------------------------------------


def _fmt(v: float) -> str:
    if v is None or not np.isfinite(v):
        return ""
    r = round(float(v), DECIMALS)
    return "0" if r == 0 else f"{r:.{DECIMALS}f}"


def table_text(ladder: BuildingLadder, doitt_ids, extra: dict[str, np.ndarray]) -> str:
    """One row per building: its id, footprint, whether it is read, depth at each rung (raw, as
    the run gave it), the wetting level, whether it lies below the lowest rung, the largest fall,
    then ``extra`` columns (each one value per building). Sorted by LocNumber."""
    wl = ladder.wetting_levels()
    low = ladder.wet_at_lowest()
    fall = ladder.largest_fall_m()
    read = ladder.read()
    head = ["LocNumber", "doitt_id", "read"] + [column_of(p) for p in ladder.peaks]
    head += ["wetting_level_m", "wet_at_lowest_rung", "largest_fall_m", *extra]
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(head)
    for i in sorted(range(len(ladder.ids)), key=lambda j: ladder.ids[j]):
        row = [ladder.ids[i], doitt_ids[i], str(bool(read[i]))]
        row += [_fmt(v) for v in ladder.depths[i]]
        row += [_fmt(wl[i]), str(bool(low[i])), _fmt(fall[i]) if read[i] else ""]
        row += [
            str(int(v[i])) if np.issubdtype(np.asarray(v).dtype, np.integer) else _fmt(v[i])
            for v in extra.values()
        ]
        writer.writerow(row)
    return buffer.getvalue()


#: decision D7: the coastal depth rule at a building
HEADLINE_RULE = "median_ground"
#: column prefixes of the committed table: the headline rule (D7, median ground), and two
#: comparisons: the deepest pixel with the foreshore cut (D5) and the rain rule D-1 alone
PREFIX = "depth_m_at_"
PREFIX_DEEPEST = "deepest_d5_depth_m_at_"
PREFIX_D1 = "rule_d1_depth_m_at_"


def read_table_text(
    text: str, dry_m: float = DRY_M, prefix: str = PREFIX, onset: str = ONSET
) -> BuildingLadder:
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise ValueError("the table has no rows")
    cols = [c for c in rows[0] if c.startswith(prefix)]
    if not cols:
        raise ValueError(f"the table has no column {prefix}*")
    peaks = [int(c.rsplit("_", 1)[1]) / 100 for c in cols]
    depths = [[float(r[c]) if r[c] else np.nan for c in cols] for r in rows]
    return BuildingLadder.from_rungs(peaks, depths, [r["LocNumber"] for r in rows], dry_m, onset)


def load(
    path: Path, dry_m: float = DRY_M, prefix: str = PREFIX, onset: str = ONSET
) -> BuildingLadder:
    """The transfer functions of every building from the committed table (``prefix`` picks the
    depth rule: ``PREFIX`` the headline, ``PREFIX_D1`` or ``PREFIX_MEDIAN`` the comparisons)."""
    return read_table_text(Path(path).read_text(encoding="utf-8"), dry_m, prefix, onset)


# --- reading runs -----------------------------------------------------------------------------


def finished(run: Path) -> bool:
    """A run has finished when its result files are all there and the solver exited cleanly."""
    if not all((run / n).exists() for n in RUN_FILES):
        return False
    record = json.loads((run / "run_run.json").read_text())
    return record.get("exit_code") == 0 and not record.get("timed_out")


def band_labels(shape: tuple[int, int], unreadable: np.ndarray, footprints) -> np.ndarray:
    """The wall band of every footprint on the 1 m pixels (1-based label, 0 none), by the rule
    of ``at_assets.building_wall_depths``: ``BAND_M`` around the footprint, outside it, one owner
    where bands overlap, nothing where ``unreadable`` (under any footprint, or not read)."""
    from rasterio import features

    from flood_lab.hazard import at_assets as aa

    bands = [g.buffer(aa.BAND_M).difference(g) for g in footprints.geometry]
    labels = features.rasterize(
        ((b, i + 1) for i, b in enumerate(bands) if not b.is_empty),
        out_shape=shape,
        transform=aa._square_transform(),
        dtype="int32",
    )
    return np.where(unreadable, 0, labels)


def band_stats(depth: np.ndarray, labels: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Deepest pixel (NaN when the band has no readable pixel) and pixels at least ``DRY_M`` deep,
    per footprint."""
    flat = labels.ravel()
    best = np.zeros(n + 1)
    np.maximum.at(best, flat, np.nan_to_num(depth, nan=0.0).ravel())
    readable = np.bincount(flat, minlength=n + 1)
    best[readable == 0] = np.nan
    wet = np.bincount(
        flat, weights=(np.nan_to_num(depth, nan=0.0) >= DRY_M).ravel(), minlength=n + 1
    )
    return best[1:], wet[1:].astype(np.int64)


def foreshore(ground: np.ndarray, foreshore_m: float) -> np.ndarray:
    """Decision D5 [P]: pixels whose ground lies below the foreshore level (ground the sea covers
    in an ordinary year). They are not read for coastal depth at a building, as the rain route
    does not read cells holding water from the start. NaN ground is left to the other masks."""
    g = np.asarray(ground, float)
    return np.isfinite(g) & (g < float(foreshore_m))


def band_ground(ground: np.ndarray, labels: np.ndarray, n: int) -> dict[str, np.ndarray]:
    """Per footprint, over the readable pixels of its band (``labels``): count, lowest, median
    ground (m; NaN when the band has none)."""
    flat = labels.ravel()
    on = flat > 0
    lab = flat[on]
    g = np.asarray(ground, float).ravel()[on]
    count = np.bincount(lab, minlength=n + 1)[1:]
    low = np.full(n + 1, np.inf)
    np.minimum.at(low, lab, g)
    low = np.where(np.isinf(low), np.nan, low)[1:]
    med = np.full(n, np.nan)
    if lab.size:
        order = np.lexsort((g, lab))
        ls, gs = lab[order], g[order]
        starts = np.searchsorted(ls, np.arange(1, n + 1), side="left")
        ends = np.searchsorted(ls, np.arange(1, n + 1), side="right")
        k = ends - starts
        has = k > 0
        lo = starts[has] + (k[has] - 1) // 2
        hi = starts[has] + k[has] // 2
        med[has] = (gs[lo] + gs[hi]) / 2
    return {"pixels": count.astype(np.int64), "lowest_m": low, "median_m": med}


def band_level(
    depth: np.ndarray, ground: np.ndarray, labels: np.ndarray, n: int, stat: str = "median"
) -> np.ndarray:
    """Per footprint, the median (``stat="median"``, as ``sites.site_level``) or highest
    (``stat="max"``) peak water level (depth + ground, m NAVD88) of the readable band pixels at
    least ``DRY_M`` deep; NaN when none is."""
    if stat not in ("median", "max"):
        raise ValueError(f"stat must be median or max, got {stat!r}")
    d = np.nan_to_num(np.asarray(depth, float), nan=0.0).ravel()
    flat = labels.ravel()
    wet = (flat > 0) & (d >= DRY_M)
    lab = flat[wet]
    z = d[wet] + np.asarray(ground, float).ravel()[wet]
    out = np.full(n, np.nan)
    if lab.size:
        order = np.lexsort((z, lab))
        ls, zs = lab[order], z[order]
        starts = np.searchsorted(ls, np.arange(1, n + 1), side="left")
        ends = np.searchsorted(ls, np.arange(1, n + 1), side="right")
        k = ends - starts
        has = k > 0
        if stat == "max":
            out[has] = zs[ends[has] - 1]
        else:
            out[has] = (zs[starts[has] + (k[has] - 1) // 2] + zs[starts[has] + k[has] // 2]) / 2
    return out


def median_ground_depth(level_m: np.ndarray, ground_median_m: np.ndarray) -> np.ndarray:
    """Decision D7: the substation-style depth, the band's median wet water level less the
    band's median ground, floored at 0; 0 when no band pixel is wet, NaN when the band has no
    readable pixel."""
    lv = np.asarray(level_m, float)
    g = np.asarray(ground_median_m, float)
    d = np.where(np.isfinite(lv), np.maximum(lv - g, 0.0), 0.0)
    return np.where(np.isfinite(g), d, np.nan)


def wall_depths(
    depth: np.ndarray, ground: np.ndarray, labels_d1: np.ndarray, n: int, shore: np.ndarray
) -> dict[str, np.ndarray]:
    """Depth at each footprint's walls by every rule, from one depth raster.

    ``labels_d1`` are the rain route's band pixels (``band_labels``: readable, outside every
    footprint); ``shore`` the foreshore pixels (``foreshore``, D5).

    * ``median_ground`` (decision D7, the headline): over the band's readable pixels with the
      foreshore cut, the highest peak water level of the pixels at least ``DRY_M`` deep (the
      water standing against the building; a median would mix in a separate, lower water body
      such as a courtyard filling through a sill), less the median ground of all those pixels,
      floored at 0. A band only partly reached is dry until that level exceeds the median
      ground. NaN when the band has no readable pixel.
    * ``median_ground_median_level``: the same with the median wet level (the alternative).
    * ``median_ground_no_cut``: the same without the foreshore cut (to count what the cut changes).
    * ``deepest_d5`` (comparison): the deepest pixel with the foreshore cut (D5).
    * ``deepest_d1`` (comparison): rule D-1, the rain study's deepest pixel.

    Also ``level_m`` and ``ground_median_m`` of the headline, per footprint."""
    labels = np.where(shore, 0, labels_d1)
    g = band_ground(ground, labels, n)
    g1 = band_ground(ground, labels_d1, n)
    level = band_level(depth, ground, labels, n, "max")
    level1 = band_level(depth, ground, labels_d1, n, "max")
    level_med = band_level(depth, ground, labels, n, "median")
    deepest5, _ = band_stats(depth, labels, n)
    deepest1, _ = band_stats(depth, labels_d1, n)
    return {
        "median_ground": median_ground_depth(level, g["median_m"]),
        "median_ground_no_cut": median_ground_depth(level1, g1["median_m"]),
        "median_ground_median_level": median_ground_depth(level_med, g["median_m"]),
        "deepest_d5": deepest5,
        "deepest_d1": deepest1,
        "level_m": level,
        "ground_median_m": g["median_m"],
    }


def replay_agreement(
    rung: np.ndarray, replay: np.ndarray, *, rung_peak_m: float, replay_peak_m: float
) -> dict:
    """Plan C9 (as C3): at buildings wet in both, the median of rung depth less replay depth,
    and that median less the difference of the two boundary peaks."""
    both = np.isfinite(rung) & np.isfinite(replay) & (rung >= DRY_M) & (replay >= DRY_M)
    gap = rung[both] - replay[both]
    med = float(np.median(gap)) if gap.size else float("nan")
    return {
        "buildings_wet_in_both": int(both.sum()),
        "wet_in_rung_only": int((np.nan_to_num(rung) >= DRY_M).sum() - both.sum()),
        "wet_in_replay_only": int((np.nan_to_num(replay) >= DRY_M).sum() - both.sum()),
        "peak_gap_m": round(rung_peak_m - replay_peak_m, 4),
        "median_gap_m": med,
        "median_gap_less_peak_gap_m": med - (rung_peak_m - replay_peak_m),
    }
