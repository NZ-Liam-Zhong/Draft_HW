#!/bin/bash
# D: one rendering process at a time (one record per process), GPU with least memory used
cd /home/rss/cloth
while read -r name dir rec; do
  [ -z "$name" ] && continue
  g=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | sort -t, -k2 -n | head -1 | cut -d, -f1)
  echo "$name $dir $rec" > out/one_$name.txt
  OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 2400 ~/rss/isaac/bin/python render_record.py out/one_$name.txt --out shots --gpu $g > out/render_$name.log 2>&1
  echo "$name gpu $g exit $?" >> out/render_all.log
done < "$1"
echo ALLDONE >> out/render_all.log
