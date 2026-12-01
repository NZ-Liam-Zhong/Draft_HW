# fg1b11e DONE
host rss-pool-s11 sid egoinfinity__6899141aafdd41e298a1194e814aa69e mode l1 pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 2 env 'RSS_SOFT_UNCAP=off RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__6899141aafdd41e298a1194e814aa69e/twin goal gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__6899141aafdd41e298a1194e814aa69e/doability/goal.json cfg - runtime 28 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=True stable=True worst=[{'body': '/root/Mechanisms/initial_seal/bottom_2', 'm': 0.0 22/22 fails: []
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Mechanisms/initial_seal/bottom_2', 'm': 0.0 21/22 fails: ['containment:{"a":"case_3","b":"bag_3"}=0.0']
