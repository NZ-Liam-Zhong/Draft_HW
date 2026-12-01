# fg1b02g7 DONE
host rss-pool-s10 sid egoinfinity__77a9ce61eed145f58b82feb627697e8c mode pack pkg f350957d5ba0746ad07c2b5f2461b1f8 nl1 2 env 'RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_77a9 goal gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__77a9ce61eed145f58b82feb627697e8c/doability/goal.json cfg gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/77a9_g7.json runtime 10 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 d60145c75361e3f2f56bf30e5f1744b2  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/initial_band_1/seg_007', 'm': 0.00258} 10/12 fails: ['containment:{"a":"source_band_03","b":"bag_empty_2"}=0.833333', 'containment:{"a":"source_band_04","b":"bag_empty_2"}=0.5']
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/initial_band_3/seg_005', 'm': 0.00394} 11/12 fails: ['containment:{"a":"source_band_04","b":"bag_empty_2"}=0.75']
run/pack/level1/level1_result.json pass=False stable=True worst=[{'body': '/root/Rods/source_band_05/seg_003', 'm': 0.00445} 10/12 fails: ['containment:{"a":"source_band_03","b":"bag_empty_2"}=0.833333', 'containment:{"a":"source_band_04","b":"bag_empty_2"}=0.583333']
