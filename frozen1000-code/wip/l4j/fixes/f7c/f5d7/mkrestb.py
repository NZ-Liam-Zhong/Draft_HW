import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); m = st.GetPrimAtPath("/root/Deformables/adhesive_label")
m.GetAttribute("omniphysics:restShapePoints").Set(m.GetAttribute("points").Get())
st.GetRootLayer().Export(sys.argv[2])
