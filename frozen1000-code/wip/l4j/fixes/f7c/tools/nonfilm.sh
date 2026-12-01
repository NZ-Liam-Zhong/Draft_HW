#!/bin/bash
# fx7c: export non-film twins with old and new pipe (--settle 0) and diff the stages: byte-identical unless a SuperDex shell is present
F=~/rss/fixes/f7c; R=~/rss/film_reexport; export PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
for TW in "$@"; do S=$(basename $(dirname $TW)); O=$F/nonfilm/$S
  for V in old new; do mkdir -p $O/$V
    [ -f $O/$V/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_$V:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $TW --out $O/$V/isaac --settle 0 > $O/$V/export.log 2>&1); done
  sx=$(python3 -c "import json;d=json.load(open('$O/new/isaac/manifest.json'));print(d['counts'].get('cloth_superdex_shell_material',0), len(d.get('cloth') or {}))" 2>/dev/null)
  if cmp -s $O/old/isaac/scene.usda $O/new/isaac/scene.usda; then r=IDENTICAL; else r="DIFF $(diff $O/old/isaac/scene.usda $O/new/isaac/scene.usda | grep -c '^[<>]') lines"; fi
  echo "NONFILM $S superdex_shells/cloth=$sx scene.usda $r"
done
echo NONFILM_DONE
