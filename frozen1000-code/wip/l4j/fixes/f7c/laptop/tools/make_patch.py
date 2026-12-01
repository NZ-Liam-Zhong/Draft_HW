"""fx7c: apply the SuperDex-shell film mapping to an rss_isaac_export/usd_export.py (live 01271686 or film pipe 6927dc60).
usage: python3 make_patch.py IN.py OUT.py"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor found {n}x (want {count}): {old[:80]!r}")
    s = s.replace(old, new)

# 1. constants
rep('''BAG_REST_OFFSET_M = 1.0e-3''', '''PHYSX_SHELL_BEND_H3 = 0.42
"""PhysX 110.4 surface deformable at SHELL_SOLVER_ITERATIONS (fx7c, 2026-11-14, ~/rss/fixes/f7c/cal on l4k): plate bending
rigidity B [N m] ~= PHYSX_SHELL_BEND_H3 x surfaceBendStiffness x h^3, clamped-strip cantilevers (elastica fit, sleep and
settling damping off), 0.05-1 mm, E 1e6-2e8, 4-12 mm meshes with >= 10 elements along the strip, 500 Hz (cases and
spread in fx7c/STATE_7c.md); at PhysX's default 16 iterations a stiff sheet stays far softer whatever is written."""
SHELL_SOLVER_ITERATIONS = 64
"""Solver position iterations of a SuperDex shell's PhysX sheet, the count PHYSX_SHELL_BEND_H3 was fitted at. PhysX's
surface bending is iteration-dependent (fx7c/cal, 1 mm E 1e7 strip, 4 mm mesh, same surfaceBendStiffness: 12 % of
the target rigidity at PhysX's default 16, 47 % at 32, 100 % at 64, 143 % at 128): the two are a pair."""
BAG_REST_OFFSET_M = 1.0e-3''')

# 2. the option docstring
rep('''    "auto" (rest unless the RoboSimStudio material has zero_rest_angle, as RoboSimStudio does)."""''',
    '''    "auto" (rest unless the RoboSimStudio material has zero_rest_angle, as RoboSimStudio does). A sheet RoboSimStudio
    steps on SuperDex is a Koiter shell whose rest curvature is its built shape (zero_rest_angle only zeroes Newton's edge
    angles); its exact counterpart, restShapeDefault, is opt-in (RSS_SUPERDEX_SHELL_REST=1, see _surface_deformable)."""''')

# 3. host-shell helper, before _surface_deformable
rep('''    def _surface_deformable(self, path, h, parts, pq, rest, spec) -> bool:''', '''    def _host_shell(self, spec) -> dict | None:
        """The constitutive inputs SuperDex built this sheet's shell from, when RoboSimStudio steps it there, else None.

        A sheet on a SuperDex island is a shell actor (``bridge.build_shell``): modulus ``young``/``poisson``, the
        sheet's ``thickness`` and ``areal_density``, through ``shell_material_params_from3d_isotropic`` (membrane mu,
        lambda = E h / 2(1+nu), E h nu / (1-nu^2); Koiter bending alpha + beta = D = E h^3 / 12(1-nu^2)). The
        ClothMaterialSpec's tri_ke / tri_ka / edge_ke are VBD penalties SuperDex never reads (cloth.py
        ``shell_young``), and the old mapping wrote them -- library defaults (1e4 N/m, 0.1 N m/rad) on every bag of the
        film scenes. Read from the island's host recipe (what the bridge was handed), with the bridge's fallbacks:
        a bag's CANVAS defaults (``bag._BAG_SHELL``), then the island's shell_young / shell_poisson (1e5 / 0.3)."""
        import os as _os

        if _os.environ.get("RSS_SUPERDEX_SHELL_MAP", "1") == "0":
            return None
        name = getattr(spec, "name", None)
        man = getattr(getattr(self.sim, "pipeline", None), "manifest", None)
        if not name or man is None or not hasattr(man, "island_of"):
            return None
        try:
            isl = man.island_of(name)
        except Exception:  # noqa: BLE001 - not on any island: a Newton sheet
            return None
        backend = getattr(isl, "backend", None)
        if not getattr(isl, "host_engine", False) or str(getattr(backend, "solver", "")) != "superdex":
            return None
        recipe = getattr(isl, "host_recipe", None) or {}
        actor = next((a for a in recipe.get("actors", []) or []
                      if name in (a.get("entity"), a.get("name")) and int(a.get("world", 0) or 0) == int(self.opts.world or 0)),
                     None)
        if actor is None or actor.get("kind") not in ("shell", "bag"):
            return None
        params = dict(actor.get("params") or {})
        for old, new in (("shell_young", "young"), ("shell_poisson", "poisson")):
            if old in params:
                params.setdefault(new, params.pop(old))
        if actor.get("kind") == "bag":
            try:
                from robosimstudio_materials.bag import _BAG_SHELL
                params = {**_BAG_SHELL, **params}
            except Exception:  # noqa: BLE001
                pass
        island = dict(getattr(backend, "params", ()) or ())
        out = {"kind": actor.get("kind"),
               "young": float(params.get("young", island.get("shell_young", 1.0e5))),
               "poisson": float(params.get("poisson", island.get("shell_poisson", 0.3))),
               "thickness": float(params.get("thickness", 0.002)),
               "areal_density": float(params.get("areal_density", 0.3))}
        if not (out["young"] > 0 and out["thickness"] > 0 and out["areal_density"] > 0 and 0 <= out["poisson"] < 0.5):
            self.notes.append(f"{name}: SuperDex shell params {out} not mappable; VBD cloth mapping kept")
            return None
        return out

    def _surface_deformable(self, path, h, parts, pq, rest, spec) -> bool:''')

# 4. rest mode: unchanged by default (see the docstring); SuperDex's own rest curvature is opt-in
rep('''        rest_mode = (self.opts.cloth_rest_bend or "auto")
''', '''        shell = self._host_shell(spec)
        rest_mode = (self.opts.cloth_rest_bend or "auto")
        if shell is not None and __import__("os").environ.get("RSS_SUPERDEX_SHELL_REST", "0") == "1":
            # SuperDex's Koiter shell bends about its BUILT shape (rest curvature = the rest layout), so restShapeDefault is
            # its exact counterpart, and it removes the 33-43 mm rest puff of flat bags (bec580c8: PhysX's flat rest
            # angles pry the sewn seams open). NOT the default: in PhysX it destabilises bags packed into goals (bec580c8
            # saved goal: case_4 thrown 3-16 cm with restShapeDefault, 20/20 stable with flat, same material), as the
            # film agent found for d678/b0d62. Opt in per scene (a flat-start bag stage) with RSS_SUPERDEX_SHELL_REST=1.
            rest_mode = "rest"
            self.counts["cloth_superdex_rest_shape"] += 1
