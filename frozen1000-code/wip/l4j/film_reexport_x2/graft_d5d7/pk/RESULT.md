DONE PACK_NOGOAL graft_d5d7_local host=rss-fix-l4j
pack rc=0
ISAAC_PACK {"error": null, "t_total_s": 690.4, "gate": false, "level1": null}
gate {"pass": false, "finite": true, "film_points_inside_items": {}, "checks": [{"a": "red_device", "b": "packing_bag", "value": 0.0, "pass": false, "film_points_inside_item": 0, "film_supports_item": false, "pocket": null}, {"a": "spring_cord", "b": "packing_bag", "value": 0.0, "pass": false, "film_points_inside_item": null, "film_supports_item": null, "pocket": null}]}
layers {"packing_bag": {"n_points": 246, "top": 116, "bottom": 96, "seam_or_other": 34, "eps_m": 0.0002, "normal": [0.002, -0.0017, 1.0], "interior_uv": [-0.0541, 0.0605, -0.0369, 0.0369], "contact_offset": 0.0012000000569969416, "rest_offset": 9.999999747378752e-05, "clear_m": 0.0035, "rest_to_start_dz_m": 0.00054, "tent_mode": "lifted", "tent_plateau_uv": [-0.0571, 0.0635, -0.0315, 0.0315], "tent_height_m": 0.0255, "items_to_seam_min_m": 0.001, "tent_edge_stretch_max_unrelaxed": 2.567, "tent_edge_stretch_max": 2.46, "tent_edge_stretch_p95": 1.032, "start_min_top_film_item_distance_m": [0.00309, "red_device"], "start_min_all_film_item_distance_m": [0.0012, "spring_cord"], "tent_clear_ok": true}}
items {"spring_cord": {"bag": "packing_bag", "carried_by": "red_device", "shift_along_normal_m": 0.00669}, "red_device": {"bag": "packing_bag", "shift_along_normal_m": 0.00669, "rests_on": "bottom film", "footprint_uv": [-0.0557, 0.0569, -0.0236, 0.0314], "inside_bag_interior": false, "height_m": 0.0209, "bodies": 2}}
l1_1 ERR [Errno 2] No such file or directory: 'level1_1/level1_result.json'
l1_2 ERR [Errno 2] No such file or directory: 'level1_2/level1_result.json'
f4912395d44ffc96ecfb5bb594ab2510  /home/test/rss/isaac_doab/doab_eval.py
91b54a6fee8bdfa8ede47834b358d3d6  /home/test/rss/isaac_doab/level1.py
a8e6366fcb20b662835b331232284c8b  /home/test/rss/isaac_doab/newton_level1.py
d60145c75361e3f2f56bf30e5f1744b2  isaac_pack.py
