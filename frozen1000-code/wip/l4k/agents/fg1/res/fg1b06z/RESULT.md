# fg1b06z DONE
host rss-pool-s3 sid eval_2__0ebed0ea016d4819a9b14222c9d2e3db mode l1 pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 2 env 'FR_SETTLE=0 RSS_FR_REST_BEND=flat ' twin gs://rss-frozen1000-sync/fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/staged_twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_0ebed goal gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/b06t_gf/goal.json cfg - runtime 38 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=True tol=strict
run/l1_1/level1_result.json pass=False stable=False worst=[{'body': '/root/Objects/ring_6', 'm': 0.03313}, {'body': '/ 10/21 fails: ['containment:{"a":"ring_1","b":"bag_1"}=0.0', 'mechanism_state:{"a":"bag_seal_1"}=open', 'containment:{"a":"ring_2","b":"bag_2"}=0.0', 'mechanism_state:{"a":"bag_seal_2"}=open', 'containment:{"a":"ring_3","b":"bag_3"}=0.0', 'containment:{"a":"ring_4","b":"bag_4"}=0.0', 'containment:{"a":"ring_5","b":"bag_5"}=0.0', 'mechanism_state:{"a":"bag_seal_5"}=open', 'containment:{"a":"ring_6","b":"bag_6"}=0.0', 'containment:{"a":"ring_7","b":"bag_7"}=0.0', 'mechanism_state:{"a":"bag_seal_7"}=open']
run/l1_2/level1_result.json pass=False stable=False worst=[{'body': '/root/Objects/ring_3', 'm': 0.02842}, {'body': '/ 10/21 fails: ['containment:{"a":"ring_1","b":"bag_1"}=0.0', 'mechanism_state:{"a":"bag_seal_1"}=open', 'containment:{"a":"ring_2","b":"bag_2"}=0.0', 'mechanism_state:{"a":"bag_seal_2"}=open', 'containment:{"a":"ring_3","b":"bag_3"}=0.0', 'containment:{"a":"ring_4","b":"bag_4"}=0.0', 'containment:{"a":"ring_5","b":"bag_5"}=0.0', 'mechanism_state:{"a":"bag_seal_5"}=open', 'containment:{"a":"ring_6","b":"bag_6"}=0.0', 'containment:{"a":"ring_7","b":"bag_7"}=0.0', 'mechanism_state:{"a":"bag_seal_7"}=open']
