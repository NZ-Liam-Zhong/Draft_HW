#!/bin/bash
# repeatability: live twice more on the 2 non-MPM scenes with big live/fix drift differences
cd ~/rss/fixes/f7e/mrep; export OMNI_KIT_ACCEPT_EULA=YES
for s in openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_3__t0000 egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3; do mkdir -p $s/twin/run 2>/dev/null
 for v in live2 live3; do PYTHONPATH=$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline STEPS=120 timeout 3600 nice ~/rss/robosimstudio/.venv/bin/python ~/rss/fixes/f7e/tray/mpm_cmp_probe.py $s/twin/scene.py $PWD/$s/$v.json > $s/$v.log 2>&1; echo "$s $v rc=$?"; done; done
echo REPDONE
