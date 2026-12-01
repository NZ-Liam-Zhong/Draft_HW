#!/bin/bash
# rt_rerun.sh: re-run the Newton roundtrip (patched proto) on every finished NEW export -> cmp/<sid>/new_rt.json {"ok":..}
cd ~/rss/fixes/f1j/proto
for d in ~/rss/fixes/f1j/cmp/*/; do
  [ -f $d/done ] && [ ! -f $d/new_rt.json ] || continue
  PYTHONPATH=$PWD:$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio timeout 900 ~/rss/robosimstudio/.venv/bin/python -m rss_isaac_export.roundtrip $d/new/staged/isaac > $d/new_rt.log 2>&1
  python3 -c "import json,sys; j=json.load(open('$d/new/staged/isaac/roundtrip.json')); json.dump({'ok': j.get('ok')}, open('$d/new_rt.json','w'))" 2>/dev/null || echo '{"ok": null}' > $d/new_rt.json
done
