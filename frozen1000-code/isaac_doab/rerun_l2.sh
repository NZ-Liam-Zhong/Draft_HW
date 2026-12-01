export OMNI_KIT_ACCEPT_EULA=YES
cd ~/rss/robosimstudio/examples/live/twins
for s in egoinfinity__GX011152_c4f01bf90d61 egoinfinity__GX011152_box_transfer; do
  T=${s}__level2
  ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle ${s}__isaac --twin $T --routine $T/doability/routine.py --out $T/doability/level2_rerun --record --camera view34 --grippers 1 --max-force 15 > $T/doability/rerun.log 2>&1
done
