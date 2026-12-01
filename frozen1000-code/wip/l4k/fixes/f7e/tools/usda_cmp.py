"""fixer 7e: structural compare of two scene.usda: numbers masked -> structural line diff count; numeric lines that
differ only in values -> max abs / rel deviation. usage: usda_cmp.py A B"""
import re, sys, difflib
NUM = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")
a, b = open(sys.argv[1]).read().splitlines(), open(sys.argv[2]).read().splitlines()
ma, mb = [NUM.sub("N", x) for x in a], [NUM.sub("N", x) for x in b]
sm = difflib.SequenceMatcher(None, ma, mb, autojunk=False)
struct, mabs, mrel, nnum = [], 0.0, 0.0, 0
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op != "equal":
        struct += [("-", x) for x in a[i1:i2]] + [("+", x) for x in b[j1:j2]]
for i, j in ((i, j) for blk in sm.get_matching_blocks() for i, j in zip(range(blk.a, blk.a + blk.size), range(blk.b, blk.b + blk.size))):
    if a[i] != b[j]:
        nnum += 1
        for x, y in zip(NUM.findall(a[i]), NUM.findall(b[j])):
            x, y = float(x), float(y)
            d = abs(x - y); mabs = max(mabs, d); mrel = max(mrel, d / max(abs(x), abs(y), 1e-3))
print(f"structural_lines={len(struct)} numeric_lines={nnum} max_abs={mabs:.3g} max_rel={mrel:.3g}")
for s, x in struct[:int(sys.argv[3]) if len(sys.argv) > 3 else 0]:
    print(s, x.strip()[:150])
