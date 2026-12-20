"""Stage M15a's sources: the published coastal flood maps, fetched once into the cache.

    uv run --extra flood python -m flood_lab.checks.m15a_coastal --fetch

Network code only; the arithmetic is in ``coastal`` and runs offline on what is held here.
Everything lives under ``data/cache/flood/mozambique/coastal/``:

- ``aqueduct/``: WRI Aqueduct Floods coastal maps, the "historical, no subsidence" baseline, one
  global GeoTIFF per return period (about 46 MB each), downloaded whole with a checksum sidecar
  (``flood_lab.net``).
- ``deltares/``: Deltares Global Flood Maps v2021.06 on MERIT-DEM, sea level 2018. The 1 km files
  (about 14 MB) are downloaded whole; of the 90 m files (about 1.1 GB each) only a window around
  Beira is read with HTTP range requests and stored as ``<name>.beira.npz`` with a ledger (url,
  file size, ETag and Last-Modified of the whole file, bytes actually read, the window's indices).
  The blob store asks for a shared-access token from the Planetary Computer; the token is appended
  to each request and never written to the cache, the record or a sidecar.
- ``stac_deltares-floods.json``: the Planetary Computer's STAC collection, for the licence.

``LzwStrips`` is the lab's own reading of an Aqueduct file (LZW, one row per strip, predictor 1),
independent of GDAL, used by the check to read the Mozambique window a second time.
"""

from __future__ import annotations

import io
import json
import os
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net
from flood_lab.reference import jrc_maps

AQUEDUCT_BASE = "https://aqueduct.wridata.org/AqueductFloods20"
AQUEDUCT_PERIODS = (2, 5, 10, 25, 50, 100, 250, 500, 1000)
DELTARES_BASE = "https://deltaresfloodssa.blob.core.windows.net/floods/v2021.06/global/MERITDEM"
DELTARES_TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/deltaresfloodssa/floods"
DELTARES_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/deltares-floods"
DELTARES_PERIOD = 100
DELTARES_YEAR = 2018
#: read block of the range reader (bytes)
BLOCK = 4 * 1024 * 1024


def folder() -> Path:
    return cache.root() / "mozambique" / "coastal"


def aqueduct_name(period: int) -> str:
    return f"inuncoast_historical_nosub_hist_rp{period:04d}_0.tif"


def aqueduct_path(period: int, root: Path | None = None) -> Path:
    return (root or folder()) / "aqueduct" / aqueduct_name(period)


def deltares_name(resolution: str, period: int = DELTARES_PERIOD) -> str:
    return f"GFM_global_MERITDEM{resolution}_{DELTARES_YEAR}slr_rp{period:04d}_masked.nc"


def deltares_url(resolution: str, period: int = DELTARES_PERIOD) -> str:
    return f"{DELTARES_BASE}/{resolution}/{deltares_name(resolution, period)}"


def deltares_path(resolution: str, root: Path | None = None) -> Path:
    name = deltares_name(resolution)
    base = (root or folder()) / "deltares"
    return base / (name if resolution == "1km" else name + ".beira.npz")


# ---------------------------------------------------------------------------- Aqueduct
def fetch_aqueduct(*, live: bool, root: Path | None = None) -> dict[int, dict[str, Any]]:
    """Every return period's global file, held whole (downloaded when ``live`` and missing)."""
    return {
        p: net.fetch(
            f"{AQUEDUCT_BASE}/{aqueduct_name(p)}", aqueduct_path(p, root), live=live, timeout=300
        )
        for p in AQUEDUCT_PERIODS
    }


def lzw_decode(data: bytes) -> bytes:
    """TIFF LZW (MSB first, codes widen one code early, clear 256, end 257)."""
    out = bytearray()
    table = [bytes([i]) for i in range(256)] + [b"", b""]
    pos, total, width = 0, len(data) * 8, 9
    previous: bytes | None = None
    while pos + width <= total:
        at = pos >> 3
        word = int.from_bytes(data[at : at + 3].ljust(3, b"\0"), "big")
        code = (word >> (24 - (pos & 7) - width)) & ((1 << width) - 1)
        pos += width
        if code == 256:
            table, width, previous = table[:258], 9, None
            continue
        if code == 257:
            break
        if previous is None:
            entry = table[code]
        elif code < len(table):
            entry = table[code]
            table.append(previous + entry[:1])
        else:
            entry = previous + previous[:1]
            table.append(entry)
        out += entry
        previous = entry
        if len(table) + 1 >= (1 << width) and width < 12:
            width += 1
    return bytes(out)


