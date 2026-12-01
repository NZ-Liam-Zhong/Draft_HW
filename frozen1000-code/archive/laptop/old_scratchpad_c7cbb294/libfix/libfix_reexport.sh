#!/bin/bash
# libfix_reexport.sh <list> <gpu> <lane> (user-approved 2026-11-07): re-export delivered scenes on E with the deployed
# combined library update (cloth rest fit + escape/diverged reset, screw links, foam smoothing + soft inset), using
# E's production export (runner/export_e.sh = runner.isaac_export(): export, roundtrip, isaac_check, grain_check).
# Per scene, on the NAS:
#   PASS (validation + Isaac + grain; the roundtrip cross-check is noted, per the user's rule): isaac/ -> isaac.pre_libfix1107/,
#        the new export becomes isaac/ with LIBFIX.md. This also corrects a stale pass report.
#   FAIL: the new export is kept as isaac.libfix_failed_1107/ (isaac/ untouched). If the scene's isaac_check.json claims a
#        pass, KNOWN_FAILING.md says it does not pass today's export (no stale pass stays on the NAS), and the scene goes
#        to E's clean-up lane (aux1 state/queued, kind "stalefail").
# Lanes claim scenes (mkdir under claims/). E's work copy is deleted after each scene. Nothing on the NAS is deleted.
LIST=$1; GPU=$2; L=$3; S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; W=$S/libfix
CL=$W/claims; LOG=$W/libfix_reexport.log; NAS=/mnt/nas/Finished_Scenes/rss; E=rss-e-u; ER=/home/rss/libfix; mkdir -p $CL
e() { ssh -n -o BatchMode=yes $E "$@" 2>&1 | grep -v setlocale; }
while read -r s <&3; do
  [ -n "$s" ] || continue; mkdir $CL/$s 2>/dev/null || continue
  [ -e $NAS/$s/isaac.pre_libfix1107 ] || [ -e $NAS/$s/isaac.libfix_failed_1107 ] && { echo "$(date +%T) $s already done" >> $LOG; continue; }
  e "rm -rf $ER/$s; mkdir -p $ER/$s" >/dev/null
  rsync -a --exclude run --exclude __pycache__ -e "ssh -o BatchMode=yes" $NAS/$s/twin/ $E:$ER/$s/twin/ < /dev/null \
    || { echo "$(date +%T) lane$L $s: push failed" >> $LOG; continue; }
  out=$(e "bash ~/rss/runner/export_e.sh $ER/$s/twin $ER/$s/isaac $GPU" | grep -E '^exit' | tr '\n' ' ')
  T=$(mktemp -d $W/new.XXXX)
  rsync -a -e "ssh -o BatchMode=yes" $E:$ER/$s/isaac/ $T/isaac/ < /dev/null
  rsync -a -e "ssh -o BatchMode=yes" $E:$ER/$s/isaac.logs/ $T/isaac/libfix_logs/ < /dev/null
  v=$(python3 -I - "$T/isaac" "$NAS/$s/isaac/isaac_check.json" <<'PY'
import json, sys
d, old = sys.argv[1], sys.argv[2]
def j(p):
    try: return json.load(open(p))
    except Exception: return None
v, i, g, r = j(f"{d}/validation.json"), j(f"{d}/isaac_check.json"), j(f"{d}/grain_check.json"), j(f"{d}/roundtrip.json")
o = j(old) or {}
ok = bool(v and v.get("ok") and i and i.get("ok") and (g is None or g.get("ok") is not False))
worst = ""
if i:
    ds = sorted(i.get("deformables") or [], key=lambda x: -(x.get("max_point_motion_m") or 0))
    if ds: worst = f"worst soft {ds[0]['prim'].split('/')[-1]} {1000*(ds[0].get('max_point_motion_m') or 0):.0f} mm"
    rf = i.get("rest_failures") or []
    if rf: worst += f"; {len(rf)} rigid off pose (worst {rf[0]['body'].split('/')[-1]} {1000*rf[0]['drift_m']:.1f} mm)"
    if i.get("mechanisms_ok") is False: worst += "; mechanisms fail"
tol = (i or {}).get("tolerance") or ("no Isaac report" if i is None else "fail")
print("PASS" if ok else "FAIL", "|", tol, "|", "cross-check", "ok" if (r or {}).get("ok") else ("not finished" if r is None else "failed"),
      "|", worst or "-", "|", "old_claims_pass" if o.get("ok") else "old_not_pass")
PY
)
  if [[ "$v" == PASS* ]] && [ -f $T/isaac/scene.usda ]; then
    mv $NAS/$s/isaac $NAS/$s/isaac.pre_libfix1107 && cp -a $T/isaac $NAS/$s/isaac && printf "# Re-exported with the library update (2026-11-07)\n\nRe-exported with the combined library update: soft pieces rest at the gap they start with (no more overlap blasts), pieces that escaped or diverged in the settle start as built, screw links hold on light screws, foam stacks keep their spacing.\nResult: Isaac %s; %s. The previous export is isaac.pre_libfix1107/ (its isaac_check.json may predate today's gate).\n" "$(echo "$v" | cut -d'|' -f2 | xargs)" "$(echo "$v" | cut -d'|' -f3 | xargs)" > $NAS/$s/isaac/LIBFIX.md
    # an Isaac failure note is now history (kept, renamed)
    [ -f $NAS/$s/KNOWN_FAILING.md ] && mv $NAS/$s/KNOWN_FAILING.md $NAS/$s/KNOWN_FAILING.resolved_$(date +%Y%m%d%H%M).md
  else
    rm -rf $NAS/$s/isaac.libfix_failed_1107; cp -a $T/isaac $NAS/$s/isaac.libfix_failed_1107
    if [[ "$v" == *old_claims_pass* ]] && [ ! -f $NAS/$s/KNOWN_FAILING.md ]; then
      printf "# Known failing (2026-11-07)\n\nThis scene's isaac/isaac_check.json reports a pass, but that check is stale: re-exported today with the current library and gates it FAILS Isaac (%s; %s). Do not use it until it is fixed. Today's export is isaac.libfix_failed_1107/. It is in E's clean-up lane.\n" "$(echo "$v" | cut -d'|' -f2 | xargs)" "$(echo "$v" | cut -d'|' -f4 | xargs)" > $NAS/$s/KNOWN_FAILING.md
    fi
    python3 -I - "$s" "$v" <<'PY'
import json, sys, time
from pathlib import Path
s, v = sys.argv[1], sys.argv[2]
ST = Path("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/aux1/state")
if not any((ST / d / s).exists() for d in ("queued", "started", "staged", "done")):
    why = ("This delivered scene FAILS Isaac when re-exported today with the current library and gates (its old report said pass): "
           + v.split("|")[1].strip() + "; " + v.split("|")[3].strip() + ". Fix the scene so it passes: soft pieces must not move more "
           "than 100 mm at rest (strict), nothing overlapping or starting in the air, >= 1 mm between resting parts.")
    (ST / "queued" / s).write_text(json.dumps({"kind": "stalefail", "info": {"why": why}, "at": time.time()}))
PY
  fi
  echo "$(date +%T) lane$L $s: $v | $out" >> $LOG
  rm -rf $T; e "rm -rf $ER/$s" >/dev/null
done 3< "$LIST"
echo "$(date +%T) lane$L done" >> $LOG
