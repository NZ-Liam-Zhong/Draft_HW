"""respace.py IN.npz OUT.npz [gap_mm]: separate interpenetrating stock packs (bag + cord + keyholder moved together, rigidly).
Packs whose footprints overlap a lot (>40% of the smaller) are stacked: the upper pack is raised so its lowest bag point
sits `gap` above the highest bag point of the packs below it. Packs that overlap only at the edges are pushed apart in
xy (each half the way, along the line between centres, plus the gap). Nothing is removed, no shape or material changes.
"""
import sys
import numpy as np
from shapely.geometry import MultiPoint

a = dict(np.load(sys.argv[1]))
gap = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else 0.0015
packs = sorted({k.split('_bag__points')[0] for k in a if k.startswith('stock_') and k.endswith('_bag__points')})


def move(p, d):
    for suf in ('_bag__points', '_cord__points'):
        a[p + suf] = a[p + suf] + d
    q = a[p + '_keyholder__pose'].copy(); q[:3] += d; a[p + '_keyholder__pose'] = q


def hull(p, buf=0.0):
    return MultiPoint([tuple(x) for x in a[p + '_bag__points'][:, :2]]).convex_hull.buffer(buf)


def zr(p):
    z = a[p + '_bag__points'][:, 2]; return z.min(), z.max()


# 1) edge overlaps: push apart in xy (a few sweeps)
for sweep in range(30):
    moved = 0
    for i, p in enumerate(packs):
        for q in packs[i + 1:]:
            hp, hq = hull(p, gap / 2), hull(q, gap / 2)
            inter = hp.intersection(hq).area
            if inter <= 1e-7:
                continue
            frac = inter / min(hp.area, hq.area)
            (pl, ph), (ql, qh) = zr(p), zr(q)
            if frac > 0.40 or min(ph, qh) < max(pl, ql) - 1e-4 and False:
                continue  # stacked: handled below
            if abs(pl - ql) > 0.012:
                continue  # different layers: handled by stacking
            c = np.array(hq.centroid.coords[0]) - np.array(hp.centroid.coords[0])
            c /= np.linalg.norm(c) + 1e-12
            # step: enough to clear along the centre line (bisection on the step length)
            lo, hi = 0.0, 0.08
            for _ in range(25):
                m = (lo + hi) / 2
                from shapely import affinity
                if affinity.translate(hp, *(-c * m / 2)).intersects(affinity.translate(hq, *(c * m / 2))):
                    lo = m
                else:
                    hi = m
            d = np.array([c[0], c[1], 0.0]) * hi / 2
            move(p, -d); move(q, d); moved += 1
    if not moved:
        break
print('xy sweeps', sweep + 1)

# 2) stacking: bottom-up, each pack rests gap above the packs it overlaps that lie below it
order = sorted(packs, key=lambda p: (a[p + "_bag__points"][:, 2].mean(), p))
placed = []
for p in order:
    hp = hull(p)
    under = [q for q in placed if hull(q).intersection(hp).area > 1e-6]
    if under:
        top = max(zr(q)[1] for q in under)
        dz = top + gap - zr(p)[0]
        if dz > 0:
            move(p, np.array([0, 0, dz]))
    placed.append(p)

np.savez(sys.argv[2], **a)
b = dict(np.load(sys.argv[1]))
for p in packs:
    d = a[p + '_keyholder__pose'][:3] - b[p + '_keyholder__pose'][:3]
    if np.abs(d).max() > 1e-6:
        print(p, 'moved mm', np.round(d * 1000, 1), 'bag z', np.round(np.array(zr(p)), 4))