class LzwStrips(jrc_maps.Tiff):
    """The lab's TIFF reader (``jrc_maps.Tiff``) extended to LZW strips without a predictor."""

    def _check(self) -> None:
        compression = self.tags.get("compression", 1)
        if compression != 5:
            raise jrc_maps.TiffError(f"{self.path.name}: expected LZW, found {compression}")
        self.tags["compression"] = 1
        try:
            super()._check()
        finally:
            self.tags["compression"] = compression

    def _block(self, number: int) -> np.ndarray:
        rows = min(self.block_height, self.height - number * self.block_height)
        count = int(self._counts[number])
        if count == 0:
            fill = self.nodata if self.nodata is not None else 0
            return np.full((rows, self.block_width), fill, dtype=self.dtype)
        self._file.seek(int(self._offsets[number]))
        raw = lzw_decode(self._file.read(count))
        return np.frombuffer(raw, dtype=self.dtype, count=rows * self.block_width).reshape(
            rows, self.block_width
        )


def read_window_rasterio(path: Path, window: tuple[int, int, int, int]) -> np.ndarray:
    """``(first col, first row, end col, end row)`` of band 1 through GDAL."""
    import rasterio
    from rasterio.windows import Window

    c0, r0, c1, r1 = window
    with rasterio.open(path) as src:
        return src.read(1, window=Window(c0, r0, c1 - c0, r1 - r0))


def aqueduct_profile(path: Path) -> dict[str, Any]:
    import rasterio

    with rasterio.open(path) as src:
        t = src.transform
        return {
            "width": src.width,
            "height": src.height,
            "dtype": src.dtypes[0],
            "nodata": src.nodata,
            "crs": src.crs.to_string() if src.crs else "",
            "transform": [t.a, t.b, t.c, t.d, t.e, t.f],
            "compress": src.profile.get("compress"),
            "tags": dict(src.tags()),
        }


# ---------------------------------------------------------------------------- Deltares
def sas_token(timeout: float = 60) -> str:
    """A shared-access token for the Deltares container (no key needed; about 45 minutes)."""
    with net.urlopen(DELTARES_TOKEN, timeout=timeout) as response:
        return json.loads(response.read())["token"]


class RangeFile(io.RawIOBase):
    """A read-only, seekable view of a remote file through HTTP range requests, in blocks.

    ``url`` is the public address; ``query`` (the token) is appended to every request and kept
    out of every ledger. ``read_bytes`` counts what was transferred.
    """

    def __init__(self, url: str, query: str, size: int, block: int = BLOCK) -> None:
        self.url, self.query, self.size, self.block = url, query, size, block
        self.pos = 0
        self.read_bytes = 0
        self.requests = 0
        self._blocks: dict[int, bytes] = {}

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def _get(self, number: int) -> bytes:
        if number not in self._blocks:
            import requests

            start = number * self.block
            end = min(self.size, start + self.block) - 1
            for attempt in range(4):
                try:
                    r = requests.get(
                        f"{self.url}?{self.query}",
                        timeout=120,
                        headers={"Range": f"bytes={start}-{end}", "User-Agent": net.USER_AGENT},
                    )
                    r.raise_for_status()
                    break
                except Exception:  # noqa: BLE001  retried, then raised
                    if attempt == 3:
                        raise
                    time.sleep(2 + 4 * attempt)
            if len(r.content) != end - start + 1:
                raise RuntimeError(f"range {start}-{end}: got {len(r.content)} bytes")
            self.read_bytes += len(r.content)
            self.requests += 1
            if len(self._blocks) > 64:
                self._blocks.clear()
            self._blocks[number] = r.content
        return self._blocks[number]

    def readinto(self, buffer: Any) -> int:
        view = memoryview(buffer).cast("B")
        want = min(len(view), self.size - self.pos)
        done = 0
        while done < want:
            number, offset = divmod(self.pos, self.block)
            data = self._get(number)[offset : offset + want - done]
            view[done : done + len(data)] = data
            done += len(data)
            self.pos += len(data)
        return done


def head(url: str, query: str) -> dict[str, Any]:
    import requests

    r = requests.head(f"{url}?{query}", timeout=60, headers={"User-Agent": net.USER_AGENT})
    r.raise_for_status()
    h = {k.lower(): v for k, v in r.headers.items()}
    return {
        "bytes": int(h["content-length"]),
        "etag": h.get("etag", ""),
        "last_modified": h.get("last-modified", ""),
    }


