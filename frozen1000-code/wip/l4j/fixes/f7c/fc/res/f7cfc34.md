# f7cfc34 DONE
host rss-pool-s10 sid egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d pkg f76cdd4eab7418fcaeb9a8ee97c7452f nl1 3 env 'RSS_SOFT_X=default RSS_FR_REST_BEND=flat' twin film_src runtime 10 min
FCDONE
md5 a4b32b189f2df8fd26c02cdefa4a7552  /home/test/rss/isaac_doab/level1.py
md5 3bed247a9cfa9fa229cb3dabf63f5300  pipe_new/rss_isaac_export/usd_export.py
md5 e6f40d997d797059b3d5fb28ac2b6f80  pipe_old/rss_isaac_export/usd_export.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_new/rss_isaac_export/isaac_check.py
md5 a81883cec4e9edc6fe880e631e8eff37  pipe_old/rss_isaac_export/isaac_check.py
old: check ok=True tol=strict drift=7.820404811296359e-05 over=0 | L1 9/9 9/9 9/9 | {} unsup {}
new: check ok=True tol=strict drift=1.0808715223933664e-05 over=0 | L1 9/9 8/9 9/9 | {'cloth_superdex_rest_shape': 11, 'cloth_superdex_iterations': 11, 'cloth_superdex_shell_material': 11} unsup {}
  new fails: ['containment:backing_card/plastic_bag']
