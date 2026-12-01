cd ~/rss/fixes; s=egoinfinity__GX011133_b4e4e51e327b
python3 fixv.py report $s > /dev/null
python3 - <<'PY'
import json, subprocess
s = "egoinfinity__GX011133_b4e4e51e327b"
v = json.load(open(f"{s}/VERIFY.json"))
v["addendum_zero_margin_batch"] = {"edit": "case_interior z_range (.0016,.030) -> (-.0004,.030)", "after": json.loads(subprocess.run(["python3", "fixv.py", "summary", f"{s}/after_zm"], capture_output=True, text=True).stdout)}
json.dump(v, open(f"{s}/VERIFY.json", "w"), indent=1)
open(f"{s}/FIX.md", "a").write("Addendum (zero-margin batch, 2026-11-12): `case_interior` had the same zero margin (z floor .0016 = the case floor where the exerciser and strips rest); lowered to -.0004 by the batch rule. Not re-exported (regions are not in the bundle). Re-verified: start agreement holds, saved Level 1 goal 6/6 GOAL VALID. The running Level 2 used the version before this addendum.\n")
PY
./publish.sh $s $PWD/$s/l1_ref/doability/goal.json | tail -1
echo "ACCEPTED 2026-11-12 by user decision (carton_interior) + zero-margin batch rule addendum (case_interior -2 mm, re-verified 6/6); staged only, not yet released" > /tmp/acc133; gcloud storage cp -q /tmp/acc133 gs://rss-frozen1000-sync/fixes_staged/$s/ACCEPTED 2>&1 | grep -iv copying
grep "^[-+][^-+]" $s/DIFF.patch
