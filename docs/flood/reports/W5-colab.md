# W5: Colab install test and notebook

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 1:30. **Verdict: not judged** (the install test
needs Colab; Yuri runs it, amendment A-9). The notebook runs top to bottom locally. Cut line not taken.

## Install test (WR-16): for Yuri

`docs/flood/notebooks/colab_install_test.ipynb`, one cell: the pinned versions (crc-sdk 1.2.0, crc-framework 1.2.0,
copied from `src/lab_common/__init__.py` `PINNED`), Python version, whether pip finds a wheel (download with
`--only-binary=:all:`) or would build from source, install time, an import check, and `RESULT: pass/fail`
(under 60 s). crc-framework 1.2.0 has manylinux wheels for cp311–cp314, so a wheel is expected on Colab's Python.

Result: **to be filled in by Yuri** (paste the printed lines here).

## Notebook (WR-17): `docs/flood/notebooks/flood_nyc_start.ipynb`

1. Loads the release by tag (local build while `USE_RELEASE = False`; release URL by tag when True) and prints
   the version line and labels.
2. NTA (default BK1803 Canarsie, rain and storm-tide exposure): losses a year by occupancy group, with buildings
   without a dollar figure and why.
3. Baseline against Atlas 14: Canarsie 1.68 (low end), city 1.45.
4. Basement fill and break-even from the table's precomputed columns (the install test has not run, so the
   notebook says so and does not call crc-sdk), the formula checked on every row (largest difference 0.0), and the
   published cost range: Canarsie median break-even $8,041; 704 of 1,509 homes above $8,500, 41 above $30,000.
5. Exercise: a measure of one's own (share of loss avoided, life, cost) with the annuity formula.

Run locally: `cd docs/flood/notebooks && uv run --extra flood --with nbconvert --with ipykernel jupyter nbconvert
--to notebook --execute flood_nyc_start.ipynb --output /tmp/run.ipynb` — ran without error on the local build
(the version line: `flood-nyc-v0.1 | … | crc-sdk 1.2.0 | crc-framework 1.2.0 | 249,900 buildings`). Committed with
outputs cleared.
