#!/bin/bash
# extra_cycle.sh S : goal-only retries + park failed .new_tmp folders (live folder must exist)
S=$1; N=/mnt/nas/Finished_Scenes/Usable_Scenes_1278; P=/mnt/nas/Finished_Scenes/Rolledback_20261113/failed_tmp
exec 9>$S/.cycle.lock; flock 9
echo "--- park failed tmps"
for s in $(cat $S/sizefail.txt 2>/dev/null); do
  if [ -e "$N/$s.new_tmp" ] && [ -d "$N/$s" ]; then mkdir -p $P; mv "$N/$s.new_tmp" "$P/$s.new_tmp.$(date +%H%M%S)" && echo "  parked $s.new_tmp"; fi; done
echo "--- goal-only scan"
while read x stg; do
  [ -z "$x" ] && continue
  grep -qx "$x" $S/released_goal.txt 2>/dev/null && continue
  out=$(nice -n 19 python3 -I $S/scripts/release_goal.py $S $x $stg 2>&1 < /dev/null | tail -1); echo "  $out" | cut -c1-200
  echo "$out" | grep -q '^RELEASED GOAL' && echo $x >> $S/released_goal.txt
done < $S/goal_pending.txt
echo "--- twin-file retries + bucket-only twin fixes"
python3 -c "
import json,os
p=json.load(open('$S/precheck.json')) if os.path.exists('$S/precheck.json') else {}
rel=set(open('$S/released.txt').read().split())
c=[s for s,r in p.items() if s not in rel and r.get('issues') and all('not found under rss-fix-l4h' in i for i in r['issues'])]
c+= [l.split()[0] for l in open('$S/twinfile_pending.txt') if l.strip()] if os.path.exists('$S/twinfile_pending.txt') else []
print(chr(10).join(sorted(set(c)-rel)))
" > $S/twinfile_cands.txt
for x in $(cat $S/twinfile_cands.txt); do
  if gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$x/staged_isaac/ >/dev/null 2>&1; then
    nice -n 19 python3 -I $S/scripts/assemble_inplace.py $S $x --isaac-staged --no-goal 2>&1 < /dev/null | tail -1 | cut -c1-200 | sed 's/^/  /'
  elif gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$x/staged_twin/ >/dev/null 2>&1; then
    nice -n 19 python3 -I $S/scripts/release_twinfiles.py $S $x 2>&1 < /dev/null | tail -1 | sed 's/^/  /'
  fi; done
echo "--- assemble+move retries"
while read x stg; do [ -z "$x" ] && continue; grep -qx "$x" $S/released.txt && continue
  nice -n 19 python3 -I $S/scripts/assemble_move.py $S $x $stg 2>&1 < /dev/null | tail -1 | cut -c1-200 | sed 's/^/  /'; done < $S/assemble_pending.txt
echo "--- film+goal pairs"
for x in $(awk '/^PAIR_GO /{print $2}' $S/scan.out 2>/dev/null); do
  nice -n 19 python3 -I $S/scripts/assemble_inplace.py $S $x 2>&1 < /dev/null | tail -1 | cut -c1-200 | sed 's/^/  /'; done
python3 -c "
import json,os,time
w=json.load(open('$S/pair_wait.json')) if os.path.exists('$S/pair_wait.json') else {}
for s,t in w.items():
    if time.time()-t > 2*2700: print('  PAIR_STALE (goal not staged after 2 cycles):', s)
"
echo "--- in-place assemble retries"
for x in $(cat $S/inplace_pending.txt 2>/dev/null); do grep -qx "$x" $S/released_goal.txt && continue
  nice -n 19 python3 -I $S/scripts/assemble_inplace.py $S $x 2>&1 < /dev/null | tail -1 | cut -c1-200 | sed 's/^/  /'; done
echo "--- backup move (Usable -> Usable_Backups_1278)"
MB_CYCLE_LOCK_HELD=1 nice -n 19 python3 -I $S/scripts/move_backups.py $S --apply 2>&1 < /dev/null | grep -E "^moved|OTHER|missing: \[.+\]|Error|Traceback" | sed "s/^/  /"
