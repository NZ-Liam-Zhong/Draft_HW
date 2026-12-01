python3 run_suite.py --toolkit ~/rss/isaac_doab_relJ --record --jobs 4 --only jointscope_019fd7c0,threaded_damping_c1b3,jointdeco_019fee26,jointscope_162253 > record_relJ.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relJ --jobs 6 --upload > compare_relJ.log 2>&1
