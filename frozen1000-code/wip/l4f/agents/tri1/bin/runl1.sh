#!/bin/bash
# runl1.sh <sid> <outname> [goal]: run level1 on /tmp/tri1/runs/<sid>/assembled.json
export OMNI_KIT_ACCEPT_EULA=YES
R=/tmp/tri1/runs/$1; A=$R/assembled.json; O=$R/$2; mkdir -p $O
[ "$3" = "-" ] && set -- "$1" "$2" "" "$4"; [ -n "$4" ] && TK=$4
G=${3:-$(python3 -c "import json;print(json.load(open('$A'))['goal'])")}
ARGS=$(python3 -c "
import json;a=json.load(open('$A'))
print('--bundle',a['bundle'],*(['--task',a['task'],'--info',a['info']] if a['mode']=='pkg' else ['--twin',a['twin']]))")
timeout 1800 ~/rss/isaac/bin/python ${TK:-~/rss/isaac_doab}/level1.py $ARGS --goal $G --out $O > $O/run.log 2>&1
python3 -c "
import json;r=json.load(open('$O/level1_result.json'))
f=[c for c in r['checks'] if not c.get('pass')]
print('$1|$2|'+('PASS' if r.get('pass') else 'FAIL')+'|stable=%s|%d/%d|unmeas=%s|err=%s|fail=%s'%(r.get('stable'),len(r['checks'])-len(f),len(r['checks']),len(r.get('unmeasurable') or []),str(r.get('error'))[:80],[(c['check'].get('measure'),c['check'].get('args',{}).get('a'),c.get('value')) for c in f][:8]))" 2>/dev/null || echo "$1|$2|ERROR $(tail -3 $O/run.log | tr '\n' ' ' | cut -c1-300)"
