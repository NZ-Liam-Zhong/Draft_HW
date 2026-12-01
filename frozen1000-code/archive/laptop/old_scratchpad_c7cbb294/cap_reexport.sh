#!/bin/bash
# soft_reexport.sh <list> <host> <root> <gpu> <lane>: re-export delivered scenes with the soft-object fix (material
# no longer ignored by Isaac, calibrated bending, natural fold, renderer smoothing). A scene's isaac/ is replaced only
# when validation, Isaac and grain checks pass (the roundtrip cross-check is noted, per the user's rule); the old one
# is kept as isaac.pre_softfix/ and SOFTFIX.md says what changed. Otherwise the scene is left as it was.
LIST=$1; H=$2; R=$3; GPU=$4; L=$5; S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
CL=$S/cap_claims; LOG=$S/cap_reexport.log; NAS=/mnt/nas/Finished_Scenes/rss; mkdir -p $CL
sh_() { ssh -n -o BatchMode=yes $H "$@" 2>&1 | grep -v setlocale; }
while read -r s <&3; do
  [ -n "$s" ] || continue; mkdir $CL/$s 2>/dev/null || continue
  
  sh_ "mkdir -p $R/$s" >/dev/null
  rsync -a --exclude run -e "ssh -o BatchMode=yes" $NAS/$s/twin/ $H:$R/$s/twin/ < /dev/null || { echo "$(date +%T) $L $s push failed" >> $LOG; continue; }
  out=$(sh_ "bash $R/soft_run.sh $s $GPU $R" | tr '\n' ' ')
  T=$(mktemp -d $S/softnew.XXXX)
  rsync -a -e "ssh -o BatchMode=yes" $H:$R/$s/isaac/ $T/isaac/ < /dev/null
  v=$(python3 -I - "$T/isaac" <<'PY'
import json, sys
d = sys.argv[1]
def j(n):
    try: return json.load(open(f"{d}/{n}.json"))
    except Exception: return None
v, i, g, r = j("validation"), j("isaac_check"), j("grain_check"), j("roundtrip")
ok = bool(v and v.get("ok") and i and i.get("ok") and (g is None or g.get("ok") is not False))
print(("PASS" if ok else "FAIL"), (i or {}).get("tolerance"), "cross-check", "ok" if (r or {}).get("ok") else ("not finished" if r is None else "failed"))
PY
)
  if [[ "$v" == PASS* ]] && [ -f $T/isaac/scene.usda ]; then
    { if [ -e $NAS/$s/isaac.pre_softfix ]; then mv $NAS/$s/isaac $NAS/$s/isaac.pre_cap; else mv $NAS/$s/isaac $NAS/$s/isaac.pre_softfix; fi; } && rm -f $NAS/$s/CLOTH_NOTE.md && cp -a $T/isaac $NAS/$s/isaac && printf "# Soft objects fixed (2026-11-06, soft contact gap capped at 0.5 mm)\n\nRe-exported with the soft-object fix: the cloth/bag/soft material is no longer ignored by Isaac (it ran on PhysX's default, nearly bend-free material: crumpled, crystalline folds), bending is calibrated to RoboSimStudio's, folded sheets keep their rest shape, and cloth is drawn with renderer smoothing.\nResult: Isaac %s; %s. The previous export is isaac.pre_softfix/ (or isaac.pre_cap/ when a soft-fix export already existed).\n" "$(echo $v | cut -d' ' -f2)" "$(echo $v | cut -d' ' -f3-)" > $NAS/$s/isaac/SOFTFIX.md
  fi
  echo "$(date +%T) lane$L/$H $s: $v | $out" >> $LOG
  rm -rf $T; sh_ "rm -rf $R/$s" >/dev/null
done 3< "$LIST"
echo "$(date +%T) lane$L done" >> $LOG
