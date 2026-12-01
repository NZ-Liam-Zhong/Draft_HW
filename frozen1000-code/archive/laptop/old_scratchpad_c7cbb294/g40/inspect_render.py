import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
print([p.GetPath().pathString for p in st.GetPseudoRoot().GetChildren()])
r = st.GetPrimAtPath("/Render")
if r:
    for p in Usd.PrimRange(r):
        if len(p.GetPath().pathString.split("/")) <= 5: print(p.GetPath(), p.GetTypeName())
print([l.identifier[-80:] for l in st.GetLayerStack()])
