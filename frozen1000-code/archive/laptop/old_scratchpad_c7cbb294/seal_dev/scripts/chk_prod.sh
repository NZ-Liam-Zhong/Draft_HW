#!/bin/bash
# chk_prod.sh <export_dir> <gpu> : the shared (production) isaac_check on <export_dir> in place (use on copies only)
o=$1; g=$2; rm -f $o/isaac_check.json
export CUDA_VISIBLE_DEVICES=$g OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TMPDIR=$HOME/tmp
timeout 900 ~/rss/isaac/bin/python /autodl-fs/data/rss/shared/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $o --gpu 0 > $o.check.log 2>&1
echo "exit $?"
