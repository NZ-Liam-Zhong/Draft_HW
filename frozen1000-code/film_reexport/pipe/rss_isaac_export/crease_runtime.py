"""Crease (plastic hinge) runtime for Isaac: RoboSimStudio's paper crease rule on exported surface deformables.

The exporter marks each creasing sheet (a RoboSimStudio paper / cardboard material with ``yield_angle > 0``) with
``rss:crease:*`` attributes on its simulation mesh (see crease.py). PhysX carries a sheet's rest dihedrals in its
rest shape (``omniphysics:restShapePoints`` with ``restBendAnglesDefault = restShapeDefault``), so a crease is a new
rest shape: crease.crease_rest_shape.

* ``apply_before_attach(stage)``: for every creasing sheet whose authored shape (``points``) is bent past the yield
  from its rest, write the creased rest shape. Call it after a goal / start shape is written to the stage and before
  PhysX parses it (level1 after apply_goal). Measured on raw_7543ceeac700: the four flaps opened 110 deg stay open
  (they snapped shut within 40 ms without it).
* ``CreaseRuntime(stage).step(t)``: the same rule while PhysX runs (L2). LIMITATION (PhysX 110.4, probe 2026-11-14,
  l4g ~/rss/fixes/f7/probe*.out): a rest shape changed after the stage is attached is not honoured -- re-creating
  the body (prim deactivate/activate, schema re-apply, or detach/attach of the whole stage) comes back with FLAT rest
  dihedrals, which unfolds a carton. So ``step`` only reports a crease it could not apply (``pending``); it does
  not re-create the body.
"""
from __future__ import annotations

import numpy as np

try:
    from . import crease as C
except ImportError:  # loaded by path (mech_runtime / level1 put the exporter dir on sys.path)
    import crease as C


def _get(prim, name, default=None):
    a = prim.GetAttribute(name)
    v = a.Get() if a and a.IsValid() else None
    return default if v is None else v


def sheets(stage):
    """Simulation meshes the exporter marked as creasing."""
    out = []
    for p in stage.Traverse():
        if float(_get(p, C.ATTR_YIELD, 0.0) or 0.0) > 0.0 and p.HasAttribute("omniphysics:restShapePoints"):
            out.append(p)
    return out


class Sheet:
    def __init__(self, prim):
        self.prim = prim
        self.path = str(prim.GetPath())
        self.y = float(_get(prim, C.ATTR_YIELD, 0.0))
        self.rate = float(_get(prim, C.ATTR_RATE, 1.0))
        self.recovery = float(_get(prim, C.ATTR_RECOVERY, 0.0))
        self.R = np.asarray(_get(prim, "omniphysics:restShapePoints"), float)
        self.T = np.asarray(_get(prim, "omniphysics:restTriVtxIndices"), np.int64).reshape(-1, 3)
        self.H = C.hinges(self.T)
        self.E = C.edges_of(self.T)
        flat = str(_get(prim, "omniphysics:restBendAnglesDefault", "flatDefault")) != "restShapeDefault"
        self.rest = np.zeros(len(self.H)) if flat else C.dihedral(self.R, self.H)
        self.events = []

    def points(self):
        return np.asarray(_get(self.prim, "points"), float)

    def crease(self, X, t=None):
        """Apply the rule at shape X (mesh-local). Returns the new rest shape or None."""
        Rn, new, rep = C.crease_rest_shape(self.R, self.T, X, self.rest, self.y, self.rate, H=self.H, E=self.E)
        if Rn is None:
            return None
        self.rest = new
        rep.update(t=t, path=self.path)
        self.events.append(rep)
        return Rn

    def write(self, Rn):
        from pxr import Sdf, Vt
        self.prim.GetAttribute("omniphysics:restShapePoints").Set(Vt.Vec3fArray.FromNumpy(np.asarray(Rn, np.float32)))
        self.prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault")
        self.R = np.asarray(Rn, float)


def apply_before_attach(stage) -> list:
    """Crease every marked sheet at its authored shape; returns one report per creased sheet."""
    out = []
    for p in sheets(stage):
        s = Sheet(p)
        Rn = s.crease(s.points())
        if Rn is not None:
            s.write(Rn)
            out.append(s.events[-1])
    return out


class CreaseRuntime:
    """Live check (see the module note: PhysX 110.4 cannot take a new rest shape once attached)."""

    def __init__(self, stage, every_s: float = 0.05):
        self.sheets = [Sheet(p) for p in sheets(stage)]
        self.every, self.next_t = every_s, 0.0
        self.pending = []

    def step(self, t):
        if t < self.next_t or not self.sheets:
            return
        self.next_t = t + self.every
        for s in self.sheets:
            ex = np.abs(C.wrap(C.dihedral(s.points(), s.H) - s.rest))
            if (ex > s.y).any():
                self.pending.append({"t": round(float(t), 3), "path": s.path, "hinges_past_yield": int((ex > s.y).sum()),
                                     "max_excess_rad": round(float(ex.max()), 3)})

    def report(self):
        return {"sheets": [s.path for s in self.sheets], "pending_unapplied": self.pending[-20:],
                "pending_count": len(self.pending)}