''')

# 5. iterations: SuperDex shells get enough to converge
rep('''        iters = self.opts.cloth_solver_iterations
''', '''        iters = self.opts.cloth_solver_iterations
        if shell is not None:
            # the count the bending calibration holds at (SHELL_SOLVER_ITERATIONS); an explicit option still wins
            iters = int(self.opts.cloth_solver_iterations or SHELL_SOLVER_ITERATIONS)
            self.counts["cloth_superdex_iterations"] += 1
''')

# 6. the material mapping
rep('''        ke = float(getattr(mat, "tri_ke", 1.0e4) or 1.0e4)
        ka = float(getattr(mat, "tri_ka", ke) or ke)
        h_m = float(getattr(mat, "thickness", 0.0) or 0.0) or 2.0 * float(getattr(mat, "particle_radius", 0.0005) or 0.0005)
        nu = min(0.49, max(0.0, ka / (ka + 2.0 * ke)))
        young = 2.0 * ke * (1.0 + nu) / h_m
        density = float(getattr(mat, "areal_density", 0.2) or 0.2) / h_m
        bend = float(getattr(mat, "edge_ke", 0.0) or 0.0)
        surface = {"surfaceThickness": h_m}
        mode = self.opts.cloth_bend if self.opts.cloth_bend is not None else "calibrated"
        if isinstance(mode, (int, float)):''', '''        ke = float(getattr(mat, "tri_ke", 1.0e4) or 1.0e4)
        ka = float(getattr(mat, "tri_ka", ke) or ke)
        h_m = float(getattr(mat, "thickness", 0.0) or 0.0) or 2.0 * float(getattr(mat, "particle_radius", 0.0005) or 0.0005)
        nu = min(0.49, max(0.0, ka / (ka + 2.0 * ke)))
        young = 2.0 * ke * (1.0 + nu) / h_m
        density = float(getattr(mat, "areal_density", 0.2) or 0.2) / h_m
        bend = float(getattr(mat, "edge_ke", 0.0) or 0.0)
        surface = {"surfaceThickness": h_m}
        mode = self.opts.cloth_bend if self.opts.cloth_bend is not None else "calibrated"
        shell_d = sim_edge = None
        if shell is not None:
            # The SuperDex shell's own material (``_host_shell``): PhysX's surface deformable takes the same 3D modulus
            # and thickness (stretch E h), its bending matched to the shell's D = E h^3 / 12(1-nu^2) through the
            # converged cantilever calibration PHYSX_SHELL_BEND_H3.
            young, nu, h_m = shell["young"], shell["poisson"], shell["thickness"]
            density = shell["areal_density"] / h_m
            shell_d = young * h_m ** 3 / (12.0 * (1.0 - nu * nu))
            sim_edge = float(median_edge(rest_p, tri))
            surface = {"surfaceThickness": h_m, "surfaceBendStiffness": shell_d / (PHYSX_SHELL_BEND_H3 * h_m ** 3)}
            self.counts["cloth_superdex_shell_material"] += 1
        elif isinstance(mode, (int, float)):''')

rep('''            "written": {"youngsModulus": young, "poissonsRatio": nu, "density": density, **surface},''',
    '''            "written": {"youngsModulus": young, "poissonsRatio": nu, "density": density, **surface},
            "superdex_shell": ({**shell, "bending_D_Nm": shell_d, "sim_edge_m": sim_edge, "rest_bend": rest_mode, "iterations": iters}
                               if shell is not None else None),''')
open(dst, "w").write(s)
print("patched", dst)
