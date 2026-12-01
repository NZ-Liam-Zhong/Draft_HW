import json
c=json.load(open("pack_cfg.json"))
for b in ("bag_1","bag_2"): c["topology_layers"][b]={"cells":[24,16],"lip_cells":2,"pack":False}
c["why_topology"]+="; bag_1/2: layout layers for the fold only (pack: false): the height split folded 98 / 17 vertices instead of the 34-vertex 2-row lip"
json.dump(c,open("pack_cfg.json","w"),indent=1); print("cfg ok")
