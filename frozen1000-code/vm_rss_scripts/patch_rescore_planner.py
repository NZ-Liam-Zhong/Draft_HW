"""Make rescore_loose.py also count planner runs (~/rss/doab_level2plan/<sid>__g<K>/level2op_plan*/level2_result.json),
restricted to their target group K like level2op runs. Idempotent."""
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
if "doab_level2plan" in s:
    print(p, "already patched"); sys.exit(0)
old = '''    for d in sorted(LIVE.glob(f"{sid}__level2*")):
        if d.name.endswith(".old") or ".old_" in d.name:
            continue
        m = re.search(r"__level2op_g(\\d+)$", d.name)
        allowed = set(strict[int(m.group(1))]) if m and int(m.group(1)) < len(strict) else (set() if m else None)
        for f in d.glob("doability/**/level2_result.json"):'''
new = '''    # live twins (full-task L2 / L2a / level2op) plus deterministic-planner runs (doab_level2plan/<sid>__g<K>),
    # which are single-operation runs too: only group K's checks count from them
    dirs = [(d, "doability/**/level2_result.json") for d in sorted(LIVE.glob(f"{sid}__level2*"))]
    dirs += [(d, "level2op_plan*/level2_result.json") for d in sorted((RSS / "doab_level2plan").glob(f"{sid}__g*"))]
    for d, pat in dirs:
        if d.name.endswith(".old") or ".old_" in d.name:
            continue
        m = re.search(r"__level2op_g(\\d+)$", d.name) or re.search(r"__g(\\d+)$", d.name)
        allowed = set(strict[int(m.group(1))]) if m and int(m.group(1)) < len(strict) else (set() if m else None)
        for f in d.glob(pat):'''
if old not in s:
    sys.exit(f"{p}: passes() loop not in the expected form; not patched")
s = s.replace(old, new)
s = s.replace('''                run = str(f.relative_to(LIVE))''', '''                run = str(f.relative_to(LIVE)) if f.is_relative_to(LIVE) else str(f.relative_to(RSS))''')
p.write_text(s)
print(p, "patched")
