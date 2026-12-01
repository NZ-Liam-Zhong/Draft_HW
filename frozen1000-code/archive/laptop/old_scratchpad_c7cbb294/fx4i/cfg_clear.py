import json
c=json.load(open("pack_cfg.json"))
c["clear_m_bags"]={"bag_2":0.0027}
c["why_clear_bags"]="fixer4i: bag_2 tent clearance 2.7 mm (need 2.2): at 3.2 mm its tent top came 1.75 mm under box_09 of the bag stacked on it (bag_3 boxes 1.6 mm lower with the level layout frame); start shape only"
json.dump(c,open("pack_cfg.json","w"),indent=1); print("cfg ok")
