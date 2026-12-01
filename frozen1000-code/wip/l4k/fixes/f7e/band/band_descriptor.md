# `band` mechanism descriptor (exporter prototype usd_export 0ae92e8a) (fixer f7e, 2026-11-14) -- for tri1 (doab_eval mechanism_state)

Exporter: band prototype `rss_isaac_export/usd_export.py` (`_band_descriptor`), not yet deployed (ships with the
band pre-strain + rod-wrap filter fix). Emitted for every CLOSED rod (a rubber band or O-ring, pre-strained
via ElasticLoopSpec `rest_scale` or not; 8b05e381: elastic_band + the 5 bundle bands). It appears in `manifest.json["mechanisms"]` and as customData `rss:mechanism` (JSON) on
the rod's Xform (`/root/.../<band>`). Nothing is driven: it is a measured state.

```json
{
  "schema": "rss-mechanism/1", "name": "elastic_band", "type": "band",
  "bodies": ["<rod>/seg_000", "<rod>/seg_NNN"],   // first and last capsule (rss-mechanism/1 consumers read a PAIR)
  "initial_state": "loose", "states": {"bound": {"joints": []}, "loose": {"joints": []}},
  "break": {"force": null, "torque": null, "from_state": null, "to_state": null}, "triggers": {},
  "params": {
    "mode": "measured", "closed": true,
    "segments": ["<rod>/seg_000", "<rod>/seg_001", "..."],   // ALL capsules, loop order
    "nodes": [["<rod>/seg_000", [x, y, z]], ...],   // every RoboSimStudio rod node, loop order, in the LOCAL frame of
                                                    // the capsule that carries it (capsules are rigid; the band stretches
                                                    // at the joints). World node = capsule world pose * local point.
                                                    // The loop closes from the last node back to the first.
    "natural_length_m": 0.0,        // spec.length * rest_scale  (twin band_metrics' "natural")
    "rest_scale": 0.82, "polyline_free_length_m": 0.0, "prestrained": true,
    "length_at_export_m": 0.0, "strain_at_export": 0.0,
    "bound": {"enclosed_fraction_min": 0.999, "strain_min": 0.003, "rule": "...", "source": "twin measurements.band_metrics (8b05e381)"},
    "note": "measured only: no joints, nothing for the mechanism runtime to drive"
  }
}
```

## How to read the state (port of the twin adapter `twin/measurements.py band_metrics(sim, a, b)`)
Check form in task.json: `{"measure": "mechanism_state", "args": {"a": "elastic_band", "b": "loose_half_a"}, "op": "==", "value": "bound"}`.
1. Loop points P: world positions of `params.nodes` (capsule world xform applied to each local point), in order.
2. length = sum of |P[k+1]-P[k]| over the CLOSED loop (include last->first); strain = length / natural_length_m - 1.
3. Leaves of b: connected components of b's deformable mesh (faces, by shared vertices; the Isaac sim mesh may be
   refined but refinement keeps the components). For each leaf: centre = mean of its points, axis = first principal
   direction (SVD), lo/hi = min/max projection; root = centre + axis*lo; enclosed = `encircles(P, root, axis, hi-lo)`
   from `robosimstudio_materials.rod.band` (|loop_winding| >= 0.5 and >= half the turn made within [0, hi-lo] along
   the axis); turns = |loop_winding(P, root, axis)|.
4. bound iff mean(enclosed) >= enclosed_fraction_min AND strain >= strain_min; else loose.
   Report details: enclosed_fraction, leaf_count, minimum_winding, length_m, natural_length_m, strain.

## Notes
- `strain_at_export` is from the RoboSimStudio state at export (8b05e381: the 5 pre-banded bundles are near-slack).
- Thresholds are the twin adapter's (8b05e381); if a later twin's adapter states others, prefer the twin's.
- mech_runtime (live 10991b7b) puts an unknown type with no joints in `unsupported` and does nothing -- harmless; a
  skip for `type == "band"` would keep that list clean.
- Verified on 8b05e381 (one build, prototype export): 6 band descriptors -- elastic_band (24 capsules, 40 nodes, natural
  0.1412 m, unstrained as built, prestrained=false) and the 5 bundle bands (48 nodes each, rest_scale 0.82, strain at
  export -0.0004..+0.0014, i.e. slack: they would read "loose" by the 0.003 rule).

## Change 2026-11-14 21:40Z (0ae92e8a)
`bodies` was the full capsule list (b7e99100); isaac_check mech_rel unpacks bodies as a pair and failed
(ValueError). Now `bodies` = [first, last capsule] and the full list is `params.segments`. `params.nodes` unchanged.
