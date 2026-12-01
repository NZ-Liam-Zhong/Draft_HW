export OMNI_KIT_ACCEPT_EULA=YES
S=scenes/box; P=~/rss/isaac/bin/python
$P stage_e/level2/level2.py --bundle $S/isaac --twin $S/twin --routine palm_push.py --doab-dir /home/test/rss/isaac_doab --out runs/palm_push > runs_palm_push.log 2>&1
$P stage_e/level2/level2.py --bundle $S/isaac --twin $S/twin --routine stage_e/level2/routine_box.py --doab-dir /home/test/rss/isaac_doab --out runs/palm_box > runs_palm_box.log 2>&1
