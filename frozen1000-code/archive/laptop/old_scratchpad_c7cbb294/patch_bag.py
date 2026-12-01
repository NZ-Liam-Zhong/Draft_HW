"""Copy-free patch: set rest/contact offsets of named deformable prims in a usda (in place).
usage: python patch_bag.py scene.usda rest contact name1 name2 ..."""
import re
import sys

path, rest, contact, names = sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:])
lines = open(path).read().split("\n")
cur, n = None, 0
for i, l in enumerate(lines):
    m = re.match(r"\s*def (Mesh|TetMesh|Xform|Scope|Cube|Capsule|PhysicsJoint|\w+) \"(\w+)\"", l)
    if m:
        cur = m.group(2)
    if cur in names and "physxCollision:restOffset" in l:
        lines[i] = l.split("=")[0] + "= " + rest; n += 1
    if cur in names and "physxCollision:contactOffset" in l:
        lines[i] = l.split("=")[0] + "= " + contact; n += 1
open(path, "w").write("\n".join(lines))
print("patched", n)
