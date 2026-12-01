#!/usr/bin/env python3
"""cosm_class.py diff.json -> 'cosmetic <summary>' or 'physics <summary>'.
Cosmetic = no prim added/removed and every added/removed/changed attribute is a pure descriptor (documentation/provenance
strings, e.g. the f7e band descriptor tag). Anything else (joint friction effort, selfCollision, apiSchemas, xformOps, points,
masses, materials, rss:crease ...) is physics-relevant -> full re-export + gates. Unknown names count as physics (strict).
Robot-arm joint friction only (prims under /Robots/: jointFriction -> friction effort, ~0.01 N m on drive-controlled arm joints;
coordinator 23:07Z example "joint friction on scenes with no wheels") is reported as 'cosmetic robot_arm_joint_friction_only' (deferred batch)."""
import json, re, sys
d = json.load(open(sys.argv[1]))
COSMETIC = re.compile(r'^(doc|documentation|comment|rss:(descriptor|band_descriptor|band:descriptor|note|notes|source|provenance|exporter|exporter_version|version|doc)\b.*)$')
names = {}
for k in ("added", "removed", "changed_attrs"):
    for n, c in d.get(k, {}).items(): names[n] = names.get(n, 0) + c
ROBOT_FRIC = re.compile(r'^Robots\|(physxJoint:jointFriction|physxJointAxis:\w+:(static|dynamic)FrictionEffort|apiSchemas)$')
robot = sorted(n for n in names if ROBOT_FRIC.match(n))
phys = sorted(n for n in names if not COSMETIC.match(n) and not ROBOT_FRIC.match(n))
summ = ",".join(f"{n}:{names[n]}" for n in (phys or sorted(names))[:6]) or "identical"
if d.get("prims_added") or d.get("prims_removed"):
    print(f"physics prims+{d.get('prims_added')}/-{d.get('prims_removed')} {summ}")
elif phys:
    print(f"physics {summ}")
elif robot:
    print(f"cosmetic robot_arm_joint_friction_only {summ}")
else:
    print(f"cosmetic {summ}")
