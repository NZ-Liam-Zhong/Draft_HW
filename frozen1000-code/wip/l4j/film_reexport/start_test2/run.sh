#!/bin/bash
# unit test of fr_apply_start.py.new (manifest pose sync): export fixer twin on current pipe, apply start, isaac_check strict
R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport; T=$R/start_test2
for pair in egoinfinity__GX011507_26a25e1d2475/20261115T144208Z egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/20261115T151409Z; do
  S=${pair%%/*}; D=$T/$S; rm -rf $D; mkdir -p $D/in
  gsutil -q -m cp -r "$B/kit_inputs/$pair/twin" "$B/kit_inputs/$pair/start" $D/in/ > $D/fetch.log 2>&1
  OV=$(awk -F'\t' -v s=$S '$1==s{print $2}' $R/tools/per_scene_overrides.tsv | tr '\n' ' ')
  ( [ -n "$OV" ] && export $OV; cd ~/rss/robosimstudio
    PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export $D/in/twin --out $D/isaac --settle 100 > $D/export.log 2>&1 )
  [ -f $D/isaac/scene.usda ] || { echo "$S export_failed" >> $T/summary.txt; continue; }
  cp -r $D/isaac $D/isaac_noapply
  timeout 900 ~/rss/isaac/bin/python $R/tools/fr_apply_start.py.new $D/isaac $D/in/start $D/in/twin > $D/apply.log 2>&1; echo "apply rc=$?" >> $D/apply.log
  timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/isaac_check.log 2>&1
  python3 - $D $S >> $T/summary.txt <<'P'
import json,sys
d,s=sys.argv[1:]; a=json.load(open(f"{d}/isaac/start_change.json")); c=json.load(open(f"{d}/isaac/isaac_check.json"))
print(s, "applied", a.get("applied"), a.get("error"), "bodies", a.get("bodies_written"), "manifest_upd", a.get("manifest_poses_updated"),
      "max_move", round(a.get("manifest_max_move_m") or 0,4), "strict_ok", c.get("strict_ok"), "ok", c.get("ok"),
      "pose_err_top", (c.get("pose_err") or c.get("start_pose_err") or "")[:3] if isinstance(c.get("pose_err") or c.get("start_pose_err"), list) else c.get("max_start_pose_err"))
P
done
echo DONE >> $T/summary.txt
