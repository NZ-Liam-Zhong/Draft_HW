# Two exporter classes from the Level 1 triage -- diagnosis + proposed diffs (NOT applied, NOT deployed)

## A. adhesion / stick exported with 0 bonds (egoinfinity__GX011526_83140aaf8abb, liner_adhesion)

What happens. `usd_export.py` `_stick()` builds the PhysX attachment from the pins that are ALIVE at export time:

    for pin in m.pins:
        for k in np.flatnonzero(pin.alive):        # <- current state, not the initial one
            ...
    stuck = spec.initial_state == spec.joined_state
    if vtx and stuck: attachments.append(...)
    elif stuck: unsupported["no bond to export (pins not made yet?)"]

This twin was exported in state `peeled` (manifest note: "was 'peeled' at export; exported in its initial state
'stuck'"), so no pin is alive -> 0 bonds, no attachment, while the descriptor says the scene starts `stuck`.
Second gap, even with bonds: a stick has no joints in either state, and neither doab_eval nor
level2/mech_runtime.py reads stick state ("2 joint-free states ['stuck', 'peeled']" -> unmeasurable; mech_runtime:
"Not handled: stick").

Proposed change (exporter), when the export writes the initial state but the sim is not in it, take the as-built bonds:

    -        for k in np.flatnonzero(pin.alive):
    +        # exporting the INITIAL state: use the as-built bonds when the sim has since peeled (2026-11-12 proposal)
    +        rows = range(len(pin.nodes)) if (stuck and m.state != spec.joined_state) else np.flatnonzero(pin.alive)
    +        for k in rows:

and record the bond set in the descriptor (`params.bond_vertices`, `params.bond_anchors`) so a runtime can judge it.
Proposed change (evaluator / runtime): `mechanism_state(stick)` = `stuck` while >= X % of the bond vertices stay
within `release_pos_tol` of their anchors on the body (anchor composed with the body pose), else `peeled`; the same
rule in mech_runtime (and re-stick where `restick`). Root cause to fix as well: the twin was saved after the agent
peeled the liner (export reads the live state), so re-exporting from the as-built start would also give bonds.

## B. named particle sets / features used by task checks (GX011141, GX011128, GX011217; also GX011116, fb51a9f7, 019fe0df in A)

Task checks name sub-parts of one deformable, in five spellings:

| scene | check | extra args |
|---|---|---|
| GX011141 | distance(bag_1, bag_1) <= 0.009 | feature_a=seal_lip, feature_b=seal_landing |
| GX011128 | distance(wrist_weight_1/2) < 0.13 | a_feature=tail, b_feature=head |
| GX011128 | distance(bubble_mailer) < 0.015 | a_feature=flap_edge, b_feature=flap_landing |
| GX011217 | distance(carrier_strap) <= 0.055 | a_set=left_handle, b_set=right_handle |
| GX011116 / fb51a9f7 / 019fe0df | distance / height | particle_set_a/_b, point_a/_b, a_set/b_set, feature + particle_set |

The sets are defined only in twin code (geometry.py, task_metrics.py, scene.py helpers) and never reach the bundle.
doab_eval ignores the unknown args and measures origin-to-origin of the same object = 0.000 m, so every such check
passes at the start and in any goal (silent false pass; start-agreement failures in all six scenes).

Proposed change:
1. RoboSimStudio: a declared set, `rss.particle_set(entity, name, indices | selector)` (or the entity exposes
   `particle_sets()`), so the twin's existing definitions are registered once instead of living in task_metrics.py.
2. Exporter: write `manifest["particle_sets"] = {object: {set_name: [indices into the exported mesh points]}}`
   (exported point order = the deformable's points; rods: segment indices).
3. doab_eval: accept `feature_a/feature_b`, `a_feature/b_feature`, `a_set/b_set`, `particle_set_a/_b`, `point_a/_b`
   as aliases for one `set_a`/`set_b`; distance = between the sets' centroids (or closest points, per the builders'
   notes); height with `particle_set`.
4. Immediate safety fix (evaluator, independent of 1-3): any check carrying an argument doab_eval does not understand
   must be reported UNMEASURABLE, not measured as origin distance:

    +UNKNOWN_ARG_KEYS = {"feature_a", "feature_b", "a_feature", "b_feature", "a_set", "b_set", "particle_set",
    +                    "particle_set_a", "particle_set_b", "point_a", "point_b", "feature", "reference_particle_set"}
    +    bad = UNKNOWN_ARG_KEYS & set(check.get("args", {}))
    +    if bad: return unmeasurable(f"sub-part args {sorted(bad)} need exported particle sets (manifest particle_sets)")

Until then these checks should be treated as unscored, not as passing.
