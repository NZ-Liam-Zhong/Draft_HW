# colscan.py < scene.usda : per prim whose path mentions driver/screw/bit/key: collision approximation + collider child prim names
import sys, re, collections
stack, cur = [], None; out = collections.OrderedDict()
for ln in sys.stdin:
    m = re.match(r'\s*def (\w+) "([^"]+)"', ln)
    if m:
        stack.append(m.group(2)); continue
    if ln.strip() == "}" and stack:
        stack.pop(); continue
    path = "/".join(stack)
    if not re.search(r"driver|screw_\d|screw\b|bit|allen|key", path, re.I): continue
    a = re.search(r'physics:approximation = "(\w+)"', ln)
    if a:
        top = "/".join(stack[:4]); out.setdefault(top, collections.Counter())[a.group(1)] += 1
for k, v in list(out.items())[:14]: print("  ", k[-70:], dict(v))
