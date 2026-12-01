"""f7c tape-film iterations v2 (2026-11-15): the iteration law as a POST pass over the films the mechanism runtime reads a
load off (a stick's / tape-stick's sheet, a soft join's / snap's / plug's surface patch film), not every TapeSpec film
(v1 4e210d84 fired on tapes with no bond on a body: f7ctf06/14/20 regressions). usage: mkpatch2.py IN OUT"""
import sys, re
s = open(sys.argv[1]).read()
c1 = open(__file__.replace('mkpatch2.py', 'mkpatch.py')).read()
const = re.search(r"const = '''(.*?)'''", c1, re.S).group(1)
anchor = 'BAG_REST_OFFSET_M = 1.0e-3'
assert s.count(anchor) == 1; s = s.replace(anchor, const + anchor, 1)
call = '        self._latches()\n'
assert s.count(call) == 1; s = s.replace(call, call + '        self._load_film_iterations()\n', 1)
meth = '''    def _load_film_sheets(self) -> dict:
        """{film path: mechanism names} for every surface film the mechanism runtime reads a load off: a stick's sheet
        (its attachment's src0) and a soft join's / snap's / plug's patch film (params.soft, kind surface)."""
        out: dict = {}
        for d in self.mechanism_descriptors:
            params = d.get("params") or {}
            soft = params.get("soft") or {}
            path = None
            if d.get("type") == "stick":
                atts = params.get("attachments") or []
                att = atts[0] if atts and isinstance(atts[0], str) else (atts[0].get("path") if atts and isinstance(atts[0], dict) else None)
                prim = self.stage.GetPrimAtPath(att) if att else None
                tg = prim.GetRelationship("omniphysics:src0").GetTargets() if prim else []
                path = str(tg[0]) if tg else (d.get("bodies") or [None])[0]
            elif soft.get("attachment") and soft.get("kind") == "surface":
                path = soft.get("path")
            if path:
                out.setdefault(str(path), []).append(str(d.get("name")))
        return out

    def _load_film_iterations(self) -> None:
        """Solver iterations for every film the mechanism runtime reads a load off (STICK_FILM_CONV_C0): the runtime reads
        a bond's / patch's load as the film's own membrane force, so PhysX must honour the film's E h; at the default 16
        iterations it stretched 9.5-335x more. PhysX steps every surface film at the scene's highest count, so the other
        sheets get it too. The film's written E, density, thickness and its median edge (cloth report)."""
        from pxr import Sdf
        hz = float(getattr(self, "physics_hz", None) or 240.0)
        rep = getattr(self, "cloth_report", {})
        for path, names in sorted(self._load_film_sheets().items()):
            key = path if path in rep else next((k for k, v in rep.items() if (v or {}).get("sim_mesh") == path), path)
            r = rep.get(key) or {}
            w = r.get("written") or {}
            prim = self.stage.GetPrimAtPath(key)  # the deformable body prim (iterations live there, as for shells)
            sim = self.stage.GetPrimAtPath(r.get("sim_mesh") or key)
            edge = None
            if sim:  # the simulated mesh's median edge (rest shape when written)
                P = sim.GetAttribute("omniphysics:restShapePoints").Get() or sim.GetAttribute("points").Get()
                T = sim.GetAttribute("omniphysics:restTriVtxIndices").Get() or sim.GetAttribute("faceVertexIndices").Get()
                try:
                    P = np.asarray(P, float).reshape(-1, 3); T = np.asarray(T, int).reshape(-1, 3)
                    e = np.concatenate([np.linalg.norm(P[T[:, i]] - P[T[:, (i + 1) % 3]], axis=1) for i in range(3)])
                    edge = float(np.median(e))
                except Exception:  # noqa: BLE001
                    edge = None
            young, rho, h_m = w.get("youngsModulus"), w.get("density"), w.get("surfaceThickness")
            if not prim or not (young and rho and h_m and edge):
                self.unsupported[f"load film {path!r} ({', '.join(names)}): no written E / density / thickness / edge to set its iterations"] += 1
                continue
            alpha = float(young) * float(h_m) / (hz * hz * float(rho) * float(h_m) * float(edge) ** 2)
            c = STICK_FILM_CONV_C0 * (alpha / STICK_FILM_CONV_ALPHA0) ** STICK_FILM_CONV_P
            need = int(np.ceil(np.sqrt(c / STICK_FILM_SOFTNESS_TOL)))
            n = int(min(PHYSX_MAX_ITERATIONS, max(16, need)))
            a = prim.GetAttribute("physxDeformableBody:solverPositionIterationCount")
            old = int(a.Get()) if a and a.IsValid() and a.Get() is not None else 0
            n = max(n, old)
            prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            prim.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(n))
            soft = 1.0 + c / n ** 2
            r["stick_film"] = {"alpha": alpha, "iterations_needed": need, "predicted_softness": soft, "physics_hz": hz,
                               "median_edge_m": float(edge), "iterations": int(n), "mechanisms": names}
            self.counts["stick_film_iterations"] += 1
            if need > PHYSX_MAX_ITERATIONS:
                self.unsupported[f"load film {path!r}: PhysX needs ~{need} iterations to honour its E h at {hz:.0f} Hz "
                                 f"(max {PHYSX_MAX_ITERATIONS}): ~{soft:.2f}x softer"] += 1

'''
a3 = '    def _tape_stick(self, spec, h, sheet: str'
assert s.count(a3) == 1; s = s.replace(a3, meth + a3, 1)
open(sys.argv[2], 'w').write(s)
