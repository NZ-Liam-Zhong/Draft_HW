#!/bin/bash
# cal_list.sh <toolkit> <out root> <scene>...: pull twin+isaac from the bucket and measure_start each (serially)
TK=$1; OUT=$2; shift 2
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for s in "$@"; do
  d=$OUT/$s; rm -rf $d; mkdir -p $d
  gcloud storage rsync -r gs://rss-frozen1000-sync/to_gcp/doability/$s/twin $d/twin -q -x "^run/|^doability/" >/dev/null 2>&1
  gcloud storage rsync -r gs://rss-frozen1000-sync/to_gcp/doability/$s/isaac $d/isaac -q >/dev/null 2>&1
  rm -f $d/twin/twin_info.json
  timeout 900 ~/rss/isaac/bin/python $TK/measure_start.py --bundle $d/isaac --twin $d/twin --out $d/doab > $d/ms.log 2>&1
  echo "$s $?" >> $OUT/finished.txt
done
echo ALLDONE >> $OUT/finished.txt
