# Fixer 7d state (2026-11-14 ~08:55Z, hand-over to the VM agent on l4k): VOLUME deformables (TetMesh) started away from their rest shape
Self-contained: everything needed is on l4k ~/rss/fx7d/ (pkg/ holds every laptop-only file). l4g ~/rss/fx7d/ holds the other comparison lanes.
I deployed nothing and made no live edits. Dev copies only. The kill rule applies: kill by PID only, and never pgrep inside the shell
whose own command line contains the pattern (it matches itself — I lost a run to this once).
ssh hosts: rss-fix-l4k / rss-fix-l4g .asia-southeast1-c.domino-514406. Every Isaac run needs `export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y`.

## Root cause (Isaac 6.2 / omni.physx 110.4)
- A volume deformable is a TetMesh with OmniPhysicsVolumeDeformableSimAPI.
- With NO bind pose, PhysX embeds the rest shape in the mesh's CURRENT `points` (its start or goal shape).
- It rescales `omniphysics:restShapePoints` uniformly by s = maxextent(points) / maxextent(rest).
- The body then relaxes to "rest x s" and its mass scales by s^3. Evidence, repro r1 (l4k ~/rss/fx7d/r1.json, r1.log) — s matched to 4 decimals:

| variant | s |
|---|---|
| bend20 | .9729 |
| bend90 | .5516 |
| GX011128 fold | .5493 |
| scale0.8 | .8000 |
| translate / rot90 | 1.0 |

- This is GX011128's edge ratio 0.535–0.55 and J 0.16, and GX011151's 0.475 volume.
- A start BIGGER than rest instead inflates the rest (up to +7% linear in the census).
- These change nothing: velocities, the extent attr, selfCollisionFilterPose.
- A USD points write AFTER attach keeps the true rest; it is equivalent to the fix (repro r2).
- The tensor API cannot be used: CpuSimulationView has no deformable data while USD readback is on.
- Surface deformables are unaffected.

## Fix (rest shape, material and topology unchanged)
On the TetMesh:
- `prepend apiSchemas += OmniPhysicsDeformablePoseAPI:default`
- `deformablePose:default:omniphysics:purposes = ["bindPose"]`
- `deformablePose:default:omniphysics:points = restShapePoints`

Two patches, files in l4k ~/rss/fx7d/pkg/ (md5 first 8):
- EXPORTER: usd_export.py c2b903c0 = deployed l4g ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py b55b3531 + usd_export_volbind.diff (c0e190c0).
  - +10 lines in `_volume_deformable` after restTetVtxIndices, plus counts["volume_bind_pose"].
  - soft_inset moves the start and rest together, so it stays consistent.
  - Fixer 7e (ab686b2a70d15c295) also edits `_volume_deformable` (898c69ae soft pile creep). I told them to keep the lines.
- LEVEL1: level1.py 865888c0 = deployed 9df9422c + level1_volbind.diff (a5d62cb4).
  - New `volume_bind_pose(stage, paths=None)` plus `_api_names()`. It is idempotent and skips bodies that have other point-based meshes.
  - It is called in apply_deformable_points for the written prim; isaac_pack_new.py uses that too, so the packer is fixed with no packer change.
  - It is also called in run() before attach_stage for every volume body, so old bundles are fixed at load.
  - result["volume_bind_pose"] = {n, rescale_avoided, skipped}.
  - Dev copies: l4k ~/rss/fx7d/doab_dev2/, l4g ~/rss/fx7d/doab_dev2/. Baselines: doab_base/ (copy of the deployed isaac_doab).
- Not covered: level2 / measure_start / isaac_check on OLD bundles need the same call before attach. A re-export fixes them all. Ask L2g (aaf61680a6cfa8aa1) via evaluator 2.

## Tests
- pkg/repro_min.py: synthetic beam, no inputs. Exit 0 = bug reproduced without the bind pose, fixed with it. l4k run: bend90 no-bind 0.500 vs bind 1.000; scale0.8 0.800 vs 1.000. Output repro_min.json/.log.
- pkg/repro_vol.py: GX011128 weight with the exact export attributes (gx1128/), r1–r3 json/log.
- GX011128, run on l4k ~/rss/fx7d/w/egoinfinity__GX011128_c1649ebaf7a7/ with deployed packer 31400aa0, 1al's e09 bundle, tw09 twin and cfg1al_g.

  | run | base (deployed level1) | dev |
  |---|---|---|
  | pack | weights collapsed (tet volume 0.35 / 0.30), stable F | 1.003 / 0.995, stable T, goal_ok T |
  | standalone L1 on dev/goal.json | 0.24 / 0.18, stable F | 1.002 / 0.995, stable T |

  - w1 tail-head 0.061 and w2 0.028 pass.
  - Left over: zipper and mailer seals plus the mailer flap; these go to L2 under the seal rule.
  - The new goal is w/<sid>/dev/ (goal.json + npys). 1al's p9/y4 npys are the already-shrunk drape output: DO NOT reuse them.
- GX011151, on gx1151/ (bundle 872277a2 = NAS release):
  - The agent's helix regenerated on this bundle is a MIRROR image (all 3072 tets inverted, because the tube runs -y). The right-handed version is doability/tube_helix_rh.npy + goal_rh.json.
  - rh_base: tube 0.475 collapsed, stable F.
  - rh_dev: tube 1.05, goal_ok T, stable T, but left_flap -1.0990 (needs <= -1.10) and bottom_flap 1.528 (needs >= 1.53). The full-size elastic coil holds the flaps up.
  - Re-posing the flaps in the goal does not help (rhf_dev gives the same angles).
  - This is goal-level for the scene's fixer: a smaller or lower coil, or (coordinator) a plastic coiled rest = twin change.

