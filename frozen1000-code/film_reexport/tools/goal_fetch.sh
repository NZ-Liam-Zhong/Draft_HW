#!/bin/bash
# goal_fetch.sh <goal url or path> <dest goal.json>: copy a Level 1 goal AND the files it references (deformable_points[*].file are
# relative to the goal's directory, level1.py goal["_dir"]); without them level1 logs an error and the shapes are not applied (0/N).
U=$1; D=$2; gsutil -q cp "$U" "$D" 2>/dev/null || exit 1
for f in $(python3 -c "import json,sys;g=json.load(open(sys.argv[1]));print(' '.join(sorted({v['file'] for v in (g.get('deformable_points') or {}).values() if isinstance(v,dict) and v.get('file')})))" "$D" 2>/dev/null); do
  mkdir -p "$(dirname "$(dirname "$D")/$f")"; gsutil -q cp "$(dirname "$U")/$f" "$(dirname "$D")/$f" || echo "goal_fetch: MISSING $(dirname "$U")/$f" >&2; done
exit 0
