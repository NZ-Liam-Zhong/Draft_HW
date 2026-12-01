#!/bin/bash
# publish_fixfilm.sh <sid> <fixes_staged dir of the fixer goal> : copy an ACCEPTED verify_test/<sid>/ FIX+FILM bundle into out/<sid>/
# (release route reads only out/<sid>/; coordinator 23:44Z/00:04Z). Old out/ -> out_prev/<sid>/. VERIFY gets fr_l1_goal (path+md5 of the
# fixer's goal_used.json), l1_with_fixer_goal (the L1 of that goal on THIS bundle = VERIFY level1, both runs used FR_L1_GOAL),
# bundle_scene_usda_md5. ACCEPTED = "ACCEPTED <UTC> ..." like the other films.
S=$1; FD=$2; B=gs://rss-frozen1000-sync/film_reexport; FS=gs://rss-frozen1000-sync/fixes_staged; V=$B/verify_test/$S; W=/tmp/pubff_$S
gsutil -q stat $V/ACCEPTED || { echo "no ACCEPTED in verify_test for $S"; exit 1; }
rm -rf $W; mkdir -p $W; gsutil -q cp $V/VERIFY.json $W/VERIFY.json; gsutil -q cp $V/isaac/scene.usda $W/scene.usda
GM=$(gsutil cat $FS/$FD/goal_used.json 2>/dev/null | md5sum | cut -c1-32); UM=$(md5sum < $W/scene.usda | cut -c1-32)
python3 - $W/VERIFY.json "$FD" "$GM" "$UM" <<'P'
import json, sys, datetime
f, fd, gm, um = sys.argv[1:5]; d = json.load(open(f))
d["fr_l1_goal"] = {"path": f"gs://rss-frozen1000-sync/fixes_staged/{fd}/goal_used.json", "md5": gm}
d["l1_with_fixer_goal"] = {"goal_md5": gm, "bundle_scene_usda_md5": um, "result": d.get("level1"), "note": "L1 base+patched both ran this goal (FR_L1_GOAL)"}
d["bundle_scene_usda_md5"] = um; d["fix_plus_film_of"] = fd
d["published_to_out_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(d, open(f, "w"), indent=1)
P
if gsutil -q stat $B/out/$S/VERIFY.json; then gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ >/dev/null 2>&1; fi
gsutil -q -m rm -r $B/out/$S/ 2>/dev/null
gsutil -q -m cp -r "$V/isaac" "$V/l1_base" "$V/l1_patched" "$V/status.json" $B/out/$S/ && gsutil -q cp $W/VERIFY.json $B/out/$S/VERIFY.json || { echo "copy failed"; exit 1; }
P=$(md5sum ~/rss/film_reexport/pipe/rss_isaac_export/usd_export.py | cut -c1-8)
echo "ACCEPTED $(date -u +%FT%TZ) FIX+FILM from fixes_staged/$FD, film pipe $P (shared $(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8)), scene.usda $UM" | gsutil -q cp - $B/out/$S/ACCEPTED
echo "ACCEPTED FIX+FILM (fixes_staged/$FD) scene_usda=$UM goal_md5=$GM pipe=$P $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/LIVE
echo "$S published: usda $UM goal $GM"
