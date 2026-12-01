#!/bin/bash
# batch.sh S : release every precheck-OK scene not yet released, one at a time, with thermal gate
S=$1; export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
[ -s $S/precheck.json ] || { echo 'no fresh precheck.json: skipping batch'; echo BATCH_DONE; exit 0; }
[ $(( $(date +%s) - $(stat -c %Y $S/precheck.json) )) -lt 1800 ] || { echo 'precheck.json older than 30 min: skipping batch'; echo BATCH_DONE; exit 0; }
temp(){ sensors | awk '/Package id 0/{gsub(/[+°C]/,"",$4); print int($4)}'; }
for sid in $(python3 -c "
import json; p=json.load(open('$S/precheck.json'))
done_=set(open('$S/released.txt').read().split()) if __import__('os').path.exists('$S/released.txt') else set()
print(' '.join(s for s,r in p.items() if not r['issues'] and s not in done_))"); do
  t=$(temp); if [ "$t" -gt 90 ]; then echo "HOT $t, pausing"; while [ "$(temp)" -ge 75 ]; do sleep 30; done; fi
  echo "$(date +%T) temp=$(temp) $sid"
  nice -n 19 python3 -I $S/scripts/release_one.py $S $sid 2>&1 | tail -2
done
echo BATCH_DONE
