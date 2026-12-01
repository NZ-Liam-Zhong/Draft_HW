#!/bin/bash
# Laptop side: re-export delivered rod scenes on C with the merged exporter (snaps + screws + rods), one per GPU.
# Per scene: push its twin to C, export + roundtrip + isaac_check + grain_check (run.sh), pull the new isaac/ back.
# On the NAS the new export replaces the old only when every gate passes (old kept as isaac.prev); otherwise it is
# kept beside it as isaac.rods_failed for review. C's copy is deleted after each scene (AutoDL's file-count limit).
# usage: rods_reexport.sh <order.txt> <gpu> <lane>   -- lanes claim scenes in order (mkdir under claims/), so any
# number of lanes share one list without doing a scene twice
ORDER=$1; GPU=$2; LANE=$3; CLAIMS=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/rods_claims; NAS=/mnt/nas/Finished_Scenes/rss; LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/rods_reexport.log
mkdir -p $CLAIMS
# -n / </dev/null: an ssh in the loop must not read the scene list (each lane stopped after one scene)
ssh_c() { ssh -n -o BatchMode=yes rss-c "$@" 2>&1 | grep -v setlocale; }
while read -r s <&3; do
  [ -n "$s" ] || continue
  mkdir "$CLAIMS/$s" 2>/dev/null || continue
  [ -e "$NAS/$s/isaac.prev" ] || [ -e "$NAS/$s/isaac.rods_failed" ] && { echo "$(date +%T) $s: already done" >> $LOG; continue; }
  ssh_c "mkdir -p ~/rss/dev/integ/$s" >/dev/null
  rsync -a --exclude run -e "ssh -o BatchMode=yes" "$NAS/$s/twin/" "rss-c:rss/dev/integ/$s/twin/" < /dev/null || { echo "$(date +%T) $s: push failed" >> $LOG; continue; }
  out=$(ssh_c "cd ~/rss/dev/integ && ./run.sh $s $GPU" | tr '\n' ' ')
  verdict=$(ssh_c "cd ~/rss/dev/integ/$s/isaac 2>/dev/null && python3 -c '
import json
ok=[]
for n in (\"validation\",\"roundtrip\",\"isaac_check\",\"grain_check\"):
    try: ok.append(bool(json.load(open(n+\".json\")).get(\"ok\")))
    except Exception: ok.append(False)
print(\"PASS\" if all(ok) else \"FAIL\", ok)'")
  rm -rf "$NAS/$s/isaac.new"
  rsync -a -e "ssh -o BatchMode=yes" "rss-c:rss/dev/integ/$s/isaac/" "$NAS/$s/isaac.new/" < /dev/null && \
    rsync -a -e "ssh -o BatchMode=yes" "rss-c:rss/dev/integ/$s/logs/" "$NAS/$s/isaac.new/rods_logs/" < /dev/null
  if [[ "$verdict" == PASS* ]] && [ -f "$NAS/$s/isaac.new/scene.usda" ]; then
    mv "$NAS/$s/isaac" "$NAS/$s/isaac.prev" && mv "$NAS/$s/isaac.new" "$NAS/$s/isaac"
  else
    mv "$NAS/$s/isaac.new" "$NAS/$s/isaac.rods_failed" 2>/dev/null
  fi
  echo "$(date +%T) lane$LANE/gpu$GPU $s: $verdict | $out" >> $LOG
  ssh_c "rm -rf ~/rss/dev/integ/$s" >/dev/null
done 3< "$ORDER"
echo "$(date +%T) lane$LANE done" >> $LOG
