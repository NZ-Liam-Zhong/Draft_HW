import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
for path in sys.argv[2:]:
    p = st.GetPrimAtPath(path)
    print(path, p.GetTypeName(), list(p.GetAppliedSchemas()))
    for a in p.GetAttributes():
        print("  ", a.GetName(), a.Get())
