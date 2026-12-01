import json,sys
d=json.load(open(sys.argv[1]+"/pack_result.json"))
print("ERR",d.get("error"),"cfg",d.get("cfg"),"bags",json.dumps(d.get("bags"))[:300])
for b,l in (d.get("layers") or {}).items(): print(" ",b,l.get("tent_mode"),"iuv",l.get("interior_uv"),"H",l.get("tent_height_m"),"clr",l.get("start_min_top_film_item_distance_m"),l.get("tent_clear_note",""),"n",l.get("normal"),"stretch",l.get("tent_edge_stretch_max"))
g=d.get("gate") or {}; print(" gate",g.get("pass"),g.get("film_points_inside_items"),[(c["a"],c["b"],c["value"],c.get("film_supports_item")) for c in g.get("checks",[]) if not c["pass"]])
print(" L1",json.dumps(d.get("level1"))[:400]); print(" layout",d.get("layout"), d.get("standing"))
for it,v in (d.get("items") or {}).items(): print("  ",it,json.dumps(v)[:200])
if d.get("traceback"): print(d["traceback"][-1200:])
