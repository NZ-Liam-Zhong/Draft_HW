# dev/foam (E) -- stacked soft bodies: SuperDex settle packing + Isaac export (2026-11-07)

Nothing here is deployed. Snapshot of the shared files I change: base/ (md5 base/md5.txt, taken at base/SNAPSHOT_TIME):
bridge.py 81e941fa, soft.py ee327288 (unchanged, copied only), usd_export.py 907226d6, isaac_check.py 0d921c9d.

Layout: base/ = production copies; dev/ = RSS library dev tree (symlink farm of shared robosimstudio + robosimstudio_materials,
real file: robosimstudio/engines/superdex/bridge.py; dev/assets -> shared assets); dev_exp/ = exporter dev tree (farm of
shared rss_isaac_export, real files usd_export.py + new soft_inset.py); isaac_check.py = production everywhere.
scenes/ = twins from the NAS (no clip.mp4, no run/) + isaac_delivered/; scenes/019fe9aa_diag{,2} = diagnostic copies.
probe/, probe15/ = minimal scene: N of 019fe9aa's foam pads (foam.npz, 74x156x6 mm, one tet layer) + a rigid puck.
tools/: probe.py (RSS build like the exporter, per-soft-body face z / gaps / drift / tunnelled pairs), run_probe.sh,
usd_gaps.py, usd_overlap.py (exported TetMesh interpenetration + clearance + restOffsets), usd_cloth_gap.py, isum.py.
export_dev.sh = copy of ~/rss/runner/export_e.sh: DEV_TREE (default dev/, "none" = shared) and EXPORT_TREE first on
PYTHONPATH, cwd NOT the repo (python -m puts cwd first on sys.path), thread caps. out/<tag>__<scene>, logs/.
patches/: 01 bridge (RSS), 02 exporter. Patch application: copy the dev files over the shared ones (see Deploy).

## Root cause (measured)
1. SuperDex has no stand-off between two soft bodies. On a deformable SDF collider (every soft body that shares its world
   with another deformable) the penalty starts AT the surface: contact_threshold and contact_padding do nothing there.
   15/4/2 stacked pads (probe): pitch bit-identical for threshold -1, 0, 0.2, 1, 2.3, 4 mm, padding 0/0.2/2/3 mm, and with
   the upper pad collider='none'. Logged ContactParams: threshold 0.0023 reaches the engine. Only the smoothing moves the
   contact, and inward: resting overlap ~0.3-0.45 x smoothing:
     smoothing 0 / 2e-5 / 5e-5 / 1e-4 / 2e-4 / 1e-3 / 3e-3 m / None (engine 5 mm):
     overlap 0.0005 / 8-15 um / 17-31 um / 30-53 um / 52-90 um / 0.19-0.23 mm / 0.45-0.56 mm / 0.67-0.85 mm
   (penalty 8e5/8e7/8e8: 0.14-0.18 / 0.05-0.07 / 0.03-0.04 mm; sdf_resolution 0.3-2 mm: no change).
   Twins: 019fe9aa (authored 8.2 mm pitch + threshold 2.3 mm on the tall stacks, 6.2 mm + 0.2 mm on the near stack):
   every stack lands at 5.885-5.950 mm pitch, overlap 0.05-0.10 mm. GX011122 (threshold 5.5 mm authored): 0.092 mm.
   41e69f66 (threshold 1.2 mm): 0.21-0.24 mm. 7ea35b0d 0.067 mm, 019fe10c 0.063 mm, EM1-0071 (default smoothing) 0.87 mm.
   Authored gaps are simply closed by gravity; a 15-pad stack dropped through 2.2 mm gaps tunnelled one pad fully into
   another at every smoothing 2e-5..2e-4 m (0 or 2 merged pairs) - the 019fe9aa "8.2 mm pitch" repair invites this.
2. PhysX (Isaac 6.2, GPU, volume deformables) blasts volume deformables that start interpenetrating or far inside their
   rest distance. The exporter gives every TetMesh restOffset 0.5 mm (rest distance 1.0 mm between two). Probe15 (15 pads):
     RSS-settled (overlap 0.01-0.09 mm), restOffset 0 / 5e-5 / 2e-4 / 5e-4: 0.69 / 1.79 / 3.87 / 5.60 m  (all FAIL)
     cloth dev rest fit (floor 0.1 mm): 7.46 m FAIL
     authored gap, restOffset 5e-4: gap 0.1 / 0.2 / 0.4 / 0.8 / 1.2 mm -> 0.24 / 1.73 m FAIL; 0.030 / 0.004 / 0.008 m PASS
     authored gap 0.2 mm, restOffset 5e-5: 0.006-0.007 m PASS (x2); restOffset 0: 3.96 m FAIL (0 is unusable)
     RSS-settled, exporter inset 0.1 mm (current shape only): 2.20 m FAIL (2 % compression springs back)
     RSS-settled, inset 0.2 mm current+rest, restOffset 0.05 mm: 3.02 m FAIL; inset 0.4 mm + 0.1 mm: 0.0056 m PASS strict
     RSS-settled, inset 0.8 mm, restOffset 0.5 mm: 0.0045 m PASS
   So the starting clearance between two volume deformables must be real and >= ~0.4 mm at 0.1 mm offsets.

