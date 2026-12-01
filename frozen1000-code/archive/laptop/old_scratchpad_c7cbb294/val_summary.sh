#!/bin/bash
# val_summary.sh ROOTS...: one line per dev validation op (result.json under ~/rss/l2gap_dev/root_<mode>)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
TO=90 $S/j.sh "cd ~/rss/l2gap_dev; for m in $*; do for f in root_\$m/*__g*/result.json; do [ -f \$f ] && python3 -c \"
import json;r=json.load(open('\$f'));ns=[n for n in r.get('nodes',[]) if n['tool'].startswith('mech.') or n['tool']=='place.pick_place']
print('\$m', r['scene'][-22:], 'g%s' % r['group'], 'STRICT' if r['pass_strict'] else ('relaxed' if r['pass_relaxed'] else 'fail'), r.get('failure_label') or '', str(r.get('check_values'))[:60], '|', ' || '.join(str(n['detail'])[:110] for n in ns if not n['ok'])[:330])\"; done; done"
