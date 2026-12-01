# f7cfc13 DONE
host rss-pool-s12 sid egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 1 env 'RSS_FR_REST_BEND=auto' twin film_src runtime 41 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=0.0051612653369549726 over=0 | L1 11/13 | {} unsup {}
  old fails: ['containment:hair_tie_card_1/clear_bag_1', 'containment:hair_tie_card_2/clear_bag_2']
new: check ok=True tol=strict drift=0.005129165754529015 over=0 | L1 9/13b2 | {'cloth_superdex_rest_shape': 90, 'cloth_superdex_iterations': 90, 'cloth_superdex_shell_material': 90} unsup {}
  new fails: ['mechanism_state:bag_seal_1', 'containment:hair_tie_card_1/clear_bag_1', 'mechanism_state:bag_seal_2', 'containment:hair_tie_card_2/clear_bag_2']