## Changes (dev)
01 bridge.py (RSS): a soft body that is an SDF collider gets penalty_smoothing_half_distance capped at
   SOFT_COLLIDER_SMOOTHING_M = 1e-4 m (env ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING, "off" = old). Overlap 0.05-0.10 ->
   0.023-0.049 mm on 019fe9aa (twin's 0.2 mm smoothing), 0.87 -> 0.040 mm on EM1-0071 (engine default), 0.092 -> 0.053 mm
   GX011122, 0.24 -> 0.16 mm 41e69f66, 0.067 -> 0.038 mm 7ea35b0d, 019fe10c unchanged (0.063). Logs (INFO) that
   contact_threshold sets no soft-soft gap. 2e-5 / 5e-5 were tried first: closer contact (8-15 um) but 019fe9aa's near-stack
   top pad (authored 4.6 mm into the static stack_shell_support) was left 4 mm up after the settle and fell 4.3 mm in the
   next 100 steps (rest-gate failure); 1e-4: 0.19 mm, worst drift 1.19 mm.
   This alone does NOT make 019fe9aa pass (rssdev: 34 soft >0.1 m, 3.12 m): no smoothing gives a positive gap.
02 usd_export.py + soft_inset.py (exporter): before writing deformables, every pair of volume deformables is tested
   (vertex-in-tet); each overlapping body is shrunk about its centroid along its principal axes by overlap/2 + 0.2 mm
   (RSS_SOFT_INSET_CLEAR_M, default 0.4 mm clearance), current AND rest shape (so no stored strain), capped at 25 % of a
   half-extent; then each volume body within 1.5 mm of another gets restOffset = 0.25 x its clearance (floor 25 um, never
   raised). A body that tunnelled into another in the settle (>= 90 % of its vertices inside/on it) is started as built if
   that start is clear. manifest: soft_overlap_inset, soft_volume_rest_fit_m, counts soft_overlap_inset_bodies /
   soft_volume_rest_fit / soft_merged_pairs / soft_merged_reset_to_built, a note. RSS_SOFT_INSET=0,
   RSS_SOFT_VOLUME_REST_FIT=0 disable. (The experiment knob RSS_SOFT_VOLUME_REST_M used for the probe table is removed.)
   Cost: 019fe9aa's pads export 0.46 mm thinner (5.54 vs 6.0 mm), 0.37-0.40 mm air gaps, same pitch.

## Results: see RESULTS below (filled at the end of the session)

## RESULTS (production isaac_check 0d921c9d; base = shared library + shared exporter; final = dev/ + dev_exp/)
Worst soft motion is max point motion over 1.5 s; gate 0.1 m strict / 0.15 m relaxed.
- 019fe9aa (target; 42 foam pads, stacks of 11/15/9): base FAIL x2 (34/46 and 35/46 soft >0.1 m, worst 18.28 m / 1.70 m);
  RSS fix only (cap 2e-5) FAIL 34, 3.12 m; exporter fix only FAIL 21, 0.196 m; both (cap 2e-5) FAIL 25, 1.00 m;
  both (cap 1e-4): run A relaxed PASS (1 >0.1: clear_packing_bag 0.127 m; stacks <= 0.095 m; roundtrip ok), the same
  stage re-checked FAIL (19, 0.269 m), rebuilds FAIL (31, 0.240 m) and FAIL (10, 0.177 m). No more metre blasts; what is left is Isaac
  run-to-run: the outer/near stacks slide 0.1-0.3 m on the printed_work_cover sheet (a PhysX surface deformable 1.6-1.9 mm
  under the pads) and the near stack is authored 4.6 mm into the static stack_shell_support. Diagnostic copies
  (scenes/019fe9aa_diag*): shell + back_plate removed, outer stack 16 mm off the clamp: final FAIL 0.28 m (base FAIL
  4.76 m); also without the work cover: final STRICT PASS (worst clear_packing_bag 0.069 m, stacks <= 4.3 mm drop).
  One diag rebuild had outer_stack_foam_14 tunnel exactly into _13 in the RSS settle (2.2 mm authored gaps) -> 5.77 m;
  the RSS settle of that copy does it every time (diag4: 0.39 m and 1.75 m). The exporter now detects merged pairs
  (centroids < half the thin half-extent, or >= 90 % of vertices inside) and starts the upper body as built: diag5
  0.66 m (outer_stack_foam_14 then falls ~35 mm, drop 0.077 m > 0.05 m bar) -- a twin problem (author stacks in contact).
- GX011122 (stock_layer_1/2 stacked, threshold 5.5 mm authored): base FAIL (5 >0.1, stock_layer_2 0.484 m) -> final
  STRICT (worst plastic_bag_2 0.018 m). Roundtrip fails on both final and delivered (bag-seal strips 0.556 m, unrelated).
- 41e69f66 (foam trays stacked, threshold 1.2 mm): base strict (spare_tray_04 0.093 m, drop 0.045 m: near the bars) ->
  final strict (spare_tray_05 0.0024 m); rigid drift 0.0008 -> 0.0073 m (glasses in the trays; tol 0.02 m).
- 7ea35b0d (18 foam sheets + 8 foam-in-case pairs, 30 overlapping pairs <= 0.31 mm): base relaxed (case_08 0.129 m) ->
  final relaxed (case_08 0.133 m). Unchanged: the graded case_03..08 lean is not packing. Roundtrip fails on both/delivered.
- 019fe10c (66 soft: staggered 12-high liner columns): base FAIL (12 >0.1, center_stock_06 0.209 m) -> final FAIL (10,
  stock_1_04 0.168 m): columns lean 0.05-0.17 m, no blasts; was failing on base before (cloth NOTES: 3/3 dev, 2/2 base).
Regressions (passing soft scenes, base -> final, all still pass at the same tier):
- 019fe632 strict 0.065 -> strict 0.043 m; 02b365f2 strict 0.0025 -> 0.0027 m; EM1-0071 strict 0.011 -> 0.0013 m
  (its 2 sponges overlapped 0.87 mm in RSS at the engine-default smoothing; 0.040 mm now); GX094850 strict 0.0014 ->
  0.0013 m; 8e3d47c6 strict 0.017 -> 0.023 m; GX084850 strict 0.00175 -> 0.00175 m.
  Roundtrip on finals: ok for 02b365f2, EM1-0071, GX084850, 41e69f66, 019fe10c, 019fe9aa; fails identically to the
  delivered roundtrip.json for 019fe632 (supply_d_shell_05 0.0469 m), GX094850 (finger 0.0254 m), 7ea35b0d, GX011122;
  8e3d47c6 timed out (900 s) on final, no delivered roundtrip.json to compare.
RSS (100 steps after build, probe.py): all finite; worst drift 019fe9aa 1.19 mm (cap 1e-4) vs 1.67 mm base.

## Deploy plan (needs the user's OK; not done)
1. Back up: shared robosimstudio/robosimstudio/engines/superdex/bridge.py -> bridge.py.bak_softsmooth1107 (81e941fa),
   robosimstudio_materials/soft.py -> soft.py.bak_softsmooth1107 (ee327288), rss_isaac_export/usd_export.py ->
   usd_export.py.bak_softinset1107 (907226d6). Check the md5s still match base/md5.txt first (another lane may have
   deployed: the cloth exporter patch 01 also edits usd_export.py around _deformable_offsets -> merge by hand, keep its
   surface-piece rest fit, and let this patch's volume fit win for TetMesh pieces).
2. Copy patches/files/{bridge.py,soft.py} and {usd_export.py,soft_inset.py} in (md5 patches/files.md5).
3. Effect on existing scenes: the exporter part needs only a RE-EXPORT (it rebuilds the twin in RSS at export time; no
   twin edits). The bridge part changes RSS physics for soft bodies sharing a world with other deformables, so live pages
   and re-exports pick it up on their next build; no scene.py rebuild is needed. Delivered isaac/ folders stay as they
   are until re-exported. Candidates: the 55 delivered twins using rss.sponge (list in the session scratchpad
   foam_dev/sponge_scenes.txt), first the ones with soft-soft stacks (019fe9aa, GX011122, 41e69f66, 7ea35b0d, 019fe10c).
4. 019fe9aa still needs a twin fix (not library): stack the pads in contact (the 8.2 mm pitch + 2.3 mm threshold
   "repair" does nothing but drop pads 2.2 mm per layer and risks tunnelling), move the near stack out of the static
   stack_shell_support, and the cloth lane's surface-deformable fit for the printed_work_cover under the stacks.
Rollback: copy the .bak files back.
