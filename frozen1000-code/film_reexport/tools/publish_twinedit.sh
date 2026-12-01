#!/bin/bash
# publish_twinedit.sh <sid> <note>: copy an ACCEPTED verify_test/<sid>/ bundle exported from a film-agent twin edit
# (B/test_twins/<sid>/twin = film src twin + sourced material/seal edit, pkg6 film-material deploy 05:20Z) into out/<sid>/.
# Old out/ -> out_prev/<sid>/. VERIFY gets twin_edit {note, src scene md5, edited scene md5}, bundle_scene_usda_md5.
S=$1; NOTE=$2; B=gs://rss-frozen1000-sync/film_reexport; V=$B/verify_test/$S; W=/tmp/pubte_$S
gsutil -q stat $V/ACCEPTED || { echo "no ACCEPTED in verify_test for $S"; exit 1; }
# guard (07:18Z): never replace a fixer kit / FIX+FILM publish (goal may be paired) unless PUB_FORCE=1
if [ -z "$PUB_FORCE" ] && gsutil cat $B/out/$S/ACCEPTED $B/out/$S/LIVE 2>/dev/null | grep -qE 'kit |FIX\+FILM'; then
  echo "$(date -u +%TZ) REFUSED $S: out/ holds a kit/FIX+FILM publish (paired goal?) -> kept in verify_test; REQUEST first"; exit 3; fi
rm -rf $W; mkdir -p $W; gsutil -q cp $V/VERIFY.json $W/VERIFY.json; gsutil -q cp $V/isaac/scene.usda $W/scene.usda
# release format (05:33Z): unified DIFF.patch twin/<file> -> staged_twin/<file>
mkdir -p $W/twin $W/staged_twin; gsutil -q -m cp -r $B/src/$S/twin/'*' $W/twin/; gsutil -q -m cp -r $B/test_twins/$S/twin/'*' $W/staged_twin/
(cd $W && diff -ruN twin staged_twin > DIFF.patch); [ -s $W/DIFF.patch ] || { echo "empty DIFF.patch for $S"; exit 1; }
UM=$(md5sum < $W/scene.usda | cut -c1-32); SM=$(gsutil cat $B/src/$S/twin/scene.py | md5sum | cut -c1-32); EM=$(gsutil cat $B/test_twins/$S/twin/scene.py | md5sum | cut -c1-32)
python3 -I - $W/VERIFY.json "$NOTE" "$SM" "$EM" "$UM" "$PUB_FSD" <<'P'
import json, sys, datetime
f, note, sm, em, um, fsd = sys.argv[1:7]; d = json.load(open(f))
if fsd: d["base_fixes_staged_dir"] = fsd; d["paired_goal_staging"] = "gs://rss-frozen1000-sync/fixes_staged/"+fsd+"/ (goal_used.json run as L1 on this bundle)"
d["twin_edit"] = {"note": note, "base_src_scene_md5": sm, "edited_twin": "gs://rss-frozen1000-sync/film_reexport/test_twins/"+d.get("scene","")+"/twin", "edited_scene_md5": em}
d["bundle_scene_usda_md5"] = um
d["twin_edit"]["diff_patch"] = "DIFF.patch (diff -ruN twin staged_twin)"
d["published_to_out_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(d, open(f, "w"), indent=1)
P
if gsutil -q stat $B/out/$S/VERIFY.json; then gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ >/dev/null 2>&1; fi
gsutil -q -m rm -r $B/out/$S/ 2>/dev/null
gsutil -q -m cp -r "$V/isaac" "$V/l1_base" "$V/l1_patched" "$V/status.json" $B/out/$S/ && gsutil -q cp $W/VERIFY.json $B/out/$S/VERIFY.json && gsutil -q cp $W/DIFF.patch $B/out/$S/DIFF.patch || { echo "copy failed"; exit 1; }
P=$(md5sum ~/rss/film_reexport/pipe/rss_isaac_export/usd_export.py | cut -c1-8)
echo "ACCEPTED $(date -u +%FT%TZ) pkg6 film material + twin edit ($NOTE), film pipe $P (shared $(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8)), scene.usda $UM" | gsutil -q cp - $B/out/$S/ACCEPTED
echo "ACCEPTED pkg6 twin_edit ($NOTE) scene_usda=$UM pipe=$P $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/LIVE
echo "$S published: usda $UM"
