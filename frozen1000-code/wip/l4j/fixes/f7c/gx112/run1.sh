#!/bin/bash
# run1.sh VAR : level1 goal A on v/VAR/isaac with tri4's twin and live graders carried in the job
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
V=$1; G=${2:-A}; O=/home/test/rss/fixes/f7c/gx112/res/${V}_$G; mkdir -p $O; export TMPDIR=$O/tmp; mkdir -p $TMPDIR
timeout 2700 ~/rss/isaac/bin/python /home/test/rss/fixes/f7c/gx112/in/l1_gx1112/tk_live/level1.py --bundle /home/test/rss/fixes/f7c/gx112/v/$V/isaac --twin /home/test/rss/fixes/f7c/gx112/in/l1_gx1112/scene/twin --goal /home/test/rss/fixes/f7c/gx112/in/l1_gx1112/goals/$G/goal.json --out $O > $O/run.log 2>&1; echo "rc=$?" >> $O/run.log
python3 -c "import json;r=json.load(open('$O/level1_result.json'));print('$V', r['pass'], r['stable'], [b['jointPath'] for b in r.get('joint_breaks') or []], [(c['check']['args'],c['value']) for c in r['checks'] if not c['pass']])"