## Census (l4k census/, census/census.json)
- 71 volume scenes and 1287 volume bodies in to_gcp/doability (md5 = NAS releases).
- 13 scenes are rescaled at load from the export alone (|s-1| > 0.5%).
- 6 scenes have goals that write a volume body.
- GX011128 (packer).
- So 19 affected scenes; 17 are compared in cmp/ and GX011128 / GX011151 above.

## Comparison status: deployed level1 (base) vs dev, same bundle and goal
- Files: l4k + l4g ~/rss/fx7d/cmp/<sid>/{base,dev}/level1_result.json. Run `python3 ~/rss/fx7d/cmp_sum.py` on each VM; pkg/tab.py pretty-prints the jsonl.
- Done:
  - SAME (10): 02b365f2, GX011145, b0483a1c, 019fd64b t0172, 019fdeed t0070, 019fe5b7 t0251 (domes, 6/12 both), 019fe632 t0265, 019feaef seg_6 (3/4 both, snap), raw_88898040dccf (12/12 both; run in l4g cmp2/raw888 with staged_isaac + goal_fx4b), 019fea70 t0227 (check cmp_sum).
  - BETTER: GX011217. carrier_strap goes from collapsed 0.12 and unstable to 1.0 and stable.
  - WORSE-ish 019fd53a t0201 (wipe_stack, s=1.034): the lid on the stack moves 22–24 mm (bar 20) in 2 of 3 dev runs vs 0 of 3 base.
    - Base inflated the stack's rest by 3.4%. Dev keeps its true size, so it sinks more under the lid.
    - Repeats are in cmp/<sid>/{base,dev}_r{2,3}.
    - Needs a goal settle or a decision; checks are unchanged.
  - 84d6a129: broken in BOTH runs by the known snap-pair blow-up (row 271). Base throws inner_shell 75 m; dev throws finished_case_06 0.7 m.
    - Dev keeps outer_case and foam at full volume (base 0.90 / 0.86).
    - The containment counts differ by chaos. This is not a fix regression.
- RUNNING at 08:45Z:
  - l4k 898c69ae dev (PID 3232006, lane_k3; base done). Send base+dev to fixer 7e (ab686b2a70d15c295), who asked for them.
  - l4k 58962f95 base, then dev (PIDs 3235598/3235599/3235602, l1run_long.sh with a 3 h cap, touches cmp/<sid>/done2).
    - The first 2400 s runs timed out (rc=124) in BOTH base and dev, because twin_info's RSS pose-map build (SuperDex) takes over 40 min here. The new base run builds the cache and dev reuses it.
  - l4g GX011068 base (PID 2601283, lane_g3), then dev.
  - l4g GX011127: DONE, SAME (0/3 in both: the goal fails the pink_resistance_band distances; not the fix).
  - 019fea70 t0227: DONE, SAME (6/6, silicone_membrane goal_ok both).
  - l4k cmp/GX011068 and cmp/GX011127 are placeholders (MOVED_TO_L4G).

## Hand-off plan (after the comparison completes)
- To fixer 1zb (a8ad70a3162e5dbd5), exporter:
  - pkg/usd_export_volbind.diff (base b55b3531 → c2b903c0), pkg/repro_min.py, the evidence above;
  - ask for their usual export regression: only volume TetMesh prims gain 3 attrs; counts["volume_bind_pose"];
  - a re-export fixes the 13 load-rescaled scenes for every loader (L2, measure_start, isaac_check, film).
- To evaluator 2 (a7f35667289a6af98), level1:
  - pkg/level1_volbind.diff (9df9422c → 865888c0) + the GX011128 / GX011151 tests + the comparison;
  - ask them to forward the helper to L2g for level2's stage load.
- To the coordinator:
  - GX011151 goal flaps (scene fixer);
  - 019fd53a lid creep;
  - GX011128 needs a re-pack with the fix (owner fixer 1al's successor; the dev goal already exists);
  - 1al's packer premise ("points only, rest unchanged") now holds for volume bodies.

## Snapshot at 08:55Z
- Results so far: ~/rss/fx7d/cmp_results_<hostname>.jsonl on both VMs.
- Every laptop-only script and patch is in l4k ~/rss/fx7d/pkg/:
  - patches and md5s above;
  - repro_min.py, repro_vol.py, an1.py, t_helper.py;
  - cmp_sum.py, tab.py, sum1128.py;
  - census_an.py, census.sh, cmp_lane.sh, l1run.sh, pack1128.sh;
  - lane lists.
- The working copies of the scripts already sit in ~/rss/fx7d/.
- Running jobs (PIDs are python.real; their timeout and bash parents are mine too):
  - l4k 3232006: 898c69ae dev. lane_k3 then prints LISTDONE.
  - l4k 3235602: 58962f95 base. l1run_long.sh, 3 h cap. Dev follows, then cmp/<sid>/done2.
  - l4g 2601283: GX011068 base. lane_g3; dev follows, then LISTDONE.
- Wait for all three with until-loops (no pgrep). Then run `python3 ~/rss/fx7d/cmp_sum.py` on each VM.
- Results so far: 10 SAME, 1 BETTER (GX011217), 019fd53a lid creep (flag), 84d6a129 chaotic in both.
- Plus GX011128 and GX011151: fixed, as described above.

## Next steps
1. When the runs finish: run cmp_sum on both VMs, write l4k ~/rss/fx7d/cmp_results.jsonl, update this file.
2. Send the hand-offs above and the 898c69ae result to 7e.
3. Send the coordinator the user summary.
