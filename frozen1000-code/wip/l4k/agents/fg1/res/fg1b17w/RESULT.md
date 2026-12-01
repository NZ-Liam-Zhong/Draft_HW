# fg1b17w DONE
host rss-fix-l4i sid egoinfinity__0953fb97671041ea9812240ea6561265 mode pack pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 3 env 'RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__0953fb97671041ea9812240ea6561265/twin goal gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__0953fb97671041ea9812240ea6561265/fg1a/goal.json cfg gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/0953_b4g.json runtime 4 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=False stable=True worst=[{'body': '/root/Mechanisms/zip_seal_4/top_0', 'm': 0.00311} 16/18 fails: ['containment:{"a":"ring_box","b":"bag_1"}=0.0', 'containment:{"a":"ring_08","b":"bag_4"}=0.0']
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Mechanisms/zip_seal_4/bottom_2', 'm': 0.002 16/18 fails: ['containment:{"a":"ring_box","b":"bag_1"}=0.0', 'containment:{"a":"ring_08","b":"bag_4"}=0.0']
run/l1_3/level1_result.json pass=False stable=True worst=[{'body': '/root/Mechanisms/zip_seal_4/bottom_2', 'm': 0.002 16/18 fails: ['containment:{"a":"ring_box","b":"bag_1"}=0.0', 'containment:{"a":"ring_08","b":"bag_4"}=0.0']
run/pack/level1/level1_result.json pass=False stable=True worst=[{'body': '/root/Objects/ring_09', 'm': 0.00212}, {'body': ' 15/18 fails: ['containment:{"a":"ring_box","b":"bag_1"}=0.0', 'containment:{"a":"ring_07","b":"bag_4"}=0.0', 'containment:{"a":"ring_08","b":"bag_4"}=0.0']
