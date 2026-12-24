#!/usr/bin/env bash
# Mozambique Floods has a site of its own (owner, 24 Dec 2026): https://shlyakh.github.io/mozambique-floods/, the
# GitHub Pages site of the repository shlyakh/mozambique-floods, which holds only the built site.
# This script builds the site from site/mozambique/ (tools/build-mozambique-site.py) and replaces that repository's
# `main` with it, as one commit: the history of the built files is not kept, the history of the pages is crc-lab's.
#   bash tools/publish-mozambique-site.sh
# The pages workflow runs it on every push to crc-lab's main, with the write deploy key of that repository in
# DEPLOY_KEY (the secret MOZAMBIQUE_SITE_DEPLOY_KEY). Without the key it pushes with the caller's own git access; on
# GitHub without the key it publishes nothing and says so on the run.
set -euo pipefail
cd "$(dirname "$0")/.."
URL="https://shlyakh.github.io/mozambique-floods/"
REMOTE="git@github.com:shlyakh/mozambique-floods.git"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
if [ -n "${DEPLOY_KEY:-}" ]; then
    printf '%s\n' "$DEPLOY_KEY" > "$work/key"
    chmod 600 "$work/key"
    export GIT_SSH_COMMAND="ssh -i $work/key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
elif [ -n "${GITHUB_ACTIONS:-}" ]; then
    echo "::warning title=Mozambique Floods not published::the secret MOZAMBIQUE_SITE_DEPLOY_KEY is not set; $URL keeps its last build"
    exit 0
fi
python3 tools/build-mozambique-site.py site "$work/site" --url "$URL"
from="$(git rev-parse --short HEAD)"
cd "$work/site"
git init -q -b main
git add -A
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q -m "Site built from crc-lab $from"
git push -q -f "$REMOTE" main
echo "mozambique site: published to $URL from crc-lab $from"
