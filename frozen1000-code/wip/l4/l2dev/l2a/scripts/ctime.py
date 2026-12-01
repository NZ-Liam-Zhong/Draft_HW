# usage: ctime.py level2_log.json T  -> gripper commands around time T
import json,sys
d=json.load(open(sys.argv[1])); T=float(sys.argv[2]); last=[]
for c in d.get("commands") or []:
    if c["t"]<=T: last.append(c)
for c in last[-6:]+[c for c in d["commands"] if T<c["t"]<T+3][:4]:
    print(c["t"],c.get("issue") or c.get("cmd"),[round(x,4) for x in (c.get("pos") or c.get("tcp") or [])],c.get("speed"),c.get("width"))
