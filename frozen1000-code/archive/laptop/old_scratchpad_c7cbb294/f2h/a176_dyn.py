"""a176_dyn.py SCENE_USDA : green_towel (/World/asset_0006) kinematic -> dynamic rigid (fixer2h). The task's failure condition
'the robot knocks green_towel off table' and retained clause 'green_towel remains on table' require a towel that can be moved;
the binding says dynamic=true (source physics type cloth). Kinematic, it could not be knocked off, and PhysX pose readback of the
kinematic root body was corrupt (x or z read 0), which displaced every towel-frame region."""
import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); p = st.GetPrimAtPath("/World/asset_0006")
p.GetAttribute("physics:kinematicEnabled").Set(False)
p.SetCustomDataByKey("fixer2h", "kinematic -> dynamic rigid (task: towel can be knocked off the table; binding dynamic=true)")
st.GetRootLayer().Save(); print("towel kinematic:", p.GetAttribute("physics:kinematicEnabled").Get())
