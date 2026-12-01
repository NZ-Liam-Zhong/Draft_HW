export OMNI_KIT_ACCEPT_EULA=YES
S=scenes/box
P=~/rss/isaac/bin/python
$P level2/level2.py --bundle $S/isaac --twin $S/twin --routine level2/routine_box.py --out runs/final_box --record > runs_final_box.log 2>&1
$P level2/level2.py --bundle $S/isaac --twin $S/twin --routine level2/two_grippers.py --grippers 2 --out runs/final_two --record --max-seconds 20 > runs_final_two.log 2>&1
