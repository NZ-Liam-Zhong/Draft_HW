import json
c=json.load(open("pack_cfg.json"))
for b in ("bag_3","bag_4","bag_5"): c["topology_layers"][b]["frame"]="z_up_layout"
c["why_topology"]+="; frame z_up_layout for bag_3..5: bag plane = world up, u = layout closed end -> mouth (the creased rest tilted the PCA plane 1-2.4 deg: bag_5 boxes read 25.5 mm tall and stacked on each other, bag_3 tent corner 2.1 mm under box_16)"
json.dump(c,open("pack_cfg.json","w"),indent=1); print("cfg ok")
