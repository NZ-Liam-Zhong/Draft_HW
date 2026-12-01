#!/bin/bash
# Promote rod re-exports that pass Isaac but not the Newton/MuJoCo cross-check (roundtrip) -- user decision
# 2026-11-04: "If it behaves correctly in isaac then it is good; say on the scene that it passed Isaac but not the
# cross-check". Needs validation, isaac_check and grain_check ok. The old export is kept as isaac.prev; the scene's
# isaac/CROSSCHECK.md and isaac/crosscheck.json say what passed and what did not. Loops every 5 min with "loop".
NAS=/mnt/nas/Finished_Scenes/rss; LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/promote_rods.log
promote() {
for d in $NAS/*/isaac.rods_failed; do
  [ -d "$d" ] || continue; s=$(basename $(dirname $d))
  note=$(python3 -I - "$d" <<'EOF'
import json, sys, time
d = sys.argv[1]
def j(n):
    try: return json.load(open(f"{d}/{n}.json"))
    except Exception: return None
v, r, i, g = j("validation"), j("roundtrip"), j("isaac_check"), j("grain_check")
if not (v and v.get("ok") and i and i.get("ok") and g and g.get("ok")):
    print("KEEP"); sys.exit()
worst = (r or {}).get("worst_drift") or [{}]
info = {"isaac_ok": True, "isaac_tolerance": i.get("tolerance"), "isaac_max_rope_drift_m": i.get("max_rope_drift_m"),
        "isaac_max_rest_drift_m": i.get("max_rest_drift_m"),
        "crosscheck_ok": bool(r and r.get("ok")), "crosscheck_finished": r is not None,
        "crosscheck_pose_ok": (r or {}).get("pose_ok"), "crosscheck_rest_ok": (r or {}).get("rest_ok"),
        "crosscheck_max_rest_drift_m": (r or {}).get("max_rest_drift_m"), "crosscheck_worst_body": worst[0].get("body"),
        "why": "rods/cables/bands export as physical capsule chains (2026-11-04). The Newton/MuJoCo cross-check "
               "approximates them more crudely than Isaac (a cord clamped only at an end is not held; a band's "
               "closing spring is dropped), so a cord can drift there while it stays at rest in Isaac.",
        "promoted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
json.dump(info, open(f"{d}/crosscheck.json", "w"), indent=2)
cc = "did not finish" if r is None else f"failed (rest drift {info['crosscheck_max_rest_drift_m']:.3f} m, worst {info['crosscheck_worst_body']})"
open(f"{d}/CROSSCHECK.md", "w").write(
    "# Passed Isaac, not the cross-check\n\n"
    f"- Isaac Sim 6.2 check: **passed** ({i.get('tolerance')}; rope drift {i.get('max_rope_drift_m') or 0:.4f} m, "
    f"rigid drift {i.get('max_rest_drift_m') or 0:.5f} m over 1.5 s at rest)\n"
    f"- Newton/MuJoCo cross-check (roundtrip): **{cc}**\n\n" + info["why"] + "\n")
print("PROMOTE")
EOF
)
  if [ "$note" = PROMOTE ] && [ ! -e $NAS/$s/isaac.prev ]; then
    mv $NAS/$s/isaac $NAS/$s/isaac.prev && mv $d $NAS/$s/isaac && echo "$(date +%T) promoted $s (Isaac pass, cross-check fail)" >> $LOG
  elif [ "$note" = KEEP ] && [ ! -e $d/.logged ]; then
    # the scene keeps its old export, whose cords are frozen shapes: say so on the scene, and why the physical one failed
    python3 -I - "$d" "$NAS/$s/isaac" <<'EOF2'
import json, sys
d, cur = sys.argv[1], sys.argv[2]
def j(n):
    try: return json.load(open(f"{d}/{n}.json"))
    except Exception: return None
v, i, g = j("validation"), j("isaac_check"), j("grain_check")
why = []
if not (v and v.get("ok")): why.append("the exporter's validation failed")
if not (i and i.get("ok")):
    w = ((i or {}).get("rest_failures") or [{}])[0]
    why.append(f"Isaac Sim check failed: {(i or {}).get('n_bodies_over_rest_tol')} bodies moved at rest, "
               f"rope drift up to {(i or {}).get('max_rope_drift_m') or 0:.3g} m (worst {w.get('body')})")
if i and not i.get("deformables_ok", True):
    sank = [f"{d['prim'].split('/')[-1]} ({(d.get('lowest_point_drop_m') or 0) * 100:.0f} cm)" for d in i.get("deformables") or []
            if not d.get("finite", True) or (d.get("lowest_point_drop_m") or 0) >= 0.05]
    why.append("soft items sank in Isaac with the physical cords in: " + ", ".join(sank[:8]))
if not (g and g.get("ok")): why.append("the grain check failed")
info = {"rods_physical": False, "physical_reexport_failed": True, "why": why, "failed_export": "../isaac.rods_failed"}
json.dump(info, open(f"{cur}/rods_note.json", "w"), indent=2)
open(f"{cur}/RODS_NOTE.md", "w").write(
    "# Cords in this export are not physical\n\n"
    "The rods/cables/bands in this Isaac export are frozen shapes: visible, but a robot cannot move or bend them.\n"
    "A physical re-export (capsule chains, 2026-11-04) was tried and failed:\n\n" + "".join(f"- {x}\n" for x in why) +
    "\nThat export is kept beside this one in isaac.rods_failed/ for debugging. The rest of this scene passed its\n"
    "checks as delivered.\n")
EOF2
    touch $d/.logged; echo "$(date +%T) kept old export: $s (physical re-export failed; RODS_NOTE.md written)" >> $LOG
  fi
done; }
promote; while [ "$1" = loop ]; do sleep 300; promote; done
