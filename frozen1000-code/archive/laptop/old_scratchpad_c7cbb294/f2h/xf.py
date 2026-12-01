import sys
from pxr import Usd
st=Usd.Stage.Open(sys.argv[1]); p=st.GetPrimAtPath(sys.argv[2])
for a in p.GetAttributes():
    if a.GetName().startswith("xformOp") or a.GetName().startswith("physics"):
        print(a.GetName(), "default", a.Get(), "samples", a.GetTimeSamples()[:5], [ (s.layer.identifier.split('/')[-1], str(s.path)) for s in a.GetPropertyStack()])
print("stage time", st.GetStartTimeCode(), st.GetEndTimeCode())
print([ (s.layer.identifier.split('/')[-1]) for s in p.GetPrimStack()])
