export OMNI_KIT_ACCEPT_EULA=YES
S=scenes/box; P=~/rss/isaac/bin/python
$P stage_f/level2/level2.py --bundle $S/isaac --twin $S/twin --routine palm_push.py --doab-dir /home/test/rss/isaac_doab --out runs/ff_push > runs_ff_push.log 2>&1
$P stage_f/level2/level2.py --bundle $S/isaac --twin $S/twin --routine stage_f/level2/routine_box.py --doab-dir /home/test/rss/isaac_doab --out runs/ff_box > runs_ff_box.log 2>&1
