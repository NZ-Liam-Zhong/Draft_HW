import sys
p = sys.argv[1]; t = open(p).read()
anchor = "## What you deliver (in this folder)"
assert anchor in t and "isaac_try_c.sh" not in t
sec = """## The Isaac check, during the build

Your scene is delivered only if it also passes an independent Isaac Sim (PhysX) rest check on the exported USD.
Run that check yourself while there is still time to fix what it finds:

    ~/rss/runner/isaac_try_c.sh start    # export this folder + Isaac rest check, on the Isaac machine (1-3 min)
    ~/rss/runner/isaac_try_c.sh result   # PASS/FAIL and which bodies, soft objects or joins moved, and by how much

Run `start` once the scene builds and `./ctl check` passes (keep working while it runs), and again after your last
physics change, at least ~10 minutes before the deadline. Fix what `result` reports with the smallest change:
- a rigid body that drifts a few mm to cm usually starts slightly inside or above another one: move it by that amount;
- soft pieces that fly off or fall through usually start overlapping: in Isaac, stacked soft layers (sheets, tags,
  cloth, bag contents) need about 1 mm between them;
- a join that slips needs break_force at least 3x the weight it holds, and its parts must start at the mated pose.
If it says the service is not running, skip this check. Say in REPORT.md whether the Isaac check passed.

"""
t = t.replace(anchor, sec + anchor, 1)
open(p, "w").write(t); print("prompt patched")
