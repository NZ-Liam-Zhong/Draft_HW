"""Build the staged 'components' collider prototype: ~/rss/fixes/_exporter/decomp_pkg/robosimstudio (copy + patch)."""
import shutil, subprocess
from pathlib import Path
SRC = Path.home() / "rss/robosimstudio/robosimstudio"
DST = Path.home() / "rss/fixes/_exporter/decomp_pkg/robosimstudio"
shutil.rmtree(DST.parent, ignore_errors=True); DST.parent.mkdir(parents=True)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__"))
p = DST / "domains/rigid/entity.py"; s = p.read_text()
old = '''        if method == "shell":
            return self._add_shell_collider(builder, targets)
'''
new = '''        if method == "shell":
            return self._add_shell_collider(builder, targets)
        if method == "components":
            return self._add_component_colliders(builder, targets)
'''
assert s.count(old) == 1; s = s.replace(old, new)
anchor = '''    def _add_drawn_collider(self, builder: newton.ModelBuilder) -> int:'''
meth = '''    def _add_component_colliders(self, builder: newton.ModelBuilder, targets: list[int]) -> int:
        """PROPOSAL 2026-11-12 (staged): a per-object convex DECOMPOSITION for a concave task part.

        The ``"components"`` arm of :meth:`approximate_collider`. Each connected component of the mesh collider
        collides as its own convex hull; a component that is itself concave (hull volume more than
        ``CONCAVE_RATIO`` times its own) is split further by CoACD. An "aabb" or one hull fills every
        channel, slot and hole of a part built from several solids (GX011603's channel strip: web, two
        rails and a rib, whose 10 mm channel the punch tip must enter). A part modelled as separate solids
        is decomposed exactly, with no fitting. The pieces are ordinary convex mesh colliders, so MuJoCo
        and the Isaac exporter (convexHull per collision prim) take them unchanged.
        As in the other arms: the mesh stays drawn and stops colliding, the pieces are invisible, they take
        the replaced collider's material, and the body's inertia is held across the swap.
        """
        CONCAVE_RATIO = 1.05
        collides = int(newton.ShapeFlags.COLLIDE_SHAPES)
        visible = int(newton.ShapeFlags.VISIBLE)
        added: list[int] = []
        concave: list[int] = []
        with preserve_body_inertia(builder, self.body):
            for source in targets:
                mesh = builder.shape_source[source]
                verts = np.asarray(mesh.vertices, dtype=np.float64)
                faces = np.asarray(mesh.indices, dtype=np.int64).reshape(-1, 3)
                # Components by TRIANGLES joined across MANIFOLD edges only (exactly two incident triangles). An
                # asset built from several closed solids that a loader welded at shared corners (the strip's web
                # and rails) is then still split into its solids: their shared edges carry four triangles.
                parent = np.arange(len(faces))

                def find(a):
                    while parent[a] != a:
                        parent[a] = parent[parent[a]]
                        a = parent[a]
                    return a

                edges: dict[tuple[int, int], list[int]] = {}
                for t, f in enumerate(faces):
                    for i in range(3):
                        a, b = int(f[i]), int(f[(i + 1) % 3])
                        edges.setdefault((min(a, b), max(a, b)), []).append(t)
                for tris in edges.values():
                    if len(tris) == 2:
                        ra, rb = find(tris[0]), find(tris[1])
                        if ra != rb:
                            parent[rb] = ra
                face_root = np.array([find(t) for t in range(len(faces))])
                xf = builder.shape_transform[source]
                scale = tuple(float(v) for v in builder.shape_scale[source][:3])
                for k, r in enumerate(np.unique(face_root)):
                    fsel = faces[face_root == r]
                    used = np.unique(fsel)
                    remap = -np.ones(len(verts), dtype=np.int64)
                    remap[used] = np.arange(len(used))
                    cv, cf = verts[used].astype(np.float32), remap[fsel].astype(np.int32)
                    shape = builder.add_shape_mesh(
                        body=self.body,
                        xform=wp.transform(wp.vec3(*(float(v) for v in xf[:3])), wp.quat(*(float(v) for v in xf[3:7]))),
                        mesh=newton.Mesh(cv, cf.reshape(-1)),
                        scale=scale,
                        label=f"{self.spec.name}_component{k:02d}",
                    )
                    vol = abs(float(np.einsum("ij,ij->i", cv[cf[:, 0]], np.cross(cv[cf[:, 1]], cv[cf[:, 2]])).sum()) / 6.0)
                    try:
                        from scipy.spatial import ConvexHull
                        hull_vol = float(ConvexHull(cv).volume)
                    except Exception:  # noqa: BLE001 - no scipy or a flat component: treat as convex
                        hull_vol = vol
                    (concave if vol > 0 and hull_vol > CONCAVE_RATIO * vol else added).append(shape)
            if added:
                builder.approximate_meshes(method="convex_hull", shape_indices=added)
            if concave:
                before = builder.shape_count
                builder.approximate_meshes(method="coacd", shape_indices=concave)
                added += concave + list(range(before, builder.shape_count))
        for shape in added:
            builder.shape_flags[shape] = (int(builder.shape_flags[shape]) | collides) & ~visible
            copy_shape_material(builder, targets[0], shape)
        for s in targets:
            builder.shape_flags[s] = int(builder.shape_flags[s]) & ~collides
        return len(targets)

'''
assert s.count(anchor) == 1; s = s.replace(anchor, meth + anchor)
p.write_text(s)
r = subprocess.run(["diff", "-u", str(SRC / "domains/rigid/entity.py"), str(p)], capture_output=True, text=True)
(DST.parent.parent / "components_collider.diff").write_text(r.stdout)
print("ok", len(r.stdout.splitlines()), "diff lines")
