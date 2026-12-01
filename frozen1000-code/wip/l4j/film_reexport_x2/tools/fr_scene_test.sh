#!/bin/bash
# fr_scene.sh <sid> <priority>: fr_one.sh with the default film rule; if the scene is not ACCEPTED (VERIFY), retry with
# per-scene exporter settings (within the patch's options) and keep the first attempt that is accepted.
# Bag-family scenes (default = flat rest bend) are ALSO exported with the fold rule, and the better of the two is kept
# (accepted > no regression > more Level 1 checks passing > stable; flat on a tie) -- 36c262's sleeves pass 26/26 with
# fold vs 23/26 flat. VERIFY/status record both scores and the winner (rest_bend_compare).
# Fallbacks after that:
#   RSS_SOFT_UNCAP=near      (uncap only bodies near a deformable: 019fe71c's welded rail/screw far from any film broke
#                             when uncapped -- 2026-11-13 diagnosis)
#   RSS_FR_REST_BEND=flat    (non-bag scenes: the twin's flat rest angles -- b0d62d1d's standing zip bags)
#   RSS_SOFT_PILE_MIN=2      (any two touching light bodies count as a pile)
#   RSS_SOFT_CAP=0.5         (every body capped at 0.5 instead of uncapped)
#   RSS_SOFT_UNCAP=off       (fold rest shape only: shipped caps)
#   RSS_FR_REST_BEND=<other> RSS_SOFT_UNCAP=off  (shipped caps + the other rest rule: closest to the shipped export)
S=$1; P=$2; R=~/rss/film_reexport_x2; T=$R/tools; A=(); B=gs://rss-frozen1000-sync/film_reexport
if grep -qxF $S $T/wait.txt 2>/dev/null; then echo "{\"scene\": \"$S\", \"waiting_for_fix\": true}"; exit 0; fi
reg() { python3 -c "import json;r=json.load(open('$R/out/$S/status.json'));print(0 if r.get('accepted') else 1)" 2>/dev/null || echo 1; }
INFRA=0
try() { [ $INFRA = 1 ] && return 0; env "$@" bash $T/fr_one_test.sh $S $P > /dev/null 2>&1
  if [ -f $R/logs/$S/INFRA ]; then INFRA=1; return 0; fi
  n=$(reg); A+=("$*:$n"); [ "$n" = 0 ]; }
infra_exit() { gsutil -q -m rm -r $B/verify_exfix2/$S/ > /dev/null 2>&1
  echo "{\"scene\": \"$S\", \"infra_retry\": \"$(cat $R/logs/$S/INFRA)\"}"; exit 0; }

try RSS_SOFT_X=default; ok=$?
[ $INFRA = 1 ] && infra_exit
CMP=""
if grep -q "bag-family" $R/logs/$S/rest_rule.txt 2>/dev/null; then
  # flat (default) result kept aside, then the fold rule; keep the better
  rm -rf $R/out_flat/$S; mkdir -p $R/out_flat; cp -r $R/out/$S $R/out_flat/$S
  try RSS_FR_REST_BEND=auto
  [ $INFRA = 1 ] && infra_exit
  CMP=$(python3 - "$R/out_flat/$S" "$R/out/$S" <<'P'
import json, os, sys
def score(d):
    try: st = json.load(open(f"{d}/status.json"))
    except Exception: return None, {}
    l1 = None
    try: l1 = json.load(open(f"{d}/l1_patched/level1_result.json"))
    except Exception: pass
    n = sum(1 for c in (l1 or {}).get("checks", []) if c.get("pass")) if l1 else -1
    s = {"accepted": bool(st.get("accepted")), "regression": st.get("regression") or [],
         "l1_pass": n, "l1_total": len((l1 or {}).get("checks", [])) if l1 else None, "stable": (l1 or {}).get("stable")}
    return (s["accepted"], not s["regression"], n, bool(s["stable"])), s
kf, sf = score(sys.argv[1]); ko, so = score(sys.argv[2])
win = "flat" if ko is None or (kf is not None and kf >= ko) else "fold"
print(json.dumps({"winner": win, "flat": sf, "fold": so}))
P
)
  if echo "$CMP" | grep -q '"winner": "flat"'; then
    # restore the flat export locally and in the bucket
    rm -rf $R/out/$S; cp -r $R/out_flat/$S $R/out/$S
    gsutil -q -m rm -r $B/verify_exfix2/$S/ > /dev/null 2>&1; gsutil -q -m cp -r $R/out/$S/* $B/verify_exfix2/$S/ > /dev/null 2>&1
  fi
  python3 - "$R/out/$S" "$CMP" <<'P'
import json, sys
d, cmp = sys.argv[1], json.loads(sys.argv[2])
for f in ("status.json", "VERIFY.json"):
    try:
        r = json.load(open(f"{d}/{f}")); r["rest_bend_compare"] = cmp; json.dump(r, open(f"{d}/{f}", "w"), indent=1)
    except Exception: pass
P
  gsutil -q cp $R/out/$S/VERIFY.json $B/verify_exfix2/$S/VERIFY.json
  ok=$( [ "$(reg)" = 0 ] && echo 0 || echo 1 )
  W=$(echo "$CMP" | grep -o '"winner": "[a-z]*"' | cut -d'"' -f4); A+=("compare_winner=$W:$ok")
fi
if [ "$ok" != 0 ]; then
  if [ -n "$CMP" ]; then try RSS_SOFT_UNCAP=near RSS_FR_REST_BEND=$([ "$W" = fold ] && echo auto || echo flat) || try RSS_SOFT_PILE_MIN=2 || try RSS_SOFT_CAP=0.5 || try RSS_SOFT_UNCAP=off || try RSS_FR_REST_BEND=auto RSS_SOFT_UNCAP=off
  else try RSS_SOFT_UNCAP=near || try RSS_FR_REST_BEND=flat || try RSS_SOFT_PILE_MIN=2 || try RSS_SOFT_CAP=0.5 || try RSS_SOFT_UNCAP=off || try RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off; fi
  [ $INFRA = 1 ] && infra_exit
fi
python3 - "$R/out/$S/status.json" "${A[@]}" <<'P'
import json, sys
f = sys.argv[1]; r = json.load(open(f)); r["per_scene_attempts"] = sys.argv[2:]
acc = bool(r.get("accepted"))
lab = sys.argv[-1].rsplit(":", 1)[0] if len(sys.argv) > 2 else ""
r["per_scene_override"] = (None if lab in ("RSS_SOFT_X=default", "compare_winner=flat") else lab) if acc else None
r["per_scene_unresolved"] = not acc
json.dump(r, open(f, "w"), indent=1); print(json.dumps(r))
P
gsutil -q cp $R/out/$S/status.json $B/verify_exfix2/$S/status.json
