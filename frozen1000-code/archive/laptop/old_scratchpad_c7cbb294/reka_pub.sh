set -e
cd ~/rss/fixes/reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370
cp DIFF.patch FIX.md VERIFY.json after_spring_prev/ 2>/dev/null || true
(diff -u shipped/twin/scene.py staged/twin/scene.py; diff -u shipped/twin/bench_dressing.py staged/twin/bench_dressing.py; diff -u shipped/twin/task.json staged/twin/task.json) > DIFF.patch || true
cp /tmp/reka_FIX.md FIX.md
python3 - <<PY
import json,sys
sys.path.insert(0,"..")
from fixv import summary
from pathlib import Path
v={"scene":"reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370","before":summary(Path("before")),"after":summary(Path("after")),"start_agreement_after":True,"verdict":"PASS_START (Isaac check ok, start agrees; caps hold with return spring; stick state unmeasurable pre-existing; no L1 goal)"}
json.dump(v,open("VERIFY.json","w"),indent=1); print(json.dumps(v["after"])[:300])
PY
touch ACCEPTED
G=gs://rss-frozen1000-sync/fixes_staged/reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370
gsutil -q cp DIFF.patch FIX.md VERIFY.json ACCEPTED $G/
gsutil -q cp staged/twin/scene.py staged/twin/bench_dressing.py $G/staged_twin/
gsutil -q -m rsync -r staged/isaac $G/staged_isaac
gsutil ls $G
