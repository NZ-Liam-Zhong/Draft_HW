cd ~/rss/film_reexport_x/ab84/D
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600
timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/bundle --twin ~/rss/film_reexport/src/egoinfinity__84d6a129f48e4aea8a256564a738e8db/twin --goal ~/rss/film_reexport_x/ab84/goal_up3/goal_snap.json --out $PWD/l1 > l1.log 2>&1; echo "rc=$?" > rc.txt
