# Rules behind the table

- Building damage rules BD-1 to BD-6: `docs/flood/loss-rules.md` (crc-lab).
- Frequencies, class depths, measure costs: `docs/flood/citywide_requirements.md` section 6.
- Amendments of 10 Dec 2026 (falling classes carried, tidal flag, class 2 at 2 ft, lives):
  `docs/flood/reports/W0-inspect.md`.
- Per-building records and rules M-1 to M-4: `src/flood_lab/page_mine.py`; storm tide MC-1 to MC-5:
  `src/flood_lab/page_mine_coastal.py`.
- Engine: `src/flood_lab/citywide/engine.py` (through CRC: `risk/rain_frequency.py`,
  `risk/coastal_crc.py`).
