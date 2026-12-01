#!/bin/bash
# collect.sh PREFIX (dm|ss|sm): one line per finished job from gs out/f7c2/f7c2<PREFIX>NN/RESULT.md
B=gs://rss-frozen1000-sync/jobpool/out/f7c2; P=$1
for d in $(gsutil ls $B/ 2>/dev/null | grep "/f7c2$P"); do d=${d%/}; j=$(basename $d); r=$(gsutil cat $d/RESULT.md 2>/dev/null) || { echo "$j (no RESULT)"; continue; }
 echo "$r" | tail -1 | python3 -c "
import json,sys
st='$(echo "$r" | head -1 | cut -d' ' -f3)'
try: d=json.loads(sys.stdin.read())
except Exception: print('$j', st, 'no summary'); sys.exit()
def c(k):
  v=d.get(k); return 'NA' if not isinstance(v,dict) else ('ok' if v.get('ok') else 'BAD')+'/%.1fmm'%(1e3*(v.get('max_rest_drift_m') or 0))
def l(k):
  v=d.get(k); return 'NA' if not isinstance(v,dict) else '%s%s%s'%(v['n'],'' if v.get('stable') else ' UNSTABLE',' br%d'%len(v['breaks']) if v.get('breaks') else '')
def p(k):
  v=d.get(k); return 'NA' if not isinstance(v,dict) else 'exc %s%s'%(v['max_excursion_mm'][0][1] if v['max_excursion_mm'] else 0,' NaN' if v['nan'] else '')
print('$j',st,d['sid'][:34],'x=',d.get('fed',d.get('shell_samples')),'| probe',p('old_probe'),'->',p('new_probe'),'| end',d.get('end_old_vs_new_mm',[[0,0]])[0][1] if d.get('end_old_vs_new_mm') else 'NA','| check',c('old_check'),'->',c('new_check'),'| L1',l('old_l1'),'->',l('new_l1'))"
done
