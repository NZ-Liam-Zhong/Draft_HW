import json,sys
a,b=[json.load(open(p)) for p in sys.argv[1:3]]
def walk(x,y,p=""):
    if isinstance(x,dict) and isinstance(y,dict):
        for k in sorted(set(x)|set(y)): 
            if k not in x or k not in y: print("KEYDIFF",p+"/"+k); continue
            walk(x[k],y[k],p+"/"+k)
    elif x!=y: print("DIFF",p[:120])
walk(a,b)
