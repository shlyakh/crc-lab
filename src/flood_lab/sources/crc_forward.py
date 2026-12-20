"""CRC Open and the JRC flood maps over one box through crc-sdk (forward trial, part A).

The crc-sdk calls of the forward trial (``docs/flood/mozambique_forward_crcopen_cdt_plan.md``),
kept here because only ``sources/`` and ``risk/`` import crc-sdk (``tests/flood/
test_package_rules.py``). ``flood_lab.mozambique.forward_trial`` names the box, the cache and the
crc-docs notebook each call follows; nothing here is fitted or changed.

HTTPS is verified with certifi's bundle (``SSL_CERT_FILE``): the JRC server's chain is not in
macOS's own bundle (``docs/reports/u7-crc-1.3.0.md``). Verification is never turned off.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

Box = tuple[float, float, float, float]  # west, south, east, north


def runtime(cache: Path) -> Any:
    """A crc-sdk runtime with a reusable cache (crc_open_hazards.ipynb, cell 2)."""
    import certifi
    from crc_sdk import Cache, Runtime

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    return Runtime(cache=Cache.reuse(cache / "cache"))


def bounds(box: Box) -> Any:
    from crc_sdk import Bounds

    return Bounds(west=box[0], south=box[1], east=box[2], north=box[3])


def crc_open() -> Any:
    from crc_sdk import CRCOpen

    return CRCOpen()


def read_crcopen(variable: str, box: Box, target: Path, rt: Any) -> Any:
    """One CRC Open variable over the box, every period, written to ``target``."""
    target.parent.mkdir(parents=True, exist_ok=True)
    return (
        crc_open()
        .select(area=bounds(box), variables=variable)
        .write(target, overwrite=True, runtime=rt)
    )


def read_jrc(box: Box, target: Path, rt: Any) -> Any:
    """The JRC flood depth maps over the box (jrc_global_flood_hazard.ipynb, cell 4)."""
    from crc_sdk import JRC

    target.parent.mkdir(parents=True, exist_ok=True)
    return (
        JRC(product=JRC.Product.GLOFAS)
        .select(area=bounds(box))
        .write(target, overwrite=True, runtime=rt)
    )


def open_dataset(path: Path) -> Any:
    """A dataset written earlier by ``read_crcopen`` or ``read_jrc``."""
    from crc_sdk import Dataset

    return Dataset.open(path)


def evaluate(
    dataset: Any, assets: dict[str, list[Any]], return_periods: list[float], rt: Any
) -> Any:
    """The dataset's curves at the assets and return periods (crc_open_hazards.ipynb, cell 8)."""
    from crc_sdk import Assets

    return dataset.evaluate(Assets(assets)).return_periods(return_periods).read(runtime=rt)
