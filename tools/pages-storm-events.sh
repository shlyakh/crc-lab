#!/usr/bin/env bash
# Pages workflow step: rebuild the Storm Events layer and the hail and gust curves from NOAA, each within a
# time limit; when either fails or runs out of time, publish the committed copies instead and say so.
#
# Why: on 2026-12-20 NOAA served the GitHub runner so slowly that this step took 35-40 minutes (8 before),
# with nothing in the repo at fault. The site must still deploy; the committed copies are what `just site`
# last built locally (their date is in the warning).
#
#   bash tools/pages-storm-events.sh          (limits: STORM_EVENTS_MINUTES=15, CURVES_MINUTES=10)
set -uo pipefail

STORM_EVENTS_MINUTES="${STORM_EVENTS_MINUTES:-15}"
CURVES_MINUTES="${CURVES_MINUTES:-10}"
# what the two builds write under site/: restored from git on a fallback
OUTPUTS=(site/data/storm-events site/data/hazards/hail_size site/data/hazards/thunderstorm_gust)

limited() {  # limited <minutes> <command...>: GNU timeout, TERM first, KILL 30 s later (uv passes TERM on)
  local minutes="$1"; shift
  timeout --kill-after=30s "${minutes}m" "$@"
}

step() {  # step <name> <minutes> <command...>: 0 when it finished in time
  local name="$1" minutes="$2"; shift 2
  local started=$SECONDS
  limited "$minutes" "$@"; local status=$?
  local took=$(( (SECONDS - started) / 60 ))
  if [ "$status" -eq 124 ] || [ "$status" -eq 137 ]; then
    echo "::warning::$name ran out of its ${minutes}-minute limit"; return 1
  elif [ "$status" -ne 0 ]; then
    echo "::warning::$name failed (exit $status) after ${took} min"; return 1
  fi
  echo "$name: done in ${took} min"
}

if step "Storm Events build" "$STORM_EVENTS_MINUTES" uv run python -m crc_lab.storm_events.build \
  && step "hail and gust curves" "$CURVES_MINUTES" uv run python -m crc_lab.curves.build; then
  exit 0
fi

# fall back: the committed layer and curves, exactly as in git (drop anything the failed run wrote)
git checkout -- "${OUTPUTS[@]}"
git clean -fdq -- "${OUTPUTS[@]}"
built=$(git log -1 --format=%ad --date=short -- "${OUTPUTS[@]}")
echo "::warning::published the committed Storm Events layer and hail and gust curves (last committed ${built}); the rebuild from NOAA did not finish (see the warning above)"
exit 0
