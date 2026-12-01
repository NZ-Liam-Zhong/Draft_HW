# fg1b02l DONE
host rss-fix-l4 sid egoinfinity__77a9ce61eed145f58b82feb627697e8c mode l1 pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 2 env 'RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_77a9 goal gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__77a9ce61eed145f58b82feb627697e8c/b02g5_gf/goal.json cfg - runtime 13 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/packed_4_band_0/seg_004', 'm': 0.01973 11/12 fails: ['containment:{"a":"source_band_05","b":"bag_empty_2"}=0.75']
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/source_band_04/seg_002', 'm': 0.00574} 11/12 fails: ['containment:{"a":"source_band_05","b":"bag_empty_2"}=0.833333']
