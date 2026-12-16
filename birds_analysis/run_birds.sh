#!/usr/bin/env bash
# Run fitBirds.R in a detached screen session: it goes on when the connection closes.
#
# Usage, from any folder:
#   export MOSAIC_DATA_DIR=<folder>
#   bash birds_analysis/run_birds.sh cadre_eco_1                  one analysis
#   bash birds_analysis/run_birds.sh cadre_eco_1 cadre_eco_1:10   several, one after the other
#                                                (level:10 = at least 10 visits per region-year)
# Follow:  screen -r mosaic_birds    (leave without stopping: Ctrl-A then D)
# Stop:    screen -S mosaic_birds -X quit
set -euo pipefail

session="mosaic_birds"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${MOSAIC_DATA_DIR:?Set MOSAIC_DATA_DIR to the folder of the bird data}"
[ $# -gt 0 ] || { echo "Give at least one level, for example cadre_eco_1"; exit 1; }

if [ "${IN_SCREEN:-}" != "1" ]; then
  if screen -ls | grep -q "[.]${session}[[:space:]]"; then
    echo "Already running: screen -r $session"
    exit 1
  fi
  IN_SCREEN=1 screen -dmS "$session" bash "${BASH_SOURCE[0]}" "$@"
  echo "Started. Follow with: screen -r $session"
  echo "Logs: $MOSAIC_DATA_DIR/logs"
  exit 0
fi

# Inside the screen session
cd "$repo"
export OPENBLAS_NUM_THREADS=1
mkdir -p "$MOSAIC_DATA_DIR/logs"
for run in "$@"; do
  level="${run%%:*}"
  min_visits=0
  [[ "$run" == *:* ]] && min_visits="${run##*:}"
  log="$MOSAIC_DATA_DIR/logs/${level}_min${min_visits}_$(date +%Y%m%d_%H%M%S).log"
  echo "== $run, log: $log"
  # One failed analysis does not prevent the next one
  MOSAIC_MIN_VISITS="$min_visits" nice -n 10 Rscript birds_analysis/fitBirds.R "$level" 2>&1 | tee "$log" \
    && echo "RUN_OK $run $(date +%H:%M:%S)" | tee -a "$log" \
    || echo "RUN_FAILED $run $(date +%H:%M:%S)" | tee -a "$log"
done
