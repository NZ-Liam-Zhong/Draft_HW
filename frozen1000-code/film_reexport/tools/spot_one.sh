#!/bin/bash
# spot_one.sh <sid> <prio>: spot-check of a SKIP_IDENTICAL scene (coordinator 00:35Z). Fresh export on the film pipe + L1 anyway
# (fr_one_test.sh: L1 with the scene's goal on the released bundle (l1_base) AND on the new export (l1_patched), same grader run).
# Never touches out/<sid>/ bundles. Verdict = MATCH if l1 pass and per-check results of the new export equal the released bundle's
# (and equal the recorded out/ VERIFY level1.reexport.pass when out/ is ACCEPTED); else DIFFER -> tools_dist/SKIP_DISABLED is created
# (live_one.sh then never skips) and the scene is listed for a full re-export.
# Marker out/<sid>/SPOT, log line appended to film_reexport/physhash_log/<batch>/spot/<sid>.
S=$1; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport; BATCH=${FR_BATCH:-ec82a535}
# recorded verdict = L1 result of the released reference the hash was compared with: out/ ACCEPTED bundle's l1_patched result,
# else (reference = src/isaac, the NAS release) the l1_base of this same run on that bundle
mkdir -p $R/spot/$S; rm -f $R/spot/$S/rec.json; gsutil -q stat $B/out/$S/ACCEPTED && gsutil -q cp $B/out/$S/l1_patched/level1_result.json $R/spot/$S/rec.json 2>/dev/null
REC=$R/spot/$S/rec.json
bash $T/fr_one_test.sh $S 0 > $R/logs/spot_$S.line 2>&1
V=$(python3 - $R/out/$S "$REC" <<'P'
import json, sys
d, rec = sys.argv[1], sys.argv[2]
def L(v):
    try: r = json.load(open(v if v.endswith(".json") else f"{d}/l1_{v}/level1_result.json"))
    except Exception: return None
    return {"pass": r.get("pass"), "checks": [(c.get("name") or c.get("id") or i, bool(c.get("pass"))) for i, c in enumerate(r.get("checks", []))]}
import os
src = "out_l1" if os.path.exists(rec) else "l1_base_this_run"
b, p = (L(rec) if os.path.exists(rec) else L("base")), L("patched")
if b is None or p is None: print("INFRA no_l1 recorded=%s new=%s" % (b is not None, p is not None)); sys.exit()
same = b == p
print("%s recorded(%s)_pass=%s new_pass=%s checks_new=%d/%d" % ("MATCH" if same else "DIFFER", src, b["pass"], p["pass"],
      sum(x[1] for x in p["checks"]), len(p["checks"])))
P
)
L="$V batch=$BATCH physhash=$(gsutil cat $B/cosm/$S/physhash.json 2>/dev/null | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['version'],d['new'][:16],d['identical'])" 2>/dev/null | tr ' ' :) pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) $(date -u +%FT%TZ) $(hostname)"
case "$V" in INFRA*) echo "{\"scene\": \"$S\", \"spot\": \"$V\"}"; exit 0;; esac   # no marker -> pool job reports FAILED (infra), re-postable
echo "$L" | gsutil -q cp - $B/out/$S/SPOT; echo "$S $L" | gsutil -q cp - $B/physhash_log/$BATCH/spot/$S
case "$V" in DIFFER*) echo "spot-check DIFFER $S $L" | gsutil -q cp - $B/tools_dist/SKIP_DISABLED;; esac
echo "{\"scene\": \"$S\", \"spot\": \"${V%% *}\"}"
