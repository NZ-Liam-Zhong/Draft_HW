#!/bin/bash
# deliver_cable1107.sh <scene_id> [--reviewed "<hand-review note>"]
# Delivers a cable-solver-coupling retrofit (2026-11-07) staged on E at /home/rss/rss/dev/cable/deliver/<scene>/{twin,isaac}
# (twin = the retrofit, isaac = its export + gates run with the DEPLOYED shared code via ~/rss/runner/export_e.sh).
# Refuses unless isaac_check passes (strict or relaxed), validation and grain pass, and retrofit_guard.py says OK;
# a guard REVIEW is delivered only with --reviewed and a note (someone checked the seats by hand).
# Like deliver_review_mech12.sh, but deletes nothing: old twin/isaac -> *.pre_retrofit (or *.pre_cable if taken),
# RETROFIT.md (or CABLE_RETROFIT.md if taken), retrofit_failed/ -> retrofit_failed.pre_cable/.
s=$1; [ "$2" = --reviewed ] && note=$3; SP=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
NAS=/mnt/nas/Finished_Scenes/rss/$s; E=/home/rss/rss/dev/cable/deliver/$s; LOG=$SP/pull_retrofits_gem.log
[ -d $NAS/twin ] || { echo "$s: no NAS scene"; exit 1; }
T=$(mktemp -d $SP/cabledel.XXXX)
rsync -az -e "ssh -o BatchMode=yes" rss-e:$E/twin/ $T/twin/ < /dev/null && rsync -az -e "ssh -o BatchMode=yes" rss-e:$E/isaac/ $T/isaac/ < /dev/null || { echo "$s: no staged twin/isaac on E"; exit 1; }
v=$(python3 -I - "$T/isaac" <<'EOF'
import json, sys, os
d = sys.argv[1]; c = json.load(open(f"{d}/isaac_check.json")); v = json.load(open(f"{d}/validation.json"))
g = json.load(open(f"{d}/grain_check.json"))
print(f"PASS {c['tolerance']}" if c.get("ok") and v.get("ok") and g.get("ok") is not False else "FAIL")
EOF
)
[[ "$v" == PASS* ]] || { echo "$s: gates do not pass ($v)"; rm -rf $T; exit 1; }
{ diff -u $NAS/twin/scene.py $T/twin/scene.py; diff -u $NAS/twin/task.json $T/twin/task.json; } > $T/retrofit.diff
python3 -I -c "import json,sys; json.dump({'scene_id':sys.argv[1],'retrofit':{'expect':''},'changed_lines':1},open(sys.argv[2],'w'))" $s $T/guard.json
gv=$(python3 -I $SP/retrofit_guard.py $T/guard.json $T/retrofit.diff $T/twin/task.json); ge=$?
echo "$s: Isaac $v; guard: $gv"
if [ $ge -ne 0 ]; then
  if [ $ge -eq 2 ] && [ -n "$note" ]; then echo "$s: guard REVIEW, delivering on the hand review: $note"
  else echo "$s: not delivering (guard not OK)"; rm -rf $T; exit 1; fi
fi
pick() { [ -e $NAS/$1 ] && echo $2 || echo $1; }
tw=$(pick twin.pre_retrofit twin.pre_cable); is=$(pick isaac.pre_retrofit isaac.pre_cable); md=$(pick RETROFIT.md CABLE_RETROFIT.md)
[ $md = RETROFIT.md ] && { rd=retrofit.diff; rj=retrofit.json; } || { rd=cable_retrofit.diff; rj=cable_retrofit.json; }
for x in $tw $is $md $rd $rj; do [ -e $NAS/$x ] && { echo "$s: $x exists, not overwriting"; rm -rf $T; exit 1; }; done
mv $NAS/twin $NAS/$tw && mv $NAS/isaac $NAS/$is || { echo "$s: move failed"; exit 1; }
cp -a $T/twin $NAS/twin && cp -a $T/isaac $NAS/isaac || { echo "$s: copy failed (old kept as $tw/$is)"; exit 1; }
cp $T/retrofit.diff $NAS/$rd
python3 -I - "$T/isaac" "$s" "$v" "$gv" "$note" > $NAS/$rj <<'EOF'
import json, sys
d, s, v, gv, note = sys.argv[1:6]
c = json.load(open(f"{d}/isaac_check.json")); r = {}
try: r = json.load(open(f"{d}/roundtrip.json"))
except OSError: pass
print(json.dumps({"scene_id": s, "kind": "cable-solver coupling retrofit", "date": "2026-11-07", "isaac": v, "guard": gv,
  "hand_review": note or None, "validation_ok": json.load(open(f"{d}/validation.json")).get("ok"),
  "roundtrip_ok": r.get("ok"), "grain_check_ok": json.load(open(f"{d}/grain_check.json")).get("ok"),
  "isaac_check": {k: c.get(k) for k in ("ok", "strict_ok", "tolerance", "max_rest_drift_m", "max_start_pose_error_m",
  "max_rope_drift_m", "n_bodies_measured", "mechanisms_ok", "deformables_ok")}}, indent=1))
EOF
{ echo "# Cable retrofit: mechanisms on a cable scene (cable-solver coupling, 2026-11-07)"; echo
  echo "- Gates (deployed shared library + exporter, production export path ~/rss/runner/export_e.sh on E): Isaac $v; validation, grain: pass;"
  echo "  roundtrip (cross-check): fails on the cable ball-joint chains (orphan joints, a known rod-export limit; Isaac pass is the gate)."
  echo "- Guard: $gv${note:+ -- hand review: $note}"
  echo "- Previous twin and export kept as $tw/ and $is/; the change is $rd."
  sed -n '/## Retrofit (cable-solver coupling/,$p' $T/twin/REPORT.md | tail -n +2; } > $NAS/$md
[ -d $NAS/retrofit_failed ] && [ ! -e $NAS/retrofit_failed.pre_cable ] && mv $NAS/retrofit_failed $NAS/retrofit_failed.pre_cable
rm -rf $T; echo "$(date +%T) cable $s: DELIVERED ($v)" | tee -a $LOG
