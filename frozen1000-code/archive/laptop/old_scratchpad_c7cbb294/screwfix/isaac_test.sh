#!/bin/bash
# isaac_test.sh <twin dir> <out>: export with the PATCHED library+exporter and run the Isaac rest check (C, as rss)
TW=$1; OUT=$2; D=/home/rss/dev/screwfix; rm -rf $OUT; mkdir -p $TW/run
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 TMPDIR=/home/rss/tmp CUDA_VISIBLE_DEVICES=0
export ROBOSIMSTUDIO_ASSETS=/opt/rss/r2/robosimstudio/assets PYTHONPATH=$D/code:$D/rsspkg; cd /home/rss/tmp
timeout 1500 /opt/rss/r2/robosimstudio/.venv/bin/python -m rss_isaac_export $TW --out $OUT --settle 100 --cloth-render subdiv --cloth-render-levels 1 > $OUT.log 2>&1; echo "export exit $?"
timeout 900 /root/autodl-tmp/isaac/bin/python $D/code/rss_isaac_export/isaac_check.py $OUT --gpu 0 >> $OUT.log 2>&1; echo "isaac exit $?"
python3 -c "
import json;c=json.load(open('$OUT/isaac_check.json'));m=json.load(open('$OUT/manifest.json'))
print('ISAAC', 'PASS' if c.get('ok') else 'FAIL', c.get('tolerance'), '| screw_host_filtered:', (m.get('counts') or {}).get('screw_host_filtered'))
[print('  mech', x.get('name'), x.get('ok'), (x.get('errors') or [''])[0][:100]) for x in c.get('mechanisms') or [] if x.get('ok') is False]
[print('  rigid', r['body'].split('/')[-1], round(r['drift_m']*1000,1),'mm') for r in (c.get('rest_failures') or [])[:4]]"
