# patch_topo.py FILE : add cfg-gated "topology_layers" (fixer4i, fb51a9f7) to the bag packer
import sys
p = sys.argv[1]; s = open(p).read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f"anchor count {c} != {n}: {old[:80]!r}")
    s = s.replace(old, new)

HELPER = '''def tri_edges(fvi, fvc):'''
rep(HELPER, '''def topo_layers(bag, fvi, fvc, npts):
    """fixer4i (fb51a9f7, approved as goal-construction tooling 2026-11-13): the two film layers from the bag's own
    vertex layout (robosimstudio_materials.bag.bag_mesh: the top grid [nx+1+lip, ny+1] is made first, sewn nodes
    (x=0, y=0, y=width) once with it, then the bottom grid's own nodes), not from heights (a creased rest shape
    puts parts of the top film below the mid-plane). The layout is accepted only if bag_mesh's triangles from it are
    exactly the USD mesh's faces. Returns (top_film, bottom_film, sewn, top_grid, bottom_grid), film sets without
    the sewn nodes."""
    tc = (cfg.get("topology_layers") or {})[bag]
    nx, ny = (int(c) for c in tc["cells"]); lc = int(tc["lip_cells"])
    top = -np.ones((nx + 1 + lc, ny + 1), np.int64); bottom = -np.ones((nx + 1, ny + 1), np.int64); k = 0
    for grid, side in ((top, 1), (bottom, -1)):
        for i in range(grid.shape[0]):
            for j in range(ny + 1):
                if i <= nx and (i == 0 or j in (0, ny)):
                    if side > 0:
                        grid[i, j] = k; k += 1
                    else:
                        grid[i, j] = top[i, j]
                    continue
                grid[i, j] = k; k += 1
    if k != npts:
        raise RuntimeError(f"topology_layers {bag}: layout cells {nx}x{ny} lip {lc} gives {k} points, mesh has {npts}")
    tris = []
    for grid, outward in ((top, True), (bottom, False)):
        for i in range(grid.shape[0] - 1):
            for j in range(ny):
                a_, b_, c_, d_ = grid[i, j], grid[i + 1, j], grid[i, j + 1], grid[i + 1, j + 1]
                pr = [(a_, b_, d_), (a_, d_, c_)] if i == 0 and j == 0 else [(a_, b_, c_), (b_, d_, c_)]
                tris += pr if outward else [t[::-1] for t in pr]
    fvi, fvc = np.asarray(fvi), np.asarray(fvc)
    if not (fvc == 3).all():
        raise RuntimeError(f"topology_layers {bag}: mesh is not all triangles")
    canon = lambda T: {tuple(np.roll(t, -int(np.argmin(t)))) for t in np.asarray(T).reshape(-1, 3).tolist()}
    if canon(tris) != canon(fvi):
        raise RuntimeError(f"topology_layers {bag}: bag_mesh layout ({len(tris)} tris) does not match the USD faces ({len(fvc)})")
    sewn = np.unique(top[: nx + 1][(np.arange(nx + 1)[:, None] == 0) | (np.isin(np.arange(ny + 1), [0, ny])[None, :])])
    tf = np.setdiff1d(top.ravel(), sewn); bf = np.setdiff1d(bottom.ravel(), sewn)
    return tf, bf, sewn, top, bottom


def tri_edges(fvi, fvc):''')

rep('''        top, bot = np.where(h > eps)[0], np.where(h < -eps)[0]
''', '''        top, bot = np.where(h > eps)[0], np.where(h < -eps)[0]
        _topo = bag in (cfg.get("topology_layers") or {})
        if _topo:  # fixer4i: layers from the mesh's vertex layout (cfg topology_layers), not from the height split
            _m = UsdGeom.Mesh(prim)
            top, bot, _sewn, _, _ = topo_layers(bag, _m.GetFaceVertexIndicesAttr().Get(), _m.GetFaceVertexCountsAttr().Get(), len(P))
            if float(np.median(h[top])) <= float(np.median(h[bot])):
                raise RuntimeError(f"{bag}: topology top layer is not above the bottom layer along the bag normal")
            res.setdefault("topology_layers", {})[bag] = {"top": int(len(top)), "bottom": int(len(bot)), "sewn": int(len(_sewn)),
                                                          "height_split_would_give": [int((h > eps).sum()), int((h < -eps).sum())],
                                                          "top_below_mid": int((h[top] <= 0).sum()), "bottom_above_mid": int((h[bot] >= 0).sum())}
''')

rep('''            it_ = Fl[:, 2] > hmid
''', '''            it_ = Fl[:, 2] > hmid
            if _topo:  # fixer4i: top film by the layout
                it_ = np.zeros(len(Fl), bool); it_[top] = True
''')

rep('''        side = Xr[:, 2] > (h0 + Htop_) / 2  # above the items' mid-height: top film
''', '''        side = Xr[:, 2] > (h0 + Htop_) / 2  # above the items' mid-height: top film
        if _topo:  # fixer4i: the top film is the top layer by the layout
            side = np.zeros(len(Xr), bool); side[top] = True
''')

rep('''            hm = float(np.median(Hh)); lay = Hh > hm
''', '''            hm = float(np.median(Hh)); lay = Hh > hm
            if fb in (cfg.get("topology_layers") or {}):  # fixer4i: lip layer = the top grid (lip rows included), by the layout
                _m = UsdGeom.Mesh(stage.GetPrimAtPath(dps[fb]))
                _tf, _bf, _sw, _tg, _ = topo_layers(fb, _m.GetFaceVertexIndicesAttr().Get(), _m.GetFaceVertexCountsAttr().Get(), len(S))
                lay = np.zeros(len(S), bool); lay[_tf] = True
''')
open(p, 'w').write(s)
print("patched")
