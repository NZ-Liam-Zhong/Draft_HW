"""fx7c: compare two exported scene.usda files ignoring float noise (rel 1e-4 / abs 1e-6): prints the real differences by
attribute name. usage: python3 usd_cmp.py OLD NEW"""
import re, sys, difflib
from collections import Counter
NUM = re.compile(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?")
a, b = open(sys.argv[1]).read().splitlines(), open(sys.argv[2]).read().splitlines()
real = Counter(); noise = 0; struct = []
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal": continue
    if op == "replace" and i2 - i1 == j2 - j1:
        for x, y in zip(a[i1:i2], b[j1:j2]):
            if NUM.sub("#", x) == NUM.sub("#", y):
                nx, ny = [float(v) for v in NUM.findall(x)], [float(v) for v in NUM.findall(y)]
                if all(abs(p - q) <= max(1e-6, 1e-4 * max(abs(p), abs(q))) for p, q in zip(nx, ny)):
                    noise += 1; continue
            key = re.sub(r"\s*=.*", "", y.strip())[:90]
            real[key] += 1
    else:
        struct.append((op, a[i1:i2][:3], b[j1:j2][:3]))
print("NOISE_LINES", noise, "REAL", dict(real), "STRUCT", len(struct), [(s[0], [l.strip()[:80] for l in s[2]]) for s in struct[:6]])
