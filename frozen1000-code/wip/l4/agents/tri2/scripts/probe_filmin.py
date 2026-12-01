# probe_filmin.py <level1 args>: level1 with a print of every film point _film_inside_item counts (solid collider + depth, or enclosed)
import sys, numpy as np
sys.path.insert(0, '/home/test/rss/isaac_doab')
import level1, doab_eval
from doab_eval import qmat, FILM_PEN_M
orig = doab_eval.Scene._film_inside_item
seen = set()
def probe(self, a, film):
    n = orig(self, a, film)
    if n and (a, n) not in seen:
        seen.add((a, n))
        fr = self.body_of(a) or self.prim_of(a); fp, fq = self.pose(fr); R = qmat(fq)
        convex = self._collider_convex(a)
        obbs = self._collider_obbs(a)
        print('PROBE item', a, 'n', n, 'frame', fr, 'colliders', len(convex), flush=True)
        for k, (lo, hi, p, q) in enumerate(obbs):
            print('PROBE  obb', k, 'lo', np.round(lo, 4), 'hi', np.round(hi, 4), 'p_local', np.round((p - fp) @ R, 4), flush=True)
        for i, x in enumerate(np.asarray(film, float)):
            best = None
            for k, (A, b, p, q) in enumerate(convex):
                v = float(np.max(A @ ((x - p) @ qmat(q)) + b))
                if best is None or v < best[0]: best = (v, k)
            if orig(self, a, film[i:i + 1]):
                print('PROBE  counted pt', i, 'nearest collider', best[1], 'signed_mm', round(1e3 * best[0], 2), 'local', np.round((x - fp) @ R, 4), flush=True)
    return n
doab_eval.Scene._film_inside_item = probe
sys.exit(level1.main(sys.argv[1:]))
