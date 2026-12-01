# fg1b02s DONE
host rss-pool-s1 sid egoinfinity__77a9ce61eed145f58b82feb627697e8c mode l1 pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 2 env 'RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_77a9 goal gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__77a9ce61eed145f58b82feb627697e8c/doability/goal.json cfg - runtime 27 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/source_band_00/seg_007', 'm': 0.00572} 6/12 fails: ['containment:{"a":"source_band_00","b":"bag_empty_1"}=0.333333', 'containment:{"a":"source_band_01","b":"bag_empty_1"}=0.583333', 'containment:{"a":"source_band_02","b":"bag_empty_1"}=0.166667', 'containment:{"a":"source_band_03","b":"bag_empty_2"}=0.416667', 'containment:{"a":"source_band_04","b":"bag_empty_2"}=0.583333', 'containment:{"a":"source_band_05","b":"bag_empty_2"}=0.333333']
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/initial_band_2/seg_014', 'm': 0.0064}, 6/12 fails: ['containment:{"a":"source_band_00","b":"bag_empty_1"}=0.75', 'containment:{"a":"source_band_01","b":"bag_empty_1"}=0.583333', 'containment:{"a":"source_band_02","b":"bag_empty_1"}=0.25', 'containment:{"a":"source_band_03","b":"bag_empty_2"}=0.5', 'containment:{"a":"source_band_04","b":"bag_empty_2"}=0.666667', 'containment:{"a":"source_band_05","b":"bag_empty_2"}=0.333333']
