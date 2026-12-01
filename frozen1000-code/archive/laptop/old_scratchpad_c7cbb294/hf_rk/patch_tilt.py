import sys
p = sys.argv[1]; ke = sys.argv[2]; kd = sys.argv[3]; s = open(p).read()
old = "    joints=(rss.JointSpec(name='tilt',q=0,damping=10,friction=30,target_ke=0,target_kd=0),)))"
new = ("    # The frame is held level by its pivot lock (pivot_lock_housing, workshop_props) while hides are clipped on: a\n"
       "    # holding drive at q=0 stands in for the lock. Friction alone (30 N m) let the loaded panel tip over in Isaac.\n"
       f"    joints=(rss.JointSpec(name='tilt',q=0,damping=10,friction=30,target_ke={ke},target_kd={kd}),)))")
assert s.count(old) == 1; s = s.replace(old, new); open(p, "w").write(s)
