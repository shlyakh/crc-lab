# W5: Colab install test and notebook

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 1:30, plus about 0:20 for the two routes Yuri asked for on 10 Dec. **Verdict: not judged**
(the install test needs Colab; Yuri runs it, amendment A-9). The notebook runs top to bottom in both modes. Cut line not taken.

## Install test (WR-16): for Yuri

`docs/flood/notebooks/colab_install_test.ipynb`, one cell: the pinned versions (crc-sdk 1.2.0, crc-framework 1.2.0,
copied from `src/lab_common/__init__.py` `PINNED`), Python version, whether pip finds a wheel (download with
`--only-binary=:all:`) or would build from source, install time, an import check, and `RESULT: pass/fail`
(under 60 s). crc-framework 1.2.0 has manylinux wheels for cp311–cp314, so a wheel is expected on Colab's Python.

Result: **to be filled in by Yuri** (paste the printed lines here).

## Notebook (WR-17): `docs/flood/notebooks/flood_nyc_start.ipynb`

One notebook for both routes (Yuri, 10 Dec: try both): the first code cell finds out where it runs and the engine
cells skip themselves where the engine is absent, so the two routes share every data-loading and table cell.

| | Colab, table only | Local, with the engine |
|---|---|---|
| Detected by | `'google.colab' in sys.modules` (or `FLOOD_NYC_SIMULATE_COLAB=1`) | `flood_lab` imports |
| Data | release by URL, `https://github.com/shlyakh/crc-lab/releases/download/flood-nyc-v0.1/...` | `data/release/flood-nyc-v0.1/` if built, else the release URL |
| Needs | nothing beyond Colab's pandas and pyarrow; not the repo | the repo environment (`uv sync --extra flood --group dev`) |
| Step 4 | the table's break-even, formula checked on every row | also recomputes one building (the median home of the list) through the engine, through CRC, and asserts the table row equals it (rain EAL low, high, Atlas 14, fill's avoided EAL; rtol 1e-12) |
| Step 5 | table-only exercise (share avoided, life, cost) | also a measure of one's own: a function on curve points (the `risk/measures.py` contract, same domain), run through the engine's per-year path for the neighborhood (`citywide.measures.avoided_rain`) with break-even |

`FLOOD_NYC_RELEASE_BASE` overrides where the files come from (URL ending in `/` or a folder).

### How Yuri runs each version

- **Colab:** publish the release first (the printed `gh release create` command), then open
  `https://colab.research.google.com/github/shlyakh/crc-lab/blob/main/docs/flood/notebooks/flood_nyc_start.ipynb`
  (the notebook must be on `main` for that address; before merging, replace `main` by `flood/citywide-w`, once
  the branch is pushed) and choose *Runtime → Run all*.
- **Local:** in `/Users/yuri/work/crc/wt-citywide` (or the main checkout after merging), `just flood-nyc-release`
  if `data/release/flood-nyc-v0.1/` is not built yet, then `just flood-nyc-notebook` (Jupyter Lab), or open the
  file in VS Code with the repo's `.venv` as kernel.

### Runs (10 Dec 2026), outputs cleared before commit

- Local mode: `cd docs/flood/notebooks && uv run --extra flood --group dev jupyter nbconvert --to notebook
  --execute flood_nyc_start.ipynb --output /tmp/local_run.ipynb`. Every cell ran. The engine check passed
  (BIN 3225444: rain EAL ratio low 0.0021999999999999997, Atlas 14 0.0013000000000000012, fill avoided
  0.0021999999999999997, engine = table). The own measure (basement damage halved, 25 years): 8,571 Canarsie homes
  with a basement, 1,509 avoid rain loss, $463,397 a year avoided in total, median break-even $2,998.
- Simulated Colab: in an environment without the project (`uv run --no-project --with pandas --with pyarrow
  --with nbconvert --with ipykernel`, `flood_lab` not importable) with `FLOOD_NYC_SIMULATE_COLAB=1` and
  `FLOOD_NYC_RELEASE_BASE` set to the local build folder in place of the release URL. Every cell ran; both engine
  cells printed their one-line note and skipped. The download from GitHub itself was not exercised (the release
  is not published).
- Canarsie (BK1803): 9,401 buildings; baseline / Atlas 14 1.68 (low end), city 1.45; basement fill median
  break-even $8,041 against $8,500 to $30,000 per home; 704 of 1,509 homes above the low cost, 41 above the high.
