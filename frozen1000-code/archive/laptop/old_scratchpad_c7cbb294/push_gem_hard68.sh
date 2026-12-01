#!/bin/bash
# Push delivered twins for the C retrofit runner, in CSV order, a few ahead of it: each lands as twin.part and is
# renamed to twin when whole (the runner starts a scene only once sources/<id>/twin exists).
# usage: push_retro_c.sh <retrofit.csv> <ahead>
CSV=$1; AHEAD=${2:-6}; NAS=/mnt/nas/Finished_Scenes/rss; R=/home/rss/gem_hard68
LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/push_gem_hard68.log
python3 -I -c "import csv,sys; print(chr(10).join(r['scene_id'] for r in csv.DictReader(open(sys.argv[1]))))" "$CSV" > /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/gem_hard68_ids.txt  # a proper CSV read: the briefs span lines
while read -r s <&3; do
  while true; do  # stay at most AHEAD twins in front of the runner
    q=$(ssh -n -o BatchMode=yes rss-c "n=0; for d in $R/sources/*/twin; do [ -d \$d ] || continue; s=\$(basename \$(dirname \$d)); ls $R/results/\${s}__*/status.json >/dev/null 2>&1 || n=\$((n+1)); done; echo \$n" 2>/dev/null | tail -1)
    [ "${q:-99}" -lt "$AHEAD" ] && break; sleep 60
  done
  ssh -n -o BatchMode=yes rss-c "test -d $R/sources/$s/twin" 2>/dev/null && continue
  ssh -n -o BatchMode=yes rss-c "mkdir -p $R/sources/$s && rm -rf $R/sources/$s/twin.part" >/dev/null 2>&1
  if rsync -a --exclude run -e "ssh -o BatchMode=yes" "$NAS/$s/twin/" "rss-c:$R/sources/$s/twin.part/" < /dev/null; then
    ssh -n -o BatchMode=yes rss-c "chown -R rss:rss $R/sources/$s && mv $R/sources/$s/twin.part $R/sources/$s/twin" >/dev/null 2>&1
    echo "$(date +%T) pushed $s" >> $LOG
  else echo "$(date +%T) push failed $s" >> $LOG; fi
done 3< /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/gem_hard68_ids.txt
echo "$(date +%T) all pushed" >> $LOG
