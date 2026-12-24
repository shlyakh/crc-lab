#!/usr/bin/env bash
# The checks the pages workflow runs, in one place. The workflow calls this script and so do
# `just ci` and the pre-push hook for main (.githooks/pre-push), so local and CI checks cannot drift.
# Offline. Generated files are compared, never rewritten here: run `just regen` first.
set -euo pipefail
cd "$(dirname "$0")/.."
step() { printf '\n== %s\n' "$*"; "$@"; }
step uv sync -q --group dev --extra flood --extra radar
# in parallel, one worker per core (pytest-xdist): about 50 s against 146 s on 8 cores
step uv run pytest -q -n auto
step uv run ruff check src tests
step uv run ruff format --check src tests
# Source validation: rebuild the inventory offline so it matches the pinned crc-sdk (date-stamped,
# so it is rebuilt here, not compared)
# date-stamped, so it is put back afterwards: a check must not leave the tree changed
step uv run python -m data_source_check.build
git checkout -q -- docs/validation/inventory.md site/validation/data/inventory.json
step uv run python -m crc_lab.check_site
step uv run python -m crc_lab.page_solar --check
step uv run python -m crc_data_explorer.check_site
step uv run python -m data_source_check.check_site
step uv run python -m flood_lab.check_site
# Mozambique Floods as a site of its own: the build fails if a page points outside its root or at a missing file
mz="$(mktemp -d)"
step python3 tools/build-mozambique-site.py site "$mz/site"
rm -rf "$mz"
echo "ci: all checks passed"
# Remember the tree that passed, so the pre-push hook can skip a second run of the same tree. Only a
# clean working tree (no changes, no untracked files) is recorded: then the checks ran on exactly that
# tree. Kept in the common git folder, so a pass in one worktree counts for a push from another.
if [ -z "${GITHUB_ACTIONS:-}" ] && [ -z "$(git status --porcelain)" ]; then
    passed="$(git rev-parse --git-common-dir)/ci-passed-trees"
    git rev-parse 'HEAD^{tree}' >> "$passed"
    tail -n 50 "$passed" > "$passed.tmp" && mv "$passed.tmp" "$passed"
fi
