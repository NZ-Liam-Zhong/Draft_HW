# Crease package (fixer 7/7b), 2026-11-14

## Exporter half (owner fixer 1zb)
- `crease_usd_export.diff`: unified diff against deployed usd_export.py **61ec8ea4**. The full file is `usd_export.crease.py`.
  - `_spec_is(spec, cls)` matches by spec class (MRO), so renamed paper entities are covered.
  - In `_surface_deformable`, a PaperSpec sheet with material.yield_angle > 0 gets:
    - float attributes `rss:crease:yieldAngle`, `rss:crease:plasticRate`, `rss:crease:plasticRecovery`;
    - bool attribute `rss:crease:flatRest`;
    - `counts["creasing_sheets"]`.
  - No new manifest or customData keys.
- New files for `rss_isaac_export/`: `crease.py` and `crease_runtime.py`.
  - `apply_before_attach(stage)` creases every marked sheet at its authored/goal shape: a sparse LM rest-shape solve that keeps all edge lengths.
  - `CreaseRuntime.step` only reports. PhysX 110.4 ignores a live rest change.

## Level 1 half (owner evaluator 2)
- `crease_level1_9df9422c.diff`: against live level1 **9df9422c**. The full file is `level1.crease.py`.
  - It calls `crease_runtime.apply_before_attach(stage)` after apply_goal and before attach_stage, and adds `result["creased"]`.
  - It is a no-op on an ImportError, i.e. before the exporter half is deployed.

## Test (fails before, passes after)
- `crease_test.py`; output in `crease_test.out` (l4g ~/rss/fixes/f7, bundle raw_7543ceeac700).
- Flaps opened 110°:
  - crease off: they snap shut to 0.2–3.4° in 1.5 s;
  - crease on: they hold at 90.6–97.1° (110° minus RSS's 14° yield springback).
- A small bend of 8–10° (under the yield) springs back to 1–2° with the crease on or off.

## Comparison (old vs crease-on Level 1; no re-export: crease values injected at load from each twin's material)
- `../evidence/crease_comparison.json` (built by combine.py).
- 73 scenes: 28 fold/flap/crease paper, 30 other paper, 12 film, and 3 renamed-paper.
  - Full L1 old vs on: 41 "same".
  - Precheck (goal + crease applied, no sim): 31 where no hinge yields, so the stage and the L1 are identical by construction.
  - 0 worse.
- 14 scenes actually crease at their L1 goal. All are "same".
- Per-scene raw rows: `../evidence/full_*.jsonl` and `precheck_*.jsonl`.
- VM dirs: ~/rss/fixes/f7b/cmp/<sid>/{old,on}/level1_result.json on l4g, l4i and l4h.
