"""Masses of the rigid bodies in a delivered scene.usda, by plain-text parsing (no pxr on the laptop)."""
import re
from pathlib import Path

DEF = re.compile(r'^\s*def\s+\w*\s*"([^"]+)"')
MASS = re.compile(r'^\s*float physics:mass = ([0-9.eE+-]+)')

def masses(usda: Path) -> dict:
    out, stack, pending, depth = {}, [], None, 0
    for line in open(usda, errors="replace"):
        m = DEF.match(line)
        if m:
            pending = m.group(1)
        s = line.strip()
        if s == "{" or s.endswith("{"):
            if pending is not None:
                stack.append((depth, pending)); pending = None
            depth += 1
        if s == "}" or s.startswith("}"):
            depth -= 1
            while stack and stack[-1][0] >= depth:
                stack.pop()
        mm = MASS.match(line)
        if mm and stack:
            path = "/".join(n for _, n in stack)
            out[path] = float(mm.group(1))
    return out

def by_name(usda: Path) -> dict:
    """object name -> mass kg (last path element that is not a mesh/collider helper)."""
    res = {}
    for path, m in masses(usda).items():
        parts = path.split("/")
        name = parts[2] if len(parts) > 2 and parts[1] in ("Objects", "Bodies", "Mechanisms") else parts[-1]
        if len(parts) > 3 and parts[1] == "Objects":
            name = "/".join(parts[2:4]) if parts[3] not in ("geom", "collision", "visual") else parts[2]
        res.setdefault(name, m)
    return res

if __name__ == "__main__":
    import sys
    for k, v in list(by_name(Path(sys.argv[1])).items())[:40]:
        print(f"{k}: {v}")
