python3 run_suite.py --toolkit ~/rss/isaac_doab_relA --record --jobs 3 --only upright_019fef18,switch_83e3e570_goal,switch_83e3e570_start,fill_GX011574,dustpan_fe5f0e5e,zextent_GX011139 > record_relA.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relA --jobs 4 --upload > compare_relA.log 2>&1
