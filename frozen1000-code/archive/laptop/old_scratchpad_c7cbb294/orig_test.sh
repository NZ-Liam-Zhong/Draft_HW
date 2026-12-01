#!/bin/bash
# Re-export with the ORIGINAL exporter (pre naming fix) to see whether the Isaac failures come from the fix.
rm -rf /ephemeral/pipe_orig; cp -r ~/rss/rss_real2sim_pipeline /ephemeral/pipe_orig
cp ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py.bak_names1111 /ephemeral/pipe_orig/rss_isaac_export/usd_export.py
for sid in egoinfinity__Video_1ad1647ab9a7 openaoe__raw_019fda08-7739-494f-8c11-1cd563507c36_seg_1__t0000; do
 (R=~/rss; REPO=$R/robosimstudio; PIPE=/ephemeral/pipe_orig; PY=$REPO/.venv/bin/python; ISAAC=$R/isaac/bin/python
  out=/ephemeral/origtest/$sid; rm -rf $out; mkdir -p $out
  export OMNI_KIT_ACCEPT_EULA=YES PYTHONPATH=$PIPE:$REPO TMPDIR=/ephemeral/tmp; cd $REPO
  timeout 1500 $PY -m rss_isaac_export /ephemeral/reexport/$sid/twin --out $out/isaac --settle 100 > $out/export.log 2>&1
  timeout 900 $ISAAC $PIPE/rss_isaac_export/isaac_check.py $out/isaac --gpu 0 > $out/check.log 2>&1
  python3 -c "import json;d=json.load(open('$out/isaac/isaac_check.json'));print('ORIG', '$sid'[:40], d.get('ok'), d.get('tolerance'))") &
done; wait
