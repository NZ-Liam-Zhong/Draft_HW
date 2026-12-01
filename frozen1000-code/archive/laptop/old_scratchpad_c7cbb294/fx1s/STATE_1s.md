# Fixer 1s state (2026-11-13 ~23:45 UTC). All 3 items are blocked on decisions or other owners. Nothing staged, nothing sent to the release agent.

## 8b05e381 (l4h ~/rss/fixes/egoinfinity__8b05e381eb0b419486478931465e9359)
- Edits (backups scene.py.pre_r5, task.json.pre_r5):
  - scene.py: RegionSpec gathered_stack, which rides loose_half_a_00 over the full stack height.
  - task.json:
    - 92 per-card containment checks.
    - 144 per-card separation checks (every a-card from every b-card, distance >= 0.2).
    - encircles(elastic_band, gathered_stack), in the evaluator's form.
    - holds_at_start set to true on white_bundle_1_01..15 (measured in their slot at the start).
- Goal script: scratchpad/r3/goal8b05.py (rigid cards; run it with Isaac python) -> goal/goal_r5.json. L1 237/237, stable, 0 breaks.
- BLOCKER 1, Isaac check: fails at 30.04 mm against the relaxed 30 mm bar. It reproduced on 2 reruns (after/isaac_check_rerun{1,2}.json); the earlier pass was a marginal 29.5 mm.
  - Cause: the leaning bundles' end cards slide about 30 mm because the bundle bands' pre-tension is not in the Isaac capsule chain. The tension comes from the twin's elastic.py ElasticLoopSpec, rest_scale 0.82.
  - The RSS settle goes non-finite, so the export is as-built.
- BLOCKER 2, start agreement: black_bundle_00..03 origins sit on the slot edge, so the start agreement flickers (after/start).
- Needs: band tension modelled in the export (fixer 1r), or a decision on the bundle authoring.

## raw_7543ceeac700
- particle_sets were already in the staged bundle, so the film agent was not asked for a re-export.
- Goal: scratchpad/r3/goal7543.py -> goal_open/goal_open.json. Each of the 4 flaps is turned 110 deg rigidly about its exported hinge row. Static measurement: 4/4 tips read 1.0.
- In Isaac the flaps snap shut within 40 ms (l4g ~/rss/fixes/f1s/dyn.out). The surface deformable's rest bend angles are the closed carton's, and there is no crease plasticity.
- L1: tips 0/4, rigid checks 6/6.
- Needs: a crease / plastic-fold mechanism in the export. This is a new-mechanism decision.

## GX011574
- Library defect, probe on l4g ~/rss/fixes/f1s/tray: an MPM heap falls through a free (dynamic) hollow_tray at the build settle, and the tray is launched. A static tray holds the heap. Owner: fixer 1r.
- Grain-L1: the feeder heap leaks about 1.3% of its grains out of the static bowl, a separate seam issue.
- Grain-L1's pins_in_bowl.json works as the L1 goal once the scene is re-exported. Regenerate it with ~/rss/grainl1/tk/gen_goal.py if the point count or order changes.
