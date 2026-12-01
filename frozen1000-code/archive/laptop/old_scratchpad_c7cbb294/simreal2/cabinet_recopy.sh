#!/bin/bash
# cabinet_recopy.sh (user, 2026-11-09): when the rebuilt simreal__cabinet_ego replaces the first one on the NAS (the
# puller keeps the old one inside as _pre_rebuild), keep the first copy beside the video as cabinet_ego_sim.first_build
# and copy the new twin + Isaac export in. Every 5 min until done.
NAS=/mnt/nas/Finished_Scenes; d=$NAS/rss/simreal__cabinet_ego; OUT="$NAS/Sim vs Real Comparison Videos 2"
while true; do
  if [ -d $d/_pre_rebuild ] && [ -f $d/status.json ] && [ -f $d/twin/task.json ]; then
    ok=$(python3 -c "import json;print(json.load(open('$d/isaac/isaac_check.json')).get('ok'))" 2>/dev/null)
    if [ "$ok" = True ]; then
      [ -d "$OUT/cabinet_ego_sim.first_build" ] || mv "$OUT/cabinet_ego_sim" "$OUT/cabinet_ego_sim.first_build"
      mkdir -p "$OUT/cabinet_ego_sim" && cp -a $d/twin $d/isaac $d/status.json "$OUT/cabinet_ego_sim/" && cp $d/twin/REPORT.md "$OUT/cabinet_ego_sim/" 2>/dev/null
      printf "# cabinet_ego (sim twin, rebuild of 2026-11-09)\n\nRebuilt by the RSS pipeline from cabinet_ego.mp4 in this folder (the first build is cabinet_ego_sim.first_build/). twin/ is the RoboSimStudio scene, isaac/ the Isaac Sim USD export (passes the Isaac check).\n" > "$OUT/cabinet_ego_sim/README.md"
      touch "$OUT/cabinet_ego_sim/DONE"; echo "$(date +%T) rebuilt cabinet copied"; exit 0
    fi
  fi
  sleep 300
done
