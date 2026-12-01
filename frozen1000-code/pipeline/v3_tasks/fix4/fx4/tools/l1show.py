import json,sys
for s in sys.argv[1:]:
    try: d=json.load(open(f"d/{s}/l1.json"))
    except Exception as e: print(s,"no l1",e); continue
    print("###",s,"pass",d.get('pass'),"stable",d.get('stable'),"unmeas",str(d.get('unmeasurable'))[:300], "worst_motion", str(d.get('worst_motion_after_settle'))[:200])
    for c in d['checks']:
        ck=c['check']; 
        if c.get('pass'): continue
        print("  FAIL",ck.get('measure'),json.dumps(ck.get('args'))[:200],ck.get('op'),ck.get('value'),"->",c.get('value'))
        det=c.get('detail') or {}
        print("    detail:",json.dumps({k:v for k,v in det.items() if k!='passing'})[:900])
