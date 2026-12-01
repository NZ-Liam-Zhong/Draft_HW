#!/bin/bash
# Restart 2 on D: screws, seals, stickers, plugs, buttons, switches (stages 3-5) + the rod fixes, at 18 workers.
# 1. drain: feeder stopped, released-but-unstarted clips held; wait for <= 2 jobs in flight (or 10:30 UTC)
# 2. deploy ONLY the files that differ from D (content-checked beforehand), each with a backup:
#    8 library files + 2 tests; prompt.md + prompt_mechanisms.md; 4 exporter files
# 3. queue: the remaining deferred scenes interleaved (1 after every 2 pending); held sources on D un-held
# 4. restart_d.sh 6; check the first build's prompt has the new rules
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; P=/home/test/rss_real2sim_pipeline
SH=/autodl-fs/data/rss/shared; B=$SH/backup_r2; LOG=$S/restart2.log
log() { echo "$(date -u +%T) $*" | tee -a $LOG; }
ssh -n -o BatchMode=yes rss-d-u 'P=$(pgrep -f "[f]eeder.py --round"); [ -n "$P" ] && kill $P; cd ~/rss/sources; n=0; for s in $(ls -d */job.json 2>/dev/null | cut -d/ -f1); do ls -d ~/rss/results/${s}__* >/dev/null 2>&1 && continue; mv $s/job.json $s/job.json.hold; n=$((n+1)); done; echo "feeder stopped; $n ready clips held"' 2>&1 | grep -v setlocale | tee -a $LOG
while true; do
  n=$(ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/results; n=0; for d in */; do x=${d%/}; [ -f $x/status.json ] && continue; [ -f $x/status.prev.json ] && continue; n=$((n+1)); done; echo $n' 2>/dev/null | grep -v setlocale | tail -1)
  log "drain: ${n:-?} jobs in flight"
  [ -n "$n" ] && [ "$n" -le 2 ] && break
  [ "$(date -u +%H%M)" -ge 1030 ] && [ "$(date -u +%H%M)" -lt 1500 ] && { log "deadline reached"; break; }
  sleep 120
done
log "deploying (only changed files)"
L=$S/deploy_r2/robosimstudio
for f in robosimstudio/core/mechanisms.py robosimstudio/__init__.py robosimstudio/scene/compiler.py robosimstudio/scene/mechanisms.py \
         robosimstudio/sim/scene.py robosimstudio/sim/sim.py robosimstudio/specs/__init__.py robosimstudio/specs/mechanism.py \
         tests/test_mechanism_device_cpu.py tests/test_mechanism_device.py; do
  rsync -a --checksum --backup --backup-dir=$B/robosimstudio/$(dirname $f) -e "ssh -o BatchMode=yes" $L/$f rss-d:$SH/robosimstudio/$f < /dev/null || { log "FAILED $f"; exit 1; }
done
for f in prompt.md prompt_mechanisms.md; do
  rsync -a --checksum --backup --backup-dir=$B/runner -e "ssh -o BatchMode=yes" $S/deploy_r2pipe/runner/$f rss-d:$SH/rss_real2sim_pipeline/runner/$f < /dev/null || { log "FAILED $f"; exit 1; }
done
for f in grain_check.py __main__.py roundtrip.py usd_export.py; do
  rsync -a --checksum --backup --backup-dir=$B/rss_isaac_export -e "ssh -o BatchMode=yes" /home/test/dev/integration2/rss_isaac_export/$f rss-d:$SH/rss_real2sim_pipeline/rss_isaac_export/$f < /dev/null || { log "FAILED $f"; exit 1; }
done
# keep the laptop's production copy identical to D
cp $S/deploy_r2pipe/runner/prompt.md $S/deploy_r2pipe/runner/prompt_mechanisms.md $P/runner/
for f in grain_check.py __main__.py roundtrip.py usd_export.py; do cp /home/test/dev/integration2/rss_isaac_export/$f $P/rss_isaac_export/$f; done
ssh -n -o BatchMode=yes rss-d "chown -R root:root $SH/robosimstudio/robosimstudio $SH/robosimstudio/tests $SH/rss_real2sim_pipeline/runner $SH/rss_real2sim_pipeline/rss_isaac_export; chmod -R a+rX $SH/robosimstudio/robosimstudio $SH/robosimstudio/tests $SH/rss_real2sim_pipeline/runner $SH/rss_real2sim_pipeline/rss_isaac_export; \
  cd $SH/robosimstudio && .venv/bin/python -c 'import robosimstudio as r; assert all(hasattr(r,n) for n in (\"snap\",\"screw\",\"seal\",\"stick\",\"plug\",\"button\",\"switch\")); print(\"library ok\")' 2>&1 | tail -1; \
  python3 -m py_compile $SH/rss_real2sim_pipeline/rss_isaac_export/*.py && echo 'exporter ok'" 2>&1 | grep -v setlocale | tee -a $LOG
python3 -I - <<EOF | tee -a $LOG
import csv, os, shutil
Q = "$P/queue/"
rows = list(csv.DictReader(open(Q + "queue.csv"))); fields = list(rows[0].keys())
still = set(open(Q + "mechanism_deferred.txt").read().split())
done = set(os.listdir("/mnt/nas/Finished_Scenes/rss"))
def pending(r): return r["scene_id"] not in done and r["diversity_round"] == "1" and (r["dataset"] == "egoinfinity" or r["copy_kind"] == "segment")
front = [r for r in rows if r["scene_id"] not in still]; dl = [r for r in rows if r["scene_id"] in still]
dp = iter([r for r in dl if pending(r)]); rest = [r for r in dl if not pending(r)]
out = []; k = 0
for r in front:
    out.append(r)
    if pending(r):
        k += 1
        if k % 2 == 0:
            x = next(dp, None)
            if x: out.append(x)
out += list(dp) + rest
assert len(out) == len(rows) == len({r["scene_id"] for r in out})
shutil.copy(Q + "queue.csv", Q + "queue.before_restart2.csv")
w = csv.DictWriter(open(Q + "queue.csv", "w", newline=""), fieldnames=fields); w.writeheader(); w.writerows(out)
shutil.copy(Q + "mechanism_deferred.txt", Q + "mechanism_deferred.before_restart2.txt"); open(Q + "mechanism_deferred.txt", "w").write("")
print(f"queue: {sum(1 for r in dl if pending(r))} deferred scenes interleaved")
EOF
scp -q $P/queue/queue.csv rss-d-u:rss/rss_real2sim_pipeline/queue/queue.csv.new && ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/rss_real2sim_pipeline/queue && mv queue.csv.new queue.csv; cd ~/rss/sources; n=0; for f in */job.json.mech; do [ -e "$f" ] && mv $f ${f%.mech}.hold && n=$((n+1)); done; echo "un-held $n mechanism sources"; bash ~/rss/runner/restart_d.sh 6' 2>&1 | grep -v setlocale | tee -a $LOG
sleep 180
ssh -n -o BatchMode=yes rss-d-u 'pgrep -fa "[r]unner.py --gpus|[f]eeder.py" | cut -c1-90; f=$(ls -t ~/rss/runner/logs/*/prompt_build.txt | head -1); echo "newest prompt: $f"; grep -c "rss.screw\|rss.seal\|rss.plug\|rss.button" $f' 2>&1 | grep -v setlocale | tee -a $LOG
log "RESTART2_DONE"
