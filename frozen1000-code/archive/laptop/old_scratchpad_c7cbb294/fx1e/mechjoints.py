"""Extract every joint under /root/Mechanisms from a scene.usda (text): {path: {body0, body1, lp0, lr0, lp1, lr1, en}}."""
import re, sys, json
def extract(path):
    s = open(path, errors='replace').read()
    i = s.find('def Scope "Mechanisms"')
    if i < 0: return {}
    s = s[i:]
    out = {}; stack = []; cur = None; depth = 0; pending = None
    for line in s.splitlines():
        m = re.match(r'\s*def (\w+) "([^"]+)"', line)
        if m:
            pending = (m.group(1), m.group(2))
        o, c = line.count('{'), line.count('}')
        if pending and line.strip() == '{':
            depth += o - c
            stack.append((pending[1], depth))
            if 'Joint' in pending[0]: cur = '/'.join(n for n, _ in stack[1:]); out[cur] = {}
            pending = None
            continue
        depth += o - c
        while stack and stack[-1][1] > depth:
            n, _ = stack.pop()
            cur = None
        if not stack and depth <= 0 and out: break
        if cur is None: continue
        for k, pat in (('body0', r'physics:body0 = <([^>]*)>'), ('body1', r'physics:body1 = <([^>]*)>'),
                       ('lp0', r'physics:localPos0 = \(([^)]*)\)'), ('lr0', r'physics:localRot0 = \(([^)]*)\)'),
                       ('lp1', r'physics:localPos1 = \(([^)]*)\)'), ('lr1', r'physics:localRot1 = \(([^)]*)\)'),
                       ('en', r'physics:jointEnabled = (\d)')):
            mm = re.search(pat, line)
            if mm:
                v = mm.group(1)
                out[cur][k] = [float(x) for x in v.split(',')] if k[0] == 'l' else v
    return out
if __name__ == '__main__':
    res = {}
    for a in sys.argv[2:]:
        sid, p = a.split('=', 1)
        try: res[sid] = extract(p)
        except Exception as e: res[sid] = {'error': str(e)}
    json.dump(res, open(sys.argv[1], 'w'), indent=0)
