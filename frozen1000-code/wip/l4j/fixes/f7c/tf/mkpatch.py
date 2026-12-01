"""f7c tape-film iterations: apply the stick/tape film iteration law to a usd_export.py. usage: mkpatch.py IN OUT"""
import sys
s = open(sys.argv[1]).read()
anchor = 'BAG_REST_OFFSET_M = 1.0e-3'
const = '''STICK_FILM_CONV_C0, STICK_FILM_CONV_ALPHA0, STICK_FILM_CONV_P = 2176.0, 620.0, 0.78
"""Convergence of a PhysX 110.4 surface deformable's membrane (fx7c, 2026-11-15, hanging sheet under a known load, the
film's pull on its top-row bonds vs the weight below them; ~/rss/fixes/f7c/rt/cal/cal7-11): at n solver iterations the
sheet is s = 1 + C / n^2 times softer than its E h (PhysX's default 16: 9.5x for 3696's tape at 960 Hz, 70x for
019fd9b5's at 500 Hz, 335x for GX011526's liner), with C = C0 (alpha / alpha0)^P, alpha = E h dt^2 / (rhoA s^2) the
sheet's stiffness per node and step (s its median edge). Fitted on 3696 tape (alpha 620: 16 -> 9.5x, 64 -> 1.2-1.4x,
128 -> 0.92-1.10x), 019fd9b5 tape (5400: 16 -> 70x, 64 -> 4.7x, 128 -> 1.8x) and GX011526 liner (53000: 16 -> 335x,
128 -> 5.2x, 255 -> 1.4-1.8x); conservative between the fit points."""
STICK_FILM_SOFTNESS_TOL = 0.15
"""A stick/tape film gets the iterations that bring its residual softness C / n^2 under this (the readout gate's bar is 20 %)."""
PHYSX_MAX_ITERATIONS = 255
"""PhysX's largest solver position iteration count."""
'''
assert s.count(anchor) == 1; s = s.replace(anchor, const + anchor, 1)
a2 = '        dm = self._deformable_material(f"{path}_physics_material", young=young, poisson=nu, density=density,'
assert s.count(a2) == 1
hook = '''        stick_iters = self._stick_film_iterations(spec, young, h_m, density * h_m, rest_p, tri)
        if stick_iters is not None:
            # A stick's / tape's sheet carries the bond loads the mechanism runtime reads off its membrane, so PhysX
            # must honour its E h: at the default 16 iterations it stretched 9.5-335x more (STICK_FILM_CONV_C0). PhysX
            # steps every surface film at the scene's highest count, so the other sheets get it too.
            iters = max(int(iters or 0), stick_iters)
            body_prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            body_prim.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(
                int(iters))
            self.cloth_report[path]["stick_film"] = dict(self._stick_film_last, iterations=int(iters))
'''
s = s.replace(a2, hook + a2, 1)
a3 = '    def _tape_stick(self, spec, h, sheet: str'
meth = '''    def _stick_film_names(self) -> set:
        """Names of the deformables a stick mechanism bonds (its ``deformable``)."""
        if "_stick_names" not in self.__dict__:
            self._stick_names = {str(m.deformable) for m in self._mechanism_items()
                                 if getattr(m.spec, "type", "") == "stick" and getattr(m, "deformable", None) is not None}
        return self._stick_names

    def _stick_film_iterations(self, spec, young: float, h_m: float, rho_a: float, rest_p, tri) -> int | None:
        """Solver iterations for a stick's or tape's sheet (STICK_FILM_CONV_C0); None for any other sheet."""
        from .cloth_mesh import median_edge

        if spec is None or not (_spec_is(spec, "TapeSpec") or str(getattr(spec, "name", "")) in self._stick_film_names()):
            return None
        hz = float(getattr(self, "physics_hz", None) or 240.0)
        edge = float(median_edge(rest_p, tri))
        alpha = young * h_m / (hz * hz * max(rho_a, 1e-9) * edge * edge)
        c = STICK_FILM_CONV_C0 * (alpha / STICK_FILM_CONV_ALPHA0) ** STICK_FILM_CONV_P
        need = int(np.ceil(np.sqrt(c / STICK_FILM_SOFTNESS_TOL)))
        n = int(min(PHYSX_MAX_ITERATIONS, max(16, need)))
        soft = 1.0 + c / n ** 2
        self._stick_film_last = {"alpha": alpha, "iterations_needed": need, "predicted_softness": soft, "physics_hz": hz,
                                 "median_edge_m": edge}
        self.counts["stick_film_iterations"] += 1
        if need > PHYSX_MAX_ITERATIONS:
            self.unsupported[f"stick/tape film {getattr(spec, 'name', '?')!r}: PhysX needs ~{need} iterations to honour its "
                             f"E h at {hz:.0f} Hz (max {PHYSX_MAX_ITERATIONS}): ~{soft:.2f}x softer"] += 1
        return n

'''
assert s.count(a3) == 1; s = s.replace(a3, meth + a3, 1)
open(sys.argv[2], 'w').write(s)
