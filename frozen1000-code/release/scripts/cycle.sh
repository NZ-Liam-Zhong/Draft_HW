#!/bin/bash
# cycle.sh S : one loop pass - refresh accepted list, hash new ones on VM, precheck, release; report rebuilt_missing
S=$1; export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
exec 9>$S/.cycle.lock; flock -n 9 || { echo "another cycle holds the lock; skipping"; exit 0; }
echo "=== cycle $(date +%FT%T)"
nice -n 19 gcloud storage ls 'gs://rss-frozen1000-sync/fixes_staged/*/ACCEPTED' > $S/accepted_markers.txt 2>/dev/null
python3 - "$S" <<'PY'
import csv, sys, os
S = sys.argv[1]
m = set(l.strip().split('/')[-2] for l in open(f'{S}/accepted_markers.txt') if l.strip())
a = set(x['scene_id'] for x in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv'))) if x['status'].lower() == 'accepted')
old = set(open(f'{S}/accepted_ids.txt').read().split())
both = set(m)  # bucket ACCEPTED marker is authoritative (coordinator 2026-11-14); CSV status is informational
_eval = {x for x in both if x.startswith('eval_') or (len(x) == 32 and all(c in '0123456789abcdef' for c in x))}
both = both - _eval  # eval/rebuild stagings go through their own routes
print('markers', len(m), 'csv accepted', len(a), 'both', len(both), 'marker-only', sorted(m - a), 'csv-only', sorted(a - m))
new = sorted(both - old)
print('NEW accepted count', len(new), ':', new)
open(f'{S}/accepted_ids.txt', 'a').write(''.join(s + '\n' for s in new))
rel = set(open(f'{S}/released.txt').read().split())
pend = sorted(both - rel)
print('pending (accepted, unreleased):', len(pend))
open(f'{S}/new_ids.txt', 'w').write('\n'.join(pend) + ('\n' if pend else ''))
PY
if [ -s $S/new_ids.txt ]; then
  for s in $(cat $S/new_ids.txt); do rm -rf $S/meta/$s; mkdir -p $S/meta/$s; nice -n 19 gcloud storage cp -q "gs://rss-frozen1000-sync/fixes_staged/$s/*" $S/meta/$s/ 2>/dev/null; done
  timeout 600 nice -n 19 gcloud compute ssh rss-fix-l4h --project domino-514406 --zone asia-southeast1-c --command 'nice -n 19 python3 -c "$(echo '"$(base64 -w0 $S/scripts/vm_manifest.py)"' | base64 -d)"' < $S/accepted_ids.txt > $S/vm_manifest.json.new 2>/dev/null && mv $S/vm_manifest.json.new $S/vm_manifest.json
  nice -n 19 gcloud storage ls 'gs://rss-frozen1000-sync/film_reexport/out/*/ACCEPTED' 2>/dev/null | sed 's|.*/out/||;s|/ACCEPTED||' > $S/film_acc_live.txt
  rm -f $S/precheck.json
  nice -n 19 python3 -I $S/scripts/precheck.py $S > $S/precheck.log 2>&1
  grep -q Traceback $S/precheck.log && { echo 'PRECHECK CRASHED: no fix releases this cycle'; rm -f $S/precheck.json; }
  grep -F -f $S/new_ids.txt $S/precheck.log
  nice -n 19 $S/scripts/batch.sh $S
fi
echo "rebuilt_missing listing:"; nice -n 19 gcloud storage ls gs://rss-frozen1000-sync/rebuilt_missing/ 2>&1 | head -50
echo "--- rebuild/film scan"; nice -n 19 python3 -I $S/scripts/scan_new.py $S | tee $S/scan.out
temp(){ sensors | awk '/Package id 0/{gsub(/[+°C]/,"",$4); print int($4)}'; }
for x in $(awk '/^REBUILD_GO /{print $2}' $S/scan.out); do t=$(temp); [ "$t" -gt 90 ] && { echo "HOT $t"; while [ "$(temp)" -ge 75 ]; do sleep 30; done; }; nice -n 19 python3 -I $S/scripts/release_rebuild.py $S $x 2>&1 | tail -2; done
awk '/^FILM_GO /{print $2, ($3=="rebase"?"--rebase":"")}' $S/scan.out | while read x rb; do t=$(temp); [ "$t" -gt 90 ] && { echo "HOT $t"; while [ "$(temp)" -ge 75 ]; do sleep 30; done; }; nice -n 19 python3 -I $S/scripts/release_film.py $S $x $rb 2>&1 | tail -3; done

echo "--- repoint scan"; nice -n 19 python3 -I $S/scripts/scan_repoint.py $S | tee $S/repoint.out
for x in $(awk '/^REPOINT_GO /{print $2}' $S/repoint.out); do nice -n 19 python3 -I $S/scripts/repoint.py $S $x 2>&1 | tail -2; done
echo "--- eval retrofit scan"
python3 -I - "$S" > $S/eval_cands.txt <<'PYX'
import csv, sys
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
ev = {r['frozen_id'] for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')) if r['frozen_cohort'].startswith('eval_')}
acc = {l.strip().split('/')[-2] for l in open(f'{S}/accepted_markers.txt') if l.strip()}
rel = set(open(f'{S}/released.txt').read().split()) | set(open(f'{S}/released_rebuilds.txt').read().split())
import re
out = set()
for a in acc:
    m = re.fullmatch(r'(eval_\d+)__(.+)', a)
    fid = m.group(2) if m else a
    if fid in ev and fid not in rel: out.add(a)
print('\n'.join(sorted(out)))
PYX
for x in $(cat $S/eval_cands.txt); do
  if gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$x/staged/BENCHMARK_STATUS.json >/dev/null 2>&1; then
    nice -n 19 python3 -I $S/scripts/release_eval.py $S $x 2>&1 | tail -2
  fi; done
echo "--- from-fix rebuild scan"
python3 -I - "$S" > $S/fromfix_cands.txt <<'PYX'
import csv, sys
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
fr = {r['frozen_id']: r for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv'))}
acc = {l.strip().split('/')[-2] for l in open(f'{S}/accepted_markers.txt') if l.strip()}
rel = set(open(f'{S}/released.txt').read().split()) | set(open(f'{S}/released_rebuilds.txt').read().split())
for a in sorted(acc - rel):
    r = fr.get(a)
    if r and 'removed from NAS' in r['frozen_cohort'] and r['exists'] == 'False': print(a)
PYX
for x in $(cat $S/fromfix_cands.txt); do
  if gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$x/staged_twin/job.json >/dev/null 2>&1 && ! gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$x/HOLD >/dev/null 2>&1; then
    nice -n 19 python3 -I $S/scripts/release_rebuild.py $S $x --from-fix 2>&1 | tail -2 && grep -q "^$x\$" $S/released_rebuilds.txt && echo $x >> $S/released.txt
  else echo "  FROMFIX $x: no staged_twin/job.json or HOLD"; fi; done
