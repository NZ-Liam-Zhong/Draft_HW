#!/bin/bash
# backfill_l1staging.sh SID FSD : copy out/<sid>/l1_patched/level1_result.json + goal md5s from out VERIFY into fixes_staged/<FSD>/results/after/level1/
# only if out/<sid>/VERIFY.json is a kit publish with base_fixes_staged_dir == FSD and the L1 result passed.
B=gs://rss-frozen1000-sync/film_reexport; FS=gs://rss-frozen1000-sync/fixes_staged; S=$1; F=$2; T=$(mktemp -d)
gsutil -q cp $B/out/$S/VERIFY.json $T/V.json && gsutil -q cp $B/out/$S/l1_patched/level1_result.json $T/r.json || { echo "$S: missing out files"; exit 1; }
python3 - $T/V.json $T/r.json "$S" "$F" "$B/out/$S/" "$(md5sum < $T/r.json | cut -c1-32)" $T/g.json <<'PY' || exit 1
import json,sys
v=json.load(open(sys.argv[1])); r=json.load(open(sys.argv[2])); s,f,out,rm,gp=sys.argv[3:8]
if v.get("base_fixes_staged_dir")!=f: print(s,"base mismatch",v.get("base_fixes_staged_dir")); sys.exit(1)
if r.get("pass") is not True or r.get("stable") is not True: print(s,"L1 not pass/stable"); sys.exit(1)
rel=(v.get("level1") or {}).get("release") or {}
json.dump({"scene":s,"bundle_scene_usda_md5":rel.get("bundle_scene_usda_md5") or v.get("scene_usda_md5"),"goal_md5":rel.get("goal_md5") or (v.get("fr_l1_goal") or {}).get("md5"),
 "goal_files_md5":rel.get("goal_files_md5"),"run_utc":rel.get("run_utc"),"level1_result_md5":rm,"film_bundle":out,"backfilled_by":"film agent l4j (kit v5 backfill)"},open(gp,"w"),indent=1)
PY
LA=$FS/$F/results/after/level1
if gsutil -q stat $LA/level1_result.json; then gsutil -q cp $LA/level1_result.json $T/old.json; cmp -s $T/old.json $T/r.json && { echo "$S: already same"; exit 0; }; gsutil -q cp $T/old.json $LA/level1_result.json.prev_backfill_1515; fi
gsutil -q cp $T/r.json $LA/level1_result.json && gsutil -q cp $T/g.json $LA/goal_files_md5.json && echo "$S -> $F: backfilled"
