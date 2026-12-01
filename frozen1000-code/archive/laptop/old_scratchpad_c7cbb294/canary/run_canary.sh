#!/bin/bash
# run_canary.sh <label>: re-export + Isaac-check every canary scene with the CURRENT exporter/Isaac (via C's export
# service, the same path as the delivery gates) and write canary/<label>.json. Compare two labels with compare.py.
# Use it before/after an Isaac, PhysX or exporter change (2026-11-06).
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; L=${1:?label}; OUT=$S/canary/$L.jsonl; : > $OUT
for s in $(python3 -c "import json;print(' '.join(json.load(open('$S/canary_set.json'))['scenes']))"); do
  bash $S/diag_scene.sh $s twin > /dev/null 2>&1
  ssh -n -o BatchMode=yes rss-c "python3 - /autodl-fs/data/rss/hosts/C/diag/$s/isaac $s <<'PY'
import json, sys
d, s = sys.argv[1], sys.argv[2]
try: c = json.load(open(d + '/isaac_check.json'))
except Exception as e: print(json.dumps({'scene': s, 'error': str(e)})); sys.exit()
try: m = json.load(open(d + '/manifest.json'))
except Exception: m = {}
deform = c.get('deformables') or []
mech = c.get('mechanisms') or []
print(json.dumps({'scene': s, 'ok': c.get('ok'), 'tolerance': c.get('tolerance'), 'finite': c.get('finite'),
  'max_rest_drift_m': c.get('max_rest_drift_m'), 'max_soft_motion_m': max([x.get('max_point_motion_m') or 0 for x in deform] or [0]),
  'max_soft_drop_m': max([x.get('lowest_point_drop_m') or 0 for x in deform] or [0]),
  'mechanisms_ok': c.get('mechanisms_ok'), 'mechanisms_failed': [x.get('name') for x in mech if x.get('ok') is False],
  'joint_breaks': len(c.get('joint_break_events') or []), 'rigid_bodies': c.get('rigid_bodies_in_stage'), 'soft_pieces': len(deform),
  'versions_check': c.get('versions'), 'versions_export': m.get('versions')}))
PY
rm -rf /autodl-fs/data/rss/hosts/C/diag/$s" 2>/dev/null | grep -v setlocale >> $OUT
done
echo "$(date +%T) canary $L: $(wc -l < $OUT) scenes -> $OUT"
