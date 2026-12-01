#!/bin/bash
D=/home/rss/rss/dev/cable/deliver; s=openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1
rm -rf $D/seat4f6; mkdir -p $D/seat4f6; rsync -a --exclude run $D/$s/twin/ $D/seat4f6/twin/
cd /home/rss/rss/robosimstudio
export CUDA_VISIBLE_DEVICES=2 OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 ROBOSIMSTUDIO_RENDERER=tiled TMPDIR=$HOME/tmp PYTHONPATH=/home/rss/rss/robosimstudio
timeout 1200 .venv/bin/python $D/seat_test.py $D/seat4f6/twin > $D/seat4f6.log 2>&1; echo "exit $?" >> $D/seat4f6.log
