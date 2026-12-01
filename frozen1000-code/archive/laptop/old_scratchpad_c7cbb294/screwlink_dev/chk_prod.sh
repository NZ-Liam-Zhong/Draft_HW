#!/bin/bash
# chk_prod.sh <export_dir> <gpu> : the PRODUCTION isaac_check.py on an export (copy)
R=~/rss; export CUDA_VISIBLE_DEVICES=$2 OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TMPDIR=$HOME/tmp
timeout 900 $R/isaac/bin/python $R/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $1 --gpu 0 > $1.isaac_check.log 2>&1
python3 -c "import json,sys;j=json.load(open(sys.argv[1]));print(j[\"ok\"],j[\"tolerance\"],j[\"mechanisms_ok\"],[(m[\"name\"],m[\"ok\"],m.get(\"rest_relative_motion_m\"),m.get(\"rest_relative_rotation_rad\")) for m in j[\"mechanisms\"]])" $1/isaac_check.json
