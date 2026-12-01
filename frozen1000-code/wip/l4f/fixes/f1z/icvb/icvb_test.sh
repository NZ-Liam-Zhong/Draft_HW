#!/bin/bash
# fixer 1zb: isaac_check volume_bind_pose test. old vs new isaac_check on shipped (old) bundles.
set -u
D=$HOME/rss/fixes/f1z/icvb; cd $D
export OMNI_KIT_ACCEPT_EULA=YES
PY=$HOME/rss/isaac/bin/python
for sid in openaoe__raw_019feaef-465f-42ff-8b1b-371448bbfca0_seg_6 egoinfinity__GX011187_3a3f68cfc2e6; do
  mkdir -p $sid
  [ -d $sid/src ] || { mkdir -p $sid/src && gsutil -q -m cp -r gs://rss-frozen1000-sync/to_gcp/doability/$sid/isaac $sid/src/; }
  for v in old new; do
    rm -rf $sid/$v; cp -r $sid/src/isaac $sid/$v; rm -f $sid/$v/isaac_check.json
    (cd $HOME/rss/robosimstudio && timeout 900 $PY $D/isaac_check.$v.py $D/$sid/$v --gpu 0 > $D/$sid/$v.log 2>&1)
    echo "$sid $v rc=$?" >> $D/summary.txt
  done
done
echo DONE >> $D/summary.txt
