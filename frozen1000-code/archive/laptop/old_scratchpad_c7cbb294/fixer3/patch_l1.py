import sys
p=sys.argv[1]; s=open(p).read()
old="""                  if prim and prim.IsA(UsdPhysics.Joint):
                      UsdPhysics.Joint(prim).CreateJointEnabledAttr(s == state)
"""
new="""                  if prim and prim.IsA(UsdPhysics.Joint):
                      UsdPhysics.Joint(prim).CreateJointEnabledAttr(s == state)
                      # the exporter authors a screw turn joint's damping 0 while disabled (customData
                      # rss:drive_damping holds it): enabling it without that leaves the threaded gear undamped
                      dd = prim.GetCustomDataByKey("rss:drive_damping")
                      if dd is not None:
                          UsdPhysics.DriveAPI.Apply(prim, "angular").CreateDampingAttr(float(dd) if s == state else 0.0)
"""
assert s.count(old)==1; open(p,"w").write(s.replace(old,new)); print("patched")