def index_window(lat: np.ndarray, lon: np.ndarray, box: Sequence[float]) -> tuple[int, ...]:
    """Indices ``(j0, j1, i0, i1)`` of the cells whose centre lies in ``box`` (w, s, e, n)."""
    west, south, east, north = box
    cols = np.nonzero((lon >= west) & (lon <= east))[0]
    rows = np.nonzero((lat >= south) & (lat <= north))[0]
    if cols.size == 0 or rows.size == 0:
        raise ValueError("the box holds no cell centre")
    return int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1


def read_deltares(handle: Any, box: Sequence[float]) -> dict[str, Any]:
    """The box of ``inun`` from an open HDF5/netCDF file, with its coordinates and attributes."""
    import h5py

    with h5py.File(handle, "r") as h:
        lat, lon = h["lat"][:], h["lon"][:]
        j0, j1, i0, i1 = index_window(lat, lon, box)
        d = h["inun"]
        values = d[0, j0:j1, i0:i1] if d.ndim == 3 else d[j0:j1, i0:i1]

        def attrs(obj: Any) -> dict[str, str]:
            return {
                k: (v.decode() if isinstance(v, bytes) else str(v))
                for k, v in obj.attrs.items()
                if k not in ("DIMENSION_LIST", "REFERENCE_LIST")
            }

        return {
            "inun": np.asarray(values, dtype=np.float32),
            "lat": lat[j0:j1],
            "lon": lon[i0:i1],
            "index": [j0, j1, i0, i1],
            "shape": list(d.shape),
            "chunks": list(d.chunks or []),
            "attrs": attrs(d),
            "global_attrs": attrs(h),
            "variables": sorted(h.keys()),
            "lat_first_last": [float(lat[0]), float(lat[-1])],
            "lon_first_last": [float(lon[0]), float(lon[-1])],
        }


def fetch_deltares(box: Sequence[float], *, root: Path | None = None) -> dict[str, Any]:
    """Download the 1 km file whole and read the box of the 90 m file; refuses to overwrite."""
    import requests

    base = (root or folder()) / "deltares"
    base.mkdir(parents=True, exist_ok=True)
    token = sas_token()
    done: dict[str, Any] = {}
    km = deltares_path("1km", root)
    if net.held(km) is None:
        url = deltares_url("1km")
        part = km.with_name(km.name + ".part")
        r = requests.get(f"{url}?{token}", timeout=300, headers={"User-Agent": net.USER_AGENT})
        r.raise_for_status()
        part.write_bytes(r.content)
        h = {k.lower(): v for k, v in r.headers.items()}
        if int(h.get("content-length", len(r.content))) != len(r.content):
            part.unlink()
            raise RuntimeError(f"{km.name}: size differs from the server's")
        os.replace(part, km)
        net.write_json(
            net.sidecar(km),
            {
                "url": url,
                "sha256": net.sha256(km),
                "bytes": km.stat().st_size,
                "retrieved_at": _now(),
                "last_modified": h.get("last-modified", ""),
                "etag": h.get("etag", ""),
                "token": "Planetary Computer SAS token, not stored",
            },
        )
    done["1km"] = net.held(km)
    fine = deltares_path("90m", root)
    if not fine.exists():
        url = deltares_url("90m")
        meta = head(url, token)
        remote = RangeFile(url, token, meta["bytes"])
        got = read_deltares(remote, box)
        ledger = {
            **meta,
            "url": url,
            "retrieved_at": _now(),
            "box": list(box),
            "bytes_read": remote.read_bytes,
            "requests": remote.requests,
            "block_bytes": remote.block,
            "token": "Planetary Computer SAS token, not stored",
            **{
                k: got[k]
                for k in (
                    "index",
                    "shape",
                    "chunks",
                    "attrs",
                    "global_attrs",
                    "variables",
                    "lat_first_last",
                    "lon_first_last",
                )
            },
        }
        part = fine.with_name(fine.name + ".tmp.npz")
        np.savez_compressed(
            part,
            inun=got["inun"],
            lat=got["lat"],
            lon=got["lon"],
            ledger=np.array(json.dumps(ledger, default=str)),
        )
        os.replace(part, fine)
    done["90m"] = load_deltares_window(fine)["ledger"]
    stac = (root or folder()) / "stac_deltares-floods.json"
    net.fetch(DELTARES_STAC, stac, live=True)
    return done


def load_deltares_window(path: Path) -> dict[str, Any]:
    with np.load(path) as held:
        return {
            "inun": held["inun"],
            "lat": held["lat"],
            "lon": held["lon"],
            "ledger": json.loads(str(held["ledger"])),
        }


def load_deltares_1km(path: Path, box: Sequence[float]) -> dict[str, Any]:
    with path.open("rb") as handle:
        got = read_deltares(handle, box)
    got["ledger"] = net.held(path)
    return got


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
