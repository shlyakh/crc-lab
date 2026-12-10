# W7: skill draft nyc-flood-building-cost

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 1:00. **Verdict: not judged** — cut line taken:
written, **untested** (the three prompts were not run), marked draft.

- Folder: `.agents/skills/nyc-flood-building-cost/` (the crc-docs layout, `.agents/skills/<name>/`), not
  `.claude/skills/`, which this repo git-ignores. Copy or link it there to use it in Claude Code.
- `SKILL.md`: when to use; the three tasks of WR-18 (look up a building by address or BIN, total an area by NTA or
  borough, test a measure) with the columns each uses; the release tag; the labels; the rule never to state a figure
  the table does not hold; checks before answering. `agents/openai.yaml` as the crc-docs skills have.
- `reference/columns.md`: generated from `flood_lab.citywide.table.COLUMNS` (a test keeps it current);
  `reference/rules.md`: pointers to `loss-rules.md`, requirements §6, the W0 amendments and the engine.
- Not done: the three test prompts and the comparison with the notebook.
