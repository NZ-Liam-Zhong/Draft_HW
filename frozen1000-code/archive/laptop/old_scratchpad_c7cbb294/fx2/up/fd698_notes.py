import json, sys
p = sys.argv[1]; t = json.load(open(p)); n = t["notes"]
old = "The screw is a free rigid body with visible thread ridges, without a helical joint or a magnetic attachment; no thread torque or magnetic pickup force is simulated."
if old in n:
    t["notes"] = n.replace(old, "The screw is a rigid body with visible thread ridges, threaded into the frame by the rss.screw tiny_screw_joint; the driver's magnetic tip is the re-forming snap screwdriver_magnet (screw clings coaxially on the tip within 3 mm, released past 0.2 N).")
    print("notes updated")
else:
    print("old sentence not found")
json.dump(t, open(p, "w"), indent=2)
