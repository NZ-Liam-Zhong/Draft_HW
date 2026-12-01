import json,sys
T=sys.argv[1]
try:
  r=json.load(open(T+"/level1/level1_result.json"))
  ks=[k for k in r if k not in("checks","goal_applied")]; print("L1",{k:r[k] for k in ks if k in("pass","stable","finite","joint_breaks","error","verdict")})
  for i,c in enumerate(r["checks"]): print(" ",i,c["check"]["measure"],c["check"]["args"].get("a"),c.get("value"),c.get("pass"),str(c.get("unmeasurable") or (c.get("detail") or {}).get("unmeasurable") or "")[:200])
except Exception as e: print("L1 ERR",e)
try:
  s=json.load(open(T+"/start/measure_start.json")); print("START",{k:s[k] for k in s if k in("stable","finite","start_agreement","agree","disagree","joint_breaks")})
  for c in s.get("checks",[]): 
    if c.get("agrees") is False or c.get("agree") is False: print("  DISAGREE",json.dumps(c)[:300])
except Exception as e: print("START ERR",e)
