import sys
from pxr import Usd
st=Usd.Stage.Open(sys.argv[1])
for path in sys.argv[2:]:
    p=st.GetPrimAtPath(path)
    print("==",path,p.GetTypeName(),p.GetAppliedSchemas())
    for a in p.GetAttributes():
        v=a.Get()
        try: n=len(v); vs=f"len={n}"
        except Exception: vs=str(v)[:80]
        print("  ",a.GetName(),vs)
    for c in p.GetChildren(): print("  child",c.GetName(),c.GetTypeName(),c.GetAppliedSchemas())
    for r in p.GetRelationships(): print("  rel",r.GetName(),r.GetTargets())
