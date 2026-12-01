python3 run_suite.py --toolkit ~/rss/isaac_doab_relD --record --jobs 4 --only hist_EM1-0405_start,buttons_019fe9be_start,softsnap_019fea0b_start > record_relD.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relD --jobs 6 --upload > compare_relD.log 2>&1
