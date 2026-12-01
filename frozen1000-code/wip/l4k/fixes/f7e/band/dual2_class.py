# f7e: classify dual2 new-vs-old usda diffs: IDENTICAL / DESCRIPTOR_ONLY (only 'string mechanism =' lines) / PHYSICS
import difflib, os, sys
root = sys.argv[1] if len(sys.argv) > 1 else 'dual2'
for sid in sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d))):
    o, n = (os.path.join(root, sid, v, 'scene.usda') for v in ('old', 'new'))
    if not (os.path.exists(o) and os.path.exists(n)): print(sid, 'INCOMPLETE'); continue
    a, b = open(o).read().splitlines(), open(n).read().splitlines()
    if a == b: print(sid, 'IDENTICAL'); continue
    ch = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    phys = [l for l in ch if 'string mechanism =' not in l]
    print(sid, 'DESCRIPTOR_ONLY' if not phys else 'PHYSICS', 'changed=%d physics=%d' % (len(ch), len(phys)))
