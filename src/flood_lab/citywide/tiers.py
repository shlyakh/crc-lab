"""W6: the Brooklyn detailed tier joined to the citywide table by BIN (requirements WR-10, D-17).

The Brooklyn study (F6, ``site/flood/data/f6/buildings.csv``) keys each building as ``B-<BIN>``
(``LocNumber``; the same BIN as ``lab_bin`` in ``assets_oed.csv``). The join is by that BIN and
nothing else: a study building whose BIN has no row in the citywide table is listed with a reason
and not forced onto another building (no fallback key; the plan's stop rule, W6). A joined
building keeps every screening column; it gains ``detailed_eal_usd`` (F6's event-table EAL, 2026
USD), ``detailed_value_usd`` (F6's mid value) and ``detailed_why`` (F6's failure where it has no
EAL). ``tier`` is ``both`` where a detailed EAL exists, else ``screening``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import paths

F6 = paths.SITE / "data" / "f6" / "buildings.csv"
EXPOSURES = paths.SITE / "data" / "exposures.csv"
#: plan W6: share of study buildings (minor structures left out, D-19) that may fail to join
LIMIT = 0.05
NOT_IN_TABLE = "BIN has no row in the citywide table"
NOT_IN_CITY = "BIN not in the city's building elevation table (bsin-59hv)"
NOT_WRITTEN = "BIN in the city's building elevation table but not in the page's records"
DUPLICATE = "BIN appears more than once in F6"


def read_detailed(path: Path = F6, exposures: Path | None = EXPOSURES) -> pd.DataFrame:
    """F6 buildings with ``bin`` and ``minor_structure`` (from ``exposures.csv``; False where it
    is not at hand)."""
    b = pd.read_csv(path)
    b = b[b["LocNumber"].astype(str).str.startswith("B-")].copy()
    b["bin"] = b["LocNumber"].str[2:]
    if exposures is not None and Path(exposures).exists():
        e = pd.read_csv(exposures, usecols=["LocNumber", "minor_structure"])
        b = b.merge(e, on="LocNumber", how="left")
    if "minor_structure" not in b:
        b["minor_structure"] = False
    b["minor_structure"] = b["minor_structure"].fillna(False).astype(bool)
    return b.reset_index(drop=True)


def summary(detailed: pd.DataFrame, unjoined: pd.DataFrame) -> dict:
    """Counts and dollars of the study buildings that did not join, both ways (D-19)."""
    n = len(detailed)
    minor = int(detailed["minor_structure"].sum())
    un = len(unjoined)
    un_minor = int(unjoined["minor_structure"].sum())
    eal = unjoined["eal_event_table"]
    return {
        "study_buildings": n,
        "joined": n - un,
        "unjoined": un,
        "unjoined_share": un / n if n else 0.0,
        "minor_structures": minor,
        "unjoined_minor_structures": un_minor,
        "unjoined_excluding_minor": un - un_minor,
        "unjoined_share_excluding_minor": (un - un_minor) / (n - minor) if n > minor else 0.0,
        "limit": LIMIT,
        "reasons": {str(k): int(v) for k, v in unjoined["reason"].value_counts().items()},
        "unjoined_eal_usd": round(float(eal.sum()), 0),
        "unjoined_with_eal_above_0": int((eal > 0).sum()),
        "unjoined_without_eal": int(eal.isna().sum()),
        "study_eal_usd": round(float(detailed["eal_event_table"].sum()), 0),
        "decision": "D-19 (Yuri, 10 Dec 2026): option d; missing buildings listed, not forced",
    }


def join(
    bins: pd.Series, detailed: pd.DataFrame, city_bins: set[str] | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(per table row: ``detailed_eal_usd``, ``detailed_value_usd``, ``detailed_why``, ``tier``;
    the F6 buildings that did not join, with ``reason``). ``city_bins`` (the BINs of the city's
    elevation table, if at hand) splits the reason for a missing BIN."""
    counts = detailed["bin"].value_counts()
    dup = detailed["bin"].isin(counts[counts > 1].index)
    present = detailed["bin"].isin(set(bins))
    ok = present & ~dup
    reason = np.where(dup, DUPLICATE, "")
    missing = ~present & ~dup
    if city_bins is None:
        reason = np.where(missing, NOT_IN_TABLE, reason)
    else:
        in_city = detailed["bin"].isin(city_bins)
        reason = np.where(missing & in_city, NOT_WRITTEN, reason)
        reason = np.where(missing & ~in_city, NOT_IN_CITY, reason)
    cols = ["LocNumber", "bin", "eal_event_table", "failure"]
    cols += ["minor_structure"] if "minor_structure" in detailed else []
    unmatched = detailed.loc[~ok, cols].copy()
    unmatched["reason"] = reason[~ok.to_numpy()]
    d = detailed[ok].set_index("bin")
    out = pd.DataFrame(index=bins.index)
    b = bins.to_numpy(object)
    out["detailed_eal_usd"] = d["eal_event_table"].reindex(b).to_numpy(float)
    out["detailed_value_usd"] = d["value_mid_usd_2026"].reindex(b).to_numpy(float)
    failure = d["failure"].reindex(b).fillna("").astype(str).to_numpy(object)
    joined = pd.Series(b).isin(d.index).to_numpy()
    out["detailed_why"] = np.where(
        joined & np.isnan(out["detailed_eal_usd"].to_numpy()), failure, ""
    )
    out["tier"] = np.where(out["detailed_eal_usd"].notna(), "both", "screening")
    out["detailed_joined"] = joined
    return out, unmatched.reset_index(drop=True)
