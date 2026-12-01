#!/bin/bash
# e_conv.sh SCENE... : pull an eval package from to_gcp/e_triage, convert it with convert_eval (r4, fixer 1's tool, read-only),
# run measure_start on the conversion. Output ~/rss/fixes2/E/<scene>/{shipped,staged/doab,after/start}. (fixer2)
for s in "$@"; do
  D=~/rss/fixes2/E/$s; mkdir -p $D/shipped
  gsutil -q -m rsync -r gs://rss-frozen1000-sync/to_gcp/e_triage/$s $D/shipped || { echo "$s PULL_FAIL" >> ~/rss/fixes2/E/conv.log; continue; }
  rm -rf $D/staged; cp -r $D/shipped $D/staged; mkdir -p $D/staged/doab
  ( cd ~/rss/fixes && ~/rss/isaac/bin/python.real -c "import sys; sys.argv=['x']; import convert_eval as c; c.main('$D/staged', '$D/staged/doab')" ) > $D/convert.log 2>&1
  n=$(python3 -c "import json;print(len(json.load(open('$D/staged/doab/task_rss.json'))['success']['checks']))" 2>/dev/null)
  if [ -z "$n" ]; then echo "$s CONVERT_FAIL $(tail -1 $D/convert.log | cut -c1-150)" >> ~/rss/fixes2/E/conv.log; continue; fi
  OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $D/staged --task $D/staged/doab/task_rss.json --info $D/staged/doab/doab_info.json --out $D/after/start > $D/start.log 2>&1
  r=$(python3 -c "
import json;r=json.load(open('$D/after/start/measure_start.json'));print('stable',r.get('stable'),'finite',r.get('finite'),'pass_at_start',sum(1 for c in r['checks'] if c.get('pass')),'/',len(r['checks']),'unmeas',len(r.get('unmeasurable') or []))" 2>/dev/null)
  echo "$s CONVERTED checks=$n $r" >> ~/rss/fixes2/E/conv.log
done
