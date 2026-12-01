import json,sys
for f in sys.argv[1:]:
  try: d=json.load(open(f))
  except Exception as e: print(f,'ERR',e); continue
  g=d.get('gate') or {}
  bad=[(c['a'],c['b'],c['value'],c.get('film_points_inside_item'),c.get('film_supports_item')) for c in g.get('checks',[]) if not c['pass']]
  r=d.get('release_settle') or {}
  print(f.split('/')[0],'pass',g.get('pass'),'pen',g.get('film_points_inside_items'),'bad',bad,'| settled',r.get('settled'),'drift_max',r.get('item_drift_max_m'),'| tent',{b:(v.get('tent_mode'),v.get('tent_clear_ok'),v.get('start_min_all_film_item_distance_m')) for b,v in (d.get('layers') or {}).items()})
