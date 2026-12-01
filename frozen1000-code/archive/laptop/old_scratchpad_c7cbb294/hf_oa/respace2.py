"""respace2.py BASE.npz OUT.npz: give every stock pack real contact clearance (hand fix 2026-11-06).

SuperDex rests a bag 1 mm off a collider and its PE film has a 1.2 mm contact radius, but the delivered initial state has
every bag bottom 0.9 mm INSIDE its support (tray floor / bench), the keyholder 1.4 mm over the bag's bottom film, and
stacked / neighbouring packs interpenetrating, so the export settle blows the packs apart. Here each pack (bag, cord,
keyholder) is moved rigidly -- no shape, material or count change:
  1. bag bottom SUP_GAP over its support; keyholder + cord a further IN_GAP up inside the bag;
  2. same-layer neighbours whose footprints overlap are pushed apart in xy (GAP clearance);
  3. stacks rebuilt bottom-up, each pack GAP over the packs below it;
  4. the draped label strip is lifted where a pack now lies under it; a backing paper under a pack is slid out.
"""
import sys
import numpy as np
from shapely import affinity
from shapely.geometry import MultiPoint, Point

SUP_GAP, IN_GAP, GAP = 0.0015, 0.0010, 0.003
TRAY_Z, BENCH_Z = 0.771, 0.750
a = dict(np.load(sys.argv[1]))
b0 = {k: v.copy() for k, v in a.items()}
packs = sorted({k.split('_bag__points')[0] for k in a if k.startswith('stock_') and k.endswith('_bag__points')})


def move(p, d, inner=0.0):
    d = np.asarray(d, float)
    a[p + '_bag__points'] = a[p + '_bag__points'] + d
    di = d + [0, 0, inner]
    a[p + '_cord__points'] = a[p + '_cord__points'] + di
    q = a[p + '_keyholder__pose'].copy(); q[:3] += di; a[p + '_keyholder__pose'] = q


def hull(p, buf=0.0):
    return MultiPoint([tuple(x) for x in a[p + '_bag__points'][:, :2]]).convex_hull.buffer(buf)


def zr(p):
    z = a[p + '_bag__points'][:, 2]; return z.min(), z.max()


def in_tray(p):
    return a[p + '_bag__points'][:, 1].mean() > 0.27 and a[p + '_bag__points'][:, 0].mean() < 0.86


# 0) flatten the over-tall pillows (25-27 mm of film over a 15.6 mm holder) to 80 %: rest shape = this shape
SQUASH = 0.80
for p in packs:
    q = a[p + '_keyholder__pose']
    if abs(q[3]) > 0.02 or abs(q[4]) > 0.02:
        continue  # tilted, leaning packs keep their shape
    B = a[p + '_bag__points'].copy(); zb = B[:, 2].min(); B[:, 2] = zb + (B[:, 2] - zb) * SQUASH; a[p + '_bag__points'] = B

# 1) support + inner clearance
for p in packs:
    sup = TRAY_Z if in_tray(p) else BENCH_Z
    move(p, [0, 0, max(0.0, sup + SUP_GAP - zr(p)[0])], inner=IN_GAP)

# 2) same-layer edge overlaps: push apart in xy
for sweep in range(40):
    moved = 0
    for i, p in enumerate(packs):
        for q in packs[i + 1:]:
            hp, hq = hull(p, GAP / 2), hull(q, GAP / 2)
            inter = hp.intersection(hq).area
            if inter <= 1e-8 or inter / min(hp.area, hq.area) > 0.40 or abs(zr(p)[0] - zr(q)[0]) > 0.012:
                continue
            c = np.array(hq.centroid.coords[0]) - np.array(hp.centroid.coords[0]); c /= np.linalg.norm(c) + 1e-12
            lo, hi = 0.0, 0.10
            for _ in range(25):
                m = (lo + hi) / 2
                if affinity.translate(hp, *(-c * m / 2)).intersects(affinity.translate(hq, *(c * m / 2))):
                    lo = m
                else:
                    hi = m
            d = np.array([c[0], c[1], 0.0]) * hi / 2
            move(p, -d); move(q, d); moved += 1
    if not moved:
        break
