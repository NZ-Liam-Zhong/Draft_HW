#!/bin/bash
# rerun10 side runner on D (as rss, user-approved 2026-11-07): the 3 Codex-built eval rebuilds whose earlier build was
# rejected. The batch runner (pid started 2026-11-07 05:41 +0800) took them once already and never re-takes a job in
# its process, so this runs them with one extra slot (GPU 1, port 8150), in queue order, one at a time. Same env as
# start_d.sh. Stops its own runner when all three have a status.json.
#   setsid nohup bash side_runner.sh <dir> >> <dir>/side.log 2>&1 &
W=$1; R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
IDS=$(paste -sd, $W/codex_ids.txt)
mkdir -p /home/rss/tmp; export TMPDIR=/home/rss/tmp
export RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1 RSS_REMOTE_EXPORT=1
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
[ -f /home/rss/.codex-rss-azure/azure.env ] && { set -a; . /home/rss/.codex-rss-azure/azure.env; set +a; }
cd $RUN
$PY -u runner.py --gpus 1 --per-gpu 1 --port-base 8150 --agents codex --material "" --only "$IDS" >> $W/side_runner.out 2>&1 < /dev/null &
pid=$!; echo $pid > $W/side_runner.pid; log "side runner pid $pid: $IDS"
while kill -0 $pid 2>/dev/null; do
  n=0; for s in $(cat $W/codex_ids.txt); do [ -f $R/results/${s}__codex/status.json ] && n=$((n+1)); done
  if [ $n -eq $(grep -c . $W/codex_ids.txt) ]; then
    log "all $n finished; stopping side runner $pid"; kill $pid; sleep 10; kill -0 $pid 2>/dev/null && kill -9 $pid; break; fi
  sleep 60
done
log "side runner ended"
