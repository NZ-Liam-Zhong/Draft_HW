#!/bin/bash
# run_rv.sh <jobid>: Level 1 re-verify of staged fixes on the live graders (live copy tk_live: level1 91b54a6f / doab_eval f4912395), 2 repeats per scene.
J=$(cd "$(dirname "$0")" && pwd); cd "$J"; export OMNI_KIT_ACCEPT_EULA=YES; export TMPDIR=$J/tmp; mkdir -p tmp res
OUTGS=gs://rss-frozen1000-sync/jobpool/out/tri4/$1; T0=$(date +%s)
md5sum tk_live/level1.py tk_live/doab_eval.py > md5s.txt
one() { s=$1; k=$2; O=$J/res/$s/r$k; mkdir -p $O; A=$(cat $J/scenes/$s/args.txt | sed "s#@S#$J/scenes/$s#g")
  timeout 2400 ~/rss/isaac/bin/python $J/tk_live/level1.py $A --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log
  python3 -c "
import json;r=json.load(open('$O/level1_result.json'));f=[c for c in r['checks'] if not c.get('pass')]
print('$s|r$k|'+('PASS' if r.get('pass') else 'FAIL')+'|stable=%s|%d/%d|unmeas=%d|fail=%s'%(r.get('stable'),len(r['checks'])-len(f),len(r['checks']),len(r.get('unmeasurable') or []),[(c['check'].get('measure'),c.get('value')) for c in f][:6]))" 2>/dev/null || echo "$s|r$k|ERROR"; }
export -f one; export J
for s in $(ls scenes); do echo "$s 1"; echo "$s 2"; done | xargs -P 3 -L 1 bash -c 'one $0 $1' | tee summary.txt
tar czf out.tgz summary.txt md5s.txt $(find res -name level1_result.json) $(find res -name run.log)
N=$(( 2 * $(ls scenes | wc -l) )); E=$(grep -c '|ERROR' summary.txt)
{ echo "# $1 $([ $E -eq 0 ] && [ $(wc -l < summary.txt) -eq $N ] && echo DONE || echo FAILED)"; echo "host $(hostname) runtime $(( $(date +%s)-T0 ))s runs $N errors $E"; cat md5s.txt; cut -c1-200 summary.txt; } > RESULT.md
gsutil -q cp out.tgz summary.txt RESULT.md "$OUTGS/"; exit 0
