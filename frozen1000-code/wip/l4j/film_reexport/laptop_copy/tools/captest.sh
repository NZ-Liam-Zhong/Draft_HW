#!/bin/bash
# captest.sh <sid>: isaac rest check of the staged (uncapped) export vs cap 0.5 / 0.2 / near-film-only variants
S=$1; R=~/rss/film_reexport; O=$R/out/$S; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for V in 0.5 0.2 near; do D=$R/captest/$S/$V
  if [ $V = near ]; then ~/rss/isaac/bin/python.real ~/rss/filmtest/patch_eval/mkcap.py $O 0.05 $D 0.02 | tail -1
  else ~/rss/isaac/bin/python.real ~/rss/filmtest/patch_eval/mkcap.py $O $V $D | tail -1; fi
  timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D --gpu 0 > $D.check.log 2>&1
  python3 -c "import json;r=json.load(open('$D/isaac_check.json'));print('$V', 'ok', r['ok'], 'over_tol', r['n_bodies_over_rest_tol'], 'max_drift_mm', round(1000*r['max_rest_drift_m'],2), [ (x['body'].rsplit('/',1)[-1], x['drift_m']) for x in r['worst_drift'][:3]])"
done
