#!/bin/bash
# Restart 1 on D: stage 1 (rss.snap / rss.join + mated) into the batch.
# 1. wait for the drain: at most 2 real jobs in flight, or 03:30 UTC at the latest
# 2. deploy as root, with backups: the mechanisms branch into shared/robosimstudio; runner.py, retry.py, prompt.md,
#    prompt_mechanisms.md and the combined exporter into shared/rss_real2sim_pipeline
# 3. queue: the 97 snap-only deferred scenes released (before the still-deferred block); D's queue.csv synced;
#    their held sources on D un-held (.mech -> .hold)
# 4. restart the runner (restart_d.sh 5), feeder, reaper; the 6 clips lost to the outage un-held (.lost -> .hold)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; P=/home/test/rss_real2sim_pipeline
SH=/autodl-fs/data/rss/shared; LOG=$S/restart1.log
log() { echo "$(date -u +%T) $*" | tee -a $LOG; }
ORPH="egoinfinity__GX054850_e39f1006058e__codex egoinfinity__GX011493_8c8f5c3d24e4__codex"
while true; do
  n=$(ssh -n -o BatchMode=yes rss-d-u "cd ~/rss/results; n=0; for d in */; do x=\${d%/}; [ -f \$x/status.json ] && continue; case ' $ORPH ' in *\" \$x \"*) continue;; esac; n=\$((n+1)); done; echo \$n" 2>/dev/null | tail -1)
  log "drain: ${n:-?} jobs in flight"
  [ -n "$n" ] && [ "$n" -le 2 ] && break
  [ "$(date -u +%H%M)" -ge 0330 ] && [ "$(date -u +%H%M)" -lt 1200 ] && { log "deadline reached"; break; }
  sleep 120
done
# --- 2. deploy
log "deploying"
rsync -a --backup --backup-dir=$SH/backup_r1/robosimstudio --exclude .venv --exclude .git --exclude 'examples/live/twins' \
  --exclude 'examples/live/run' --exclude __pycache__ -e "ssh -o BatchMode=yes" /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/deploy_r1/robosimstudio/ rss-d:$SH/robosimstudio/ < /dev/null || { log "repo deploy FAILED"; exit 1; }
for f in runner.py retry.py prompt.md prompt_mechanisms.md; do
  rsync -a --backup --backup-dir=$SH/backup_r1/runner -e "ssh -o BatchMode=yes" $P/runner/$f rss-d:$SH/rss_real2sim_pipeline/runner/$f < /dev/null || { log "deploy $f FAILED"; exit 1; }
done
rsync -a --delete --backup --backup-dir=$SH/backup_r1/rss_isaac_export --exclude __pycache__ -e "ssh -o BatchMode=yes" \
  $P/rss_isaac_export/ rss-d:$SH/rss_real2sim_pipeline/rss_isaac_export/ < /dev/null || { log "exporter deploy FAILED"; exit 1; }
ssh -n -o BatchMode=yes rss-d "chmod -R a+rX $SH/robosimstudio/robosimstudio $SH/rss_real2sim_pipeline/runner $SH/rss_real2sim_pipeline/rss_isaac_export; \
  cd $SH/robosimstudio && .venv/bin/python -c 'import robosimstudio as r; assert hasattr(r, \"snap\"); print(\"repo ok\")'; \
  python3 -m py_compile $SH/rss_real2sim_pipeline/runner/runner.py $SH/rss_real2sim_pipeline/runner/retry.py && echo 'pipeline ok'" 2>&1 | grep -v setlocale | tee -a $LOG
# --- 3. queue
python3 -I - <<EOF | tee -a $LOG
import csv
Q = "$P/queue/"
rows = list(csv.DictReader(open(Q + "queue.csv"))); fields = list(rows[0].keys())
release = set(open("$S/restart1_release.txt").read().split()); still = set(open("$S/restart1_still_deferred.txt").read().split())
front = [r for r in rows if r["scene_id"] not in release and r["scene_id"] not in still]
new = front + [r for r in rows if r["scene_id"] in release] + [r for r in rows if r["scene_id"] in still]
assert len(new) == len(rows) == len({r["scene_id"] for r in new})
import shutil; shutil.copy(Q + "queue.csv", Q + "queue.before_restart1.csv")
w = csv.DictWriter(open(Q + "queue.csv", "w", newline=""), fieldnames=fields); w.writeheader(); w.writerows(new)
open(Q + "mechanism_deferred.txt", "w").write("\n".join(r["scene_id"] for r in new if r["scene_id"] in still) + "\n")
print(f"queue: {len(release & {r['scene_id'] for r in rows})} snap scenes released, {len(still)} still deferred")
EOF
scp -q $P/queue/queue.csv rss-d-u:rss/rss_real2sim_pipeline/queue/queue.csv.new && scp -q $S/restart1_release.txt rss-d-u:rss/trial/restart1_release.txt && \
ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/rss_real2sim_pipeline/queue && mv queue.csv.new queue.csv; cd ~/rss/sources; n=0; while read s; do [ -e $s/job.json.mech ] && mv $s/job.json.mech $s/job.json.hold && n=$((n+1)); done < ~/rss/trial/restart1_release.txt; echo "un-held $n snap sources"' 2>&1 | grep -v setlocale | tee -a $LOG
# --- 4. restart
ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/sources; for f in */job.json.lost; do mv $f ${f%.lost}.hold; done; bash ~/rss/runner/restart_d.sh 5' 2>&1 | grep -v setlocale | tee -a $LOG
sleep 120
ssh -n -o BatchMode=yes rss-d-u 'pgrep -fa "[r]unner.py --gpus|[f]eeder.py|[r]eap_pages" | cut -c1-90; tail -3 ~/rss/runner/logs/runner.log' 2>&1 | grep -v setlocale | tee -a $LOG
log "RESTART1_DONE"
