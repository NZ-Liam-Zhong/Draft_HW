#!/bin/bash
# simreal_deliver.sh: when a sim-vs-real scene (simreal__*) is delivered to Finished_Scenes/rss and has passed the
# audit, copy its twin, Isaac export and records next to the source video in "Sim vs Real Comparision Videos/<video>_sim/".
# Every 5 min until both are copied. 2026-11-06; copy for "Sim vs Real Comparison Videos 2", 2026-11-09.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NAS=/mnt/nas/Finished_Scenes; OUT="$NAS/Sim vs Real Comparison Videos 2"
while true; do
  left=0
  for v in cabinet_ego pack_objects_ego; do
    s=simreal__$v; d=$NAS/rss/$s; dst="$OUT/${v}_sim"
    [ -f "$dst/DONE" ] && continue
    left=$((left+1))
    [ -f $d/status.json ] && [ -f $d/twin/task.json ] && grep -q "^.* $s: " $S/audit_new.log || continue
    mkdir -p "$dst" && cp -a $d/twin "$dst/" && cp -a $d/isaac "$dst/" && cp $d/status.json "$dst/" && \
      { [ -f $d/twin/REPORT.md ] && cp $d/twin/REPORT.md "$dst/REPORT.md"; } ; \
      a=$(grep " $s: " $S/audit_new.log | tail -1 | cut -d' ' -f3-); \
      printf "# %s (sim twin)\n\nBuilt by the RSS pipeline from %s.mp4 in this folder. twin/ is the RoboSimStudio scene (scene.py, task.json), isaac/ the Isaac Sim USD export.\nIsaac check: %s. Audit: %s\nThe master copy stays in Finished_Scenes/rss/%s.\n" "$v" "$v" "$(python3 -c "import json;c=json.load(open('$d/isaac/isaac_check.json'));print(('PASS ' if c.get('ok') else 'FAIL ')+str(c.get('tolerance')))" 2>/dev/null)" "$a" "$s" > "$dst/README.md" && date > "$dst/DONE" && echo "$(date +%T) copied $s -> ${v}_sim" >> $S/simreal_deliver2.log
  done
  [ $left -eq 0 ] && { echo "$(date +%T) both (videos 2) copied" >> $S/simreal_deliver2.log; exit 0; }
  sleep 300
done
