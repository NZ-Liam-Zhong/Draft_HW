#!/bin/bash
for d in "$@"; do [ -f $d/level1/level1_result.json ] && python3 -c "
import json;d=json.load(open('$d/level1/level1_result.json'))
print('$d'.split('/')[1][:28],'$d'.split('/')[-1],d['pass'],d['stable'],sum(bool(c.get('pass')) for c in d['checks']),len(d['checks']),d.get('verdict_note'),'jb',len(d.get('joint_breaks') or []),[(c['check']['args'].get('a'),str(c.get('value'))[:8]) for c in d['checks'] if not c.get('pass')][:6])"; done
