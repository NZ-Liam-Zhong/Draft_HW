#!/bin/bash
# latch1 lane: push delivered twins (NAS, direct paths) for the E retrofit runner (rss-e-u, Claude; 2026-11-07), in list order, at most AHEAD in
# front of it: each lands as twin.part and is renamed to twin when whole (the runner starts a scene only once
# sources/<id>/twin exists). Copy of push_latch1.sh (C). Stops at latch_lane/e/STOP. usage: push_latch1_e.sh <list.csv> [ahead]
CSV=$1; AHEAD=${2:-2}; NAS=/mnt/nas/Finished_Scenes/rss; R=/home/rss/latch1; H=rss-e-u
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/push_latch1_e.log
python3 -I -c "import csv,sys; print(chr(10).join(r['scene_id'] for r in csv.DictReader(open(sys.argv[1]))))" "$CSV" > $S/latch1_e_ids.txt
while read -r s <&3; do
  [ -e $S/latch_lane/e/STOP ] && { echo "$(date +%T) STOP file: push ends" >> $LOG; exit 0; }
  while true; do
    q=$(ssh -n -o BatchMode=yes $H "n=0; for d in $R/sources/*/twin; do [ -d \$d ] || continue; s=\$(basename \$(dirname \$d)); ls $R/results/\${s}__*/status.json >/dev/null 2>&1 || n=\$((n+1)); done; echo \$n" 2>/dev/null | tail -1)
    [ "${q:-99}" -lt "$AHEAD" ] && break; sleep 60
  done
  ssh -n -o BatchMode=yes $H "test -e $R/results/${s}__claude/status.json || test -d $R/sources/$s/twin" 2>/dev/null && continue
  ssh -n -o BatchMode=yes $H "mkdir -p $R/sources/$s && rm -rf $R/sources/$s/twin.part" >/dev/null 2>&1
  if rsync -a --exclude run -e "ssh -o BatchMode=yes" "$NAS/$s/twin/" "$H:$R/sources/$s/twin.part/" < /dev/null; then
    ssh -n -o BatchMode=yes $H "mv $R/sources/$s/twin.part $R/sources/$s/twin" >/dev/null 2>&1
    echo "$(date +%T) pushed $s" >> $LOG
  else echo "$(date +%T) push failed $s" >> $LOG; fi
done 3< $S/latch1_e_ids.txt
echo "$(date +%T) all pushed" >> $LOG
