#!/bin/bash
# export_only.sh <sid>: cheap cosmetic pre-check (coordinator 23:07Z). Export-only on the current film pipe (no rest/L1),
# then usd_physdiff vs the released reference: out/<sid>/isaac/scene.usda if out/ is ACCEPTED, else src/<sid>/isaac/scene.usda (NAS release).
# Writes cosm/<sid>/{diff.json,ref.txt,export.log,physhash.json}. Per-scene overrides (tools/per_scene_overrides.tsv) applied like fr_one.sh.
S=$1; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport; C=$R/cosm/$S; rm -rf $C; mkdir -p $C
SRC=$R/src/$S; [ -f $SRC/twin/scene.py ] || { mkdir -p $SRC; gsutil -q -m cp -r "$B/src/$S/*" $SRC/ > $C/fetch.log 2>&1; }
[ -f $SRC/twin/scene.py ] || { echo "{\"scene\":\"$S\",\"nosrc\":true}"; exit 3; }
OV=$(awk -F'\t' -v s=$S '$1==s{print $2}' $R/tools/per_scene_overrides.tsv | tr '\n' ' '); [ -n "$OV" ] && export $OV
if gsutil -q stat $B/out/$S/ACCEPTED; then gsutil -q cp $B/out/$S/isaac/scene.usda $C/ref.usda; echo "out/ ACCEPTED" > $C/ref.txt
elif [ -f $SRC/isaac/scene.usda ]; then cp $SRC/isaac/scene.usda $C/ref.usda; echo "src/isaac (NAS release)" > $C/ref.txt
else echo "{\"scene\":\"$S\",\"noref\":true}"; exit 4; fi
cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m ${FR_EXPORT_MOD:-rss_isaac_export} $SRC/twin --out $C/isaac --settle ${FR_SETTLE:-100} ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $C/export.log 2>&1
[ -f $C/isaac/scene.usda ] || { echo "{\"scene\":\"$S\",\"export_failed\":true}"; exit 5; }
python3 $R/tools/usd_physdiff.py $C/ref.usda $C/isaac/scene.usda > $C/diff.json
# physics-diff skip (coordinator 00:34Z/00:35Z): conservative physhash_v1 of the released reference vs this export
python3 $R/tools/physhash.py $C/ref.usda > $C/ph_ref.json; python3 $R/tools/physhash.py $C/isaac/scene.usda > $C/ph_new.json
python3 - $C <<'P'
import json, sys
c = sys.argv[1]; r, n = json.load(open(f"{c}/ph_ref.json")), json.load(open(f"{c}/ph_new.json"))
json.dump({"version": n["version"], "ref": r["hash"], "new": n["hash"], "identical": r["hash"] == n["hash"] and r["version"] == n["version"],
           "ref_src": open(f"{c}/ref.txt").read().strip()}, open(f"{c}/physhash.json", "w"), indent=1)
P
rm -f $C/ref.usda; echo "{\"scene\":\"$S\",\"done\":true}"
