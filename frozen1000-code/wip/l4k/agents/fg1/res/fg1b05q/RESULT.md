# fg1b05q DONE
host rss-pool-s7 sid egoinfinity__GX011507_26a25e1d2475 mode pack pkg ba7a9595e2146e2cf39b57dfdb156787 nl1 2 env 'RSS_SOFT_UNCAP=off ' twin gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__GX011507_26a25e1d2475/twin+gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011507_26a25e1d2475/staged_twin goal gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__GX011507_26a25e1d2475/doability/goal.json cfg gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/gx_st1.json runtime 17 min
FG1DONE
md5 91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
md5 3bd43550a483a67d234833ad89064663  /home/test/rss/isaac_doab/doab_eval.py
md5 dd0878559dcbb4957dffab8bd76bec7d  /home/test/rss/isaac_doab/twin_info.py
md5 faeb6dd586f730e16e7e23afc58c0010  pipe/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe/rss_isaac_export/isaac_check.py
md5 31400aa0dfe0900e9d9093d2e295bcd8  isaac_pack.py
check ok=False tol=fail
run/l1_1/level1_result.json pass=False stable=True worst=[{'body': '/root/Objects/source_metal_37', 'm': 0.01013}, {' 3/4 fails: ['containment:{"a":"cleaning_cloth","b":"cloth_return_region"}=0.357576']
run/l1_2/level1_result.json pass=False stable=True worst=[{'body': '/root/Objects/destination_metal_23', 'm': 0.01974 3/4 fails: ['containment:{"a":"cleaning_cloth","b":"cloth_return_region"}=0.363636']
run/pack/level1/level1_result.json pass=False stable=True worst=[{'body': '/root/Objects/destination_metal_23', 'm': 0.01756 2/4 fails: ['containment:{"a":"metal_part_1","b":"pouch_1"}=0.0', 'containment:{"a":"cleaning_cloth","b":"cloth_return_region"}=0.362424']
