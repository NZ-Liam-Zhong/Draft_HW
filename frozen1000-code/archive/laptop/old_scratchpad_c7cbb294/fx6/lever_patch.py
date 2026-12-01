import sys
f=sys.argv[1]; s=open(f).read()
old='''            ang += float(prm.get("on_rad", 0.0))
            on_r, off_r = float(prm["on_rad"]), float(prm["off_rad"])'''
new='''            on_r, off_r = float(prm["on_rad"]), float(prm["off_rad"])
            # rel_pose is the device->lever pose AS BUILT, i.e. at the INITIAL state's stop (robosimstudio
            # specs/mechanism.py switch(): the lever is built where it stands in its initial state): 83e3e570 is
            # built "on" (on_rad), GX011566's orbital lever "off" (off_rad) -- fixer6 2026-11-14
            ang += on_r if str(d.get("initial_state", "on")) == "on" else off_r'''
assert s.count(old)==1; open(f,"w").write(s.replace(old,new)); print("patched")
