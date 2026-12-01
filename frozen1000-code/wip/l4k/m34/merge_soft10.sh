#!/bin/bash
# on l4k: back up briefs/queue/orch, merge soft10 briefs, raise MAX_SESS 2->3 (staged, not restarted)
set -e; cd ~/rss/m34; T=$(date +%H%M)
cp -p briefs.json briefs.json.bak_soft10_$T; cp -p m34_queue.csv m34_queue.csv.bak_soft10_$T; cp -p m34_orch3.py m34_orch3.py.bak_soft10_$T
python3 - <<'PY'
import json
b=json.load(open('briefs.json')); n=json.load(open('soft10_briefs.json'))
clash=[k for k in n if k in b]; assert not clash, clash
b.update(n); json.dump(b,open('briefs.json','w'),indent=1,ensure_ascii=False); print('briefs',len(b))
PY
grep -q "MAX_SESS = 2;" m34_orch3.py && sed -i 's/MAX_SESS = 2;/MAX_SESS = 3;/' m34_orch3.py
grep -n "^BUDGET" m34_orch3.py; python3 -m py_compile m34_orch3.py && echo compiled
grep -q '"soft"' prep_m34.py || sed -i 's/if b\["kind"\] in ("band", "bag", "bagfill", "plug", "unplug")/if b["kind"] in ("band", "bag", "bagfill", "plug", "unplug", "soft")/' prep_m34.py
grep -n '"soft")' prep_m34.py; echo T=$T
