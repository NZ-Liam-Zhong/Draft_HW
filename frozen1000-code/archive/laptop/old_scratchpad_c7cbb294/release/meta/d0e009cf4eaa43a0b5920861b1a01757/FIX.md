egoinfinity__d0e009cf (rebuild parked on l4k "L1 CHECK DEFECT after 2 repairs"): fixer round 4, 2026-11-13.
- Check defect (trivial threshold): distance(charger_brick_1, power_strip_1) <= 0.05 m is origin-to-origin, and the charger_plug's mated pose puts the charger origin 0.0538 m from the strip's (offset (0, 0.037, 0.039)), so no plugged goal could pass. Threshold 0.05 -> 0.06 m; the start (0.072) still fails it, as holds_at_start=false says.
- Nothing else changed (scene and bundle as rebuilt). Goal = the l4k Level 1 goal (charger at the plug's mated pose).
