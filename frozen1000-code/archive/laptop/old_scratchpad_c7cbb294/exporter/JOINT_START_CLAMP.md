# Joint start state outside its limits (egoinfinity__3da8c7b7, box_01) -- diagnosis + proposed exporter diff (NOT applied)

box_01's carton lid is authored at q = -1.45 rad, exactly its crease stop (lower limit -1.45 rad = -83.079 deg), and the
others at 0. The export's 100-step settle lets gravity press the open lid (and its tuck tab) against the soft limit, so
the exported start state is past the limit: lid -83.146 deg vs -83.079 deg (tab -2.1 deg vs 0 deg in the shipped
bundle). Re-authoring the lid at -1.44 rad changes nothing (re-exported staged: still -83.146 deg): the overshoot is the
settle against a soft limit, not the authored value. PhysX then starts box_01 with a limit violation, and its flaps
behave unlike the other 10 identical cartons in Level 1 (dust_a settles at 0.95 rad instead of closing).

Proposed change (rss_isaac_export/usd_export.py, where the joint start state is written, ~line 1800):

         prim.AddAppliedSchema(f"PhysicsJointStateAPI:{token}")
    -    prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(float(to_usd(float(dof["q"]))))
    +    q0 = float(dof["q"])
    +    lo, hi = float(dof.get("lower", -math.inf)), float(dof.get("upper", math.inf))   # same limits written above
    +    if _finite_limit(lo) and q0 < lo: q0 = lo; self.counts["joint_start_clamped"] += 1
    +    if _finite_limit(hi) and q0 > hi: q0 = hi; self.counts["joint_start_clamped"] += 1
    +    prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(float(to_usd(q0)))

(the body poses written for the links must use the same clamped coordinate -- the articulation's forward kinematics,
or the clamp is applied before body_q is read; a note per clamped joint in manifest notes). Then re-export 3da8c7b7.

Staged meanwhile for 3da8c7b7: only the zero-margin floor of `packed_area` (z_range (0,.38) -> (-.002,.38), the
table top where every carton's origin rests); shipped bundle kept (regions are not exported).
