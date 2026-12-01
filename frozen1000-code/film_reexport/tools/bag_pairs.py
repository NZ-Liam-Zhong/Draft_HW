"""item:bag pairs of a scene: task.json success checks whose 'b' (container) is a surface deformable of the export
and whose 'a' is not one (a rigid item that goes into / onto film). Usage: python3 bag_pairs.py <twin> <manifest>"""
import json, sys
task = json.load(open(sys.argv[1] + "/task.json")); man = json.load(open(sys.argv[2]))
soft = {k.rsplit("/", 1)[-1] for k in (man.get("cloth") or {})}
def is_soft(n):
    return n in soft or any(s.startswith(n + "_") or s.rsplit("_", 1)[0] == n for s in soft)
pairs = []
for c in (task.get("success") or {}).get("checks") or []:
    a = (c.get("args") or {}).get("a"); b = (c.get("args") or {}).get("b")
    if isinstance(a, str) and isinstance(b, str) and is_soft(b) and not is_soft(a) and f"{a}:{b}" not in pairs:
        pairs.append(f"{a}:{b}")
print(",".join(pairs))
