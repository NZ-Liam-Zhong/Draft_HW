"""shared usda helpers (from release_usdapatch.py): PRIM_RE, prim_of_lines, hunks."""
import re, subprocess
PRIM_RE = re.compile(r'^\s*(def|over|class)\s+(?:\w+\s+)?"([^"]+)"')
API_RE = re.compile(r'^(\s*prepend apiSchemas = )\[(.*)\]\s*$')
def prim_of_lines(lines):
    """prim path per line; metadata lines between a def line and its body '{' belong to that prim; dict blocks ('x = {') are not prims."""
    out, stack, pending, md = [], [], None, 0
    path = lambda: '/' + '/'.join([x for x in stack if x != '#'] + ([pending] if pending else []))
    for ln in lines:
        m = PRIM_RE.match(ln); s = ln.strip()
        if m: pending = m.group(2); out.append(path()); continue
        if s == '{' and pending is not None and md == 0: stack.append(pending); pending = None; out.append(path()); continue
        if s.endswith('{'):
            stack.append('#'); md += 1 if pending else 0; out.append(path()); continue
        if s.startswith('}'):
            out.append(path())
            if stack and stack.pop() == '#' and pending: md -= 1
            continue
        out.append(path())
    return out
def hunks(a_path, b_path):
    """(i1, i2, j1, j2) 0-based half-open ranges from `diff` (fast on 100k-line files)."""
    r = subprocess.run(['diff', a_path, b_path], capture_output=True, text=True)
    if r.returncode not in (0, 1): raise SystemExit('diff failed')
    out = []
    for m in re.finditer(r'(?m)^(\d+)(?:,(\d+))?([acd])(\d+)(?:,(\d+))?$', r.stdout):
        a1, a2, op, b1, b2 = int(m[1]), int(m[2] or m[1]), m[3], int(m[4]), int(m[5] or m[4])
        if op == 'a': out.append((a1, a1, b1 - 1, b2))
        elif op == 'd': out.append((a1 - 1, a2, b1, b1))
        else: out.append((a1 - 1, a2, b1 - 1, b2))
    return out