print('xy sweeps', sweep + 1)

# 3) stacks, bottom-up by mean height
placed = []
for p in sorted(packs, key=lambda p: (a[p + '_bag__points'][:, 2].mean(), p)):
    hp = hull(p, GAP / 2)
    under = [q for q in placed if hull(q, GAP / 2).intersection(hp).area > 1e-8]
    if under:
        dz = max(zr(q)[1] for q in under) + GAP - zr(p)[0]
        if dz > 0:
            move(p, [0, 0, dz])
    placed.append(p)

# 4) draped label strip and loose backing papers
H = {p: hull(p) for p in packs}
L = a['label_strip__points']
for j, pt in enumerate(L):
    tops = [zr(p)[1] for p in packs if H[p].contains(Point(pt[0], pt[1]))]
    if tops and pt[2] < max(tops) + GAP:
        L[j, 2] = max(tops) + GAP
# smooth tent instead of steps: lift_j = max_k(need_k - SLOPE * |xy_j - xy_k|)
L0 = b0['label_strip__points']; need = L[:, 2] - L0[:, 2]
SLOPE = 0.8
dxy = np.linalg.norm(L0[:, None, :2] - L0[None, :, :2], axis=2)
lift = np.clip((need[None, :] - SLOPE * dxy).max(1), 0, None)
L = L0.copy(); L[:, 2] += lift
a['label_strip__points'] = L
LOOSE = ('backing_paper_0', 'backing_paper_1', 'backing_paper_2', 'pe_bag', 'label', 'white_pad')
RIG = {'keyholder': (0.0416, 0.0241), 'pink_timer': (0.045, 0.038)}  # half extents (approx, axis aligned is enough)


def obstacles(skip):
    out = [H[p] for p in packs]
    out += [MultiPoint([tuple(x) for x in a[o + '__points'][:, :2]]).convex_hull for o in LOOSE if o != skip]
    for r, (hx, hy) in RIG.items():
        x, y = a[r + '__pose'][:2]; out.append(MultiPoint([(x - hx, y - hy), (x + hx, y + hy), (x - hx, y + hy), (x + hx, y - hy)]).convex_hull)
    return out


for o in ('backing_paper_0', 'backing_paper_1', 'backing_paper_2'):
    P = a[o + '__points']
    hp = MultiPoint([tuple(x) for x in P[:, :2]]).convex_hull.buffer(GAP)
    if not any(hp.intersects(H[p]) for p in packs):
        continue
    obs = obstacles(o)
    best = None
    for r in np.arange(0.005, 0.20, 0.005):          # smallest slide that clears everything, on the bench
        for ang in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            dx, dy = r * np.cos(ang), r * np.sin(ang)
            h2 = affinity.translate(hp, dx, dy)
            xs, ys = h2.bounds[0::2], h2.bounds[1::2]
            if xs[0] < 0.20 or xs[1] > 0.94 or ys[0] < -0.66 or ys[1] > 0.66:
                continue
            if not any(h2.intersects(q) for q in obs):
                best = (dx, dy); break
        if best:
            break
    if best is None:
        print(o, 'NO FREE SPOT'); continue
    a[o + '__points'] = P + [best[0], best[1], 0]

np.savez(sys.argv[2], **a)
for k in sorted(a):
    d = np.abs(a[k] - b0[k]).max()
    if d > 1e-7 and k.endswith(('_bag__points',)) or (d > 1e-7 and not k.startswith('stock_')):
        x = a[k] - b0[k]
        print(k, 'moved mm', np.round(x.mean(0) * 1000 if x.ndim > 1 else x[:3] * 1000, 1), 'max', round(d * 1000, 1))
