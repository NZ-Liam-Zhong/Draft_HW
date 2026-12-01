#!/bin/bash
# latch1 lane on E: the Isaac latch test on a finished retrofit's bundle, on GPU 2 (the tool sets CUDA_VISIBLE_DEVICES
# itself from --gpu, PCI order). usage: latch_test.sh <result name>
T=/home/rss/latch1; O=$T/results/$1/isaac
[ -f $O/manifest.json ] || { echo "no bundle"; exit 2; }
cd $T/tools && OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 TMPDIR=/home/rss/tmp \
  timeout 900 $T/isaac/bin/python $T/tools/isaac_latch_lane_test.py $O --gpu 2 > $T/results/$1/isaac_latch_test.log 2>&1
python3 -c "import json,sys; j=json.load(open(sys.argv[1])); print('LATCH_OK' if j.get('all_ok') else 'LATCH_FAIL: ' + '; '.join(k for k,v in j['results'].items() if not v.get('ok')))" $O/isaac_latch_test.json 2>/dev/null || echo "LATCH_FAIL: no result (see isaac_latch_test.log)"
