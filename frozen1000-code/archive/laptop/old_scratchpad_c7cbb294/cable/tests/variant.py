"""variant.py <src twin> <dst twin> <python line...>: copy a twin and insert lines right before `scene=rss.Scene(`."""
import re, shutil, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns("run"))
p = dst / "scene.py"
lines = p.read_text().splitlines()
i = next(k for k, l in enumerate(lines) if re.match(r"\s*scene\s*=\s*rss\.Scene\(", l))
ins = ["from dataclasses import replace as _cable_replace"] + sys.argv[3:]
p.write_text("\n".join(lines[:i] + ins + lines[i:]) + "\n")
print("variant", dst, ins)
