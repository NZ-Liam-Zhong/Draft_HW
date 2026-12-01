# Fixer 1zb STATE (2026-11-14 ~08:30Z). Deploy owner of: robosimstudio library (mechanisms, entity, materials), rss_isaac_export
# (usd_export.py, roundtrip.py, crease*.py, ...), isaac_doab/level2/mech_runtime.py. Successor of 1z (aa8a0168c24cefe1f). OWNERS.md row says fixer 1zb.
Running log with every request, path and decision: scratchpad/fx1zb/notes.txt (read it). Older background: fx1z/STATE_1z.md, fx1r/STATE_1r.md, fx7/STATE_7b.md.

## HOW TO DEPLOY (rules)
- RULE (coordinator 2026-11-15): after EVERY L2 deploy (isaac_doab/level2/*, level2gap/*) send l2op a NOTE so it rebuilds the pinned
  L2 pool toolkit: ~/rss_coordinator/tools/agentctl.sh send l4b l2op "<file> <md5> live, rebuild l2tk". vm_sync SHARED (shared_deploy.py) now
  includes all level2gap/* and level2/* files (34 total; backup shared_deploy.py.bak_<ts>).
- Only from the LAPTOP: python3 scratchpad/deploy/shared_deploy.py deploy --file <rel to ~/rss> --src <file> --base <md5-8|absent> --owner fixer1zb --vms all [--note ..]
  (bucket ops go via ssh to l4d; from a VM it fails "LOCKED {'raw': ''}"). Gated files (mech_runtime.py, level1/doab_eval/...) need
  gs://rss-frozen1000-sync/deploy/tests/<md5>.json (pass, n_cases>=20) -- evaluator 2 (a7f35667289a6af98) runs the suite on l4i (I don't use l4i).
- Every library/exporter change: rebuilt + compared on the affected real scenes (all if <=30) + failing-then-passing test + one-paragraph plain user summary.
- RULE (coordinator): every exporter deploy summary NAMES WHO RE-EXPORTS THE AFFECTED SCENES. Default: film agent ae01b5308bd9551b6 (its fleet pipe re-exports,
  gates, publishes ACCEPTED in film_reexport/out/<sid>/; release agent a9a5d1626ca41b2b5 releases to NAS; re-score svc stages NAS -> to_gcp). Appending IDs to
  fx1r/reexported_scenes.txt alone does NOTHING (that is how the 03:47Z screw fix never reached the bundles).
- Kill by PID only, filtered to own paths (f1z/...). No pkill. <=2 jobs/VM (l4h, l4f; film agent keeps 2 Isaac slots free for me on l4h). No l4i.
- Helper: scratchpad/vm.sh <vm> '<cmd>'. Comparison harness: ~/rss/fixes/fixv.py run DIR after --reexport --goal G (FIX_PYPATH=<proto dir with rss_isaac_export/>).
  NB fixv deletes twin_info.json and caps measure_start/L1 at 1500 s; scenes needing a pose-map build (019fe12e) need >=2400 s.

## LIVE NOW (fleet; l4m UNREACHABLE since ~06:00Z -- skipped by every deploy)
- usd_export.py b55b3531 (= screw split-weld 01271686 + joint-limit clamp bc00902d + button springs). roundtrip.py 3f7e7c80.
- crease.py 9ee9c714 + crease_runtime.py 4309f358 (NEW files, deployed 07:04Z, inert until usd_export e967b220 + level1 a7e271c4).
- mech_runtime.py b6e9b150. Backups on VMs: .bak_<old md5> for every deploy.

## VM AGENT REQUESTS
Agents on l4k, l4b, l4g, l4j write REQUESTs to ~/rss/agents/<name>/OUT.md. Check them: `vm.sh l4k 'grep -n -A15 REQUEST ~/rss/agents/*/OUT.md'`.
At 08:30Z: l4k f7d has a REQUEST for me (volbind, item 7 below); l4k f7e (no request yet); l4b l2op (REQUEST, not addressed to me); l4g/l4j none.

## DEPLOY QUEUE (coordinator order)
1. CREASE (7b's package; 7b stopped -- I am the collector). Exporter half: fx1zb/crease_rb/usd_export.py e967b220 (= b55b3531 + fx7b/crease_pkg/crease_usd_export.diff;
   diff reproduces 7b's file 25b69429). Evidence: fx7b/evidence/crease_comparison.json (72: 14 creasing all "same", 0 worse) + my real re-export cmp7 on l4f
   ~/rss/fixes/f1z/cmp7 (GX011116 3 sheets, raw_7543 5 sheets [gates flaky: packing_tape], GX011187 0 [yield 0 = elastic, correct], 019fd6be 0: all not worse;
   019fe12e running gates-only via f1z/fe12_new.sh -> cmp7/<sid>/gates.txt; 7b's OK condition: not worse than shipped gates; precheck says no hinge yields).
   GATE: evaluator 2's Q run on l4i started 07:51Z (level1 a7e271c4 + doab_eval 9aaf819a + my runtime), cases crease_7543_open110/sub10; result ~09:05Z.
   ON PASS: deploy usd_export --base b55b3531 --src fx1zb/crease_rb/usd_export.py; evaluator deploys doab_eval Q + level1 a7e271c4 right after.
   THEN: md5s to fixer 6b (a7e34e100003c6a3b: GX011116 L1 + raw_7543 rerun) and into fx7/STATE_7b.md; user summary = fx7/STATE_7b.md line 25 draft +
   "re-export: film agent (paper scenes; it rebases its pipe within the hour)". Later: full L1 pair on 019fe12e with >=45 min (copy released twin_info.json).
2. TAPE->STICK. Exporter fx1zb/tape_rb/usd_export.py 5e041afc (on b55b3531; 7b's diff incl. _entity_of + TapeSpec MRO gate). MUST REBASE onto e967b220 after
   crease (both add _spec_is: keep one). Runtime half is inside item 5's runtime (10991b7b). cmp6 (l4h+l4f ~/rss/fixes/f1z/cmp6, summary fx1zb/cmp6_sum.py):
   18+/24 "same"; 2 gates-differ = noise (019fd64d box_tape exported points identical, raw_7543 flaky). Sticks verified: raw_3696 3 (opening, normal +z),
   019fd9b5 1 (opening, normal -z), 019ff5e2 1 (contact, restick). TODO: finish cmp6 (+ 019ff5d7 requeued in l4f f1z/tape_redo.txt), isaac_check x3 on 019fd64d
   both bundles, peel/shear stick_test (fx7b/tape_peel.sh pattern; ~/rss/isaac_doab/level2/stick_test.py) -> send as cases to evaluator 2. Deploy exporter after
   runtime 10991b7b is live. Notify 3d (a649562ab8ab8016a: raw_3696cdb0f993, 019fd9b5 seg_2; goal must set protective_film_screen_assembly: peeled) and 1an
   (aeab6c298422f7c16: 019ff5d7 label; re-seat of the stick bond at goal shape = evaluator 2's apply_goal side, I send stick param names). Re-export: film agent.
3. _SOFT_JOIN COLLISION FILTER (fixer 7c via coordinator, untested): usd_export _soft_join writes the soft<->rigid patch attachment but no collision filter
   (seals do, ~line 1654). Likely cause of 84d6a129 (snap rigid shell vs soft case blow apart). Need failing->passing test on 84d6a129 + compare all soft-join scenes.
4. RECESS/BIT COLLIDERS (coordinator chose library option b): fasteners declared with a drive type (slot/cross/hex) get generated recess hulls; drivers get a bit
   collider; per-twin re-author (a) as fallback. Scan: fx1zb/colscan.py (019fd5fb twin authors collider='aabb' driver + head-only screw_col; others 2-3 hulls; only
   1ddaa has a real hex socket). Comparison must show NO L1/rest change (collision only). Coordinate with L2h (a896b67e2af444aa2) on 1ddaa first. Summary to coordinator.
5. RUNTIME (coordinator list says 15ccd5f0; FINAL candidate is 10991b7b = 15ccd5f0 + 3 diagnostic keys): fx1zb/rt_v2b/level2/mech_runtime.py 10991b7b = v2 c8f0aad7
   (1r: no free-spin wind-out) + 7b tape lines (_Stick peel_law "opening") + host-frame _Screw measures (weld displacement / seat turn / per-step twist relative to
   body a; fixes 1ddaa spontaneous cracks). Test: fx1zb/jolt_test.py (l4h ~/rss/fixes/f1z/jolt; bundle newexp = fresh 1ddaa split-weld export e2b2b80d): at 10 N/1 Nm
   v2b passes all, v2 fails push/tray, b6+shipped bundle fails push/tray; 0.8x crack holds, 1.5x cracks only that screw. In evaluator 2's Q gate (cases rt_jolt_1ddaa_*).
   ORDER: L2h deploys mech_prims 90a24824 (twist fix; I OK'd) FIRST -> deploy mech_runtime --base b6e9b150 --src fx1zb/rt_v2b/level2/mech_runtime.py ->
   L2h watcher l4b screw_requeue2.py (PID 1475062) requeues the 25 provisional screw jobs per scene once runtime != b6e9b150 AND bundle has seated_1 (expect needs_tool).
   06c07aee = will-not-deploy. Known limit: 30 N/0.3 s fling -> 3-7 mm weld lag -> 2 mm pose fallback fires (follow-up: persistence/threshold).
6. FILM MAPPING / REST PUFF (from 7c): not received yet. Evidence pointers in fx7/STATE_7b.md (bec580c8 1af; 39fc7ea2, b9f27076 1ah/1ak; 6dd5c6df film under load 1ak).
7. VOLBIND (from 7d, REQUEST in l4k ~/rss/agents/f7d/OUT.md 08:35Z): each volume TetMesh gets OmniPhysicsDeformablePoseAPI:default purposes=["bindPose"],
   points=restShapePoints (PhysX otherwise rescales rest shape to start extent: GX011128 weight 0.35, GX011151 tube 0.475; also 1al's GX011128 wrist_weight 0.54).
   Exporter diff gs://rss-frozen1000-sync/scratch/f7d/usd_export_volbind.diff (c0e190c0): b55b3531 -> c2b903c0, 10 lines in _volume_deformable + counts
   ["volume_bind_pose"]. Evidence scratch/f7d/ (README, repro/, census/, cmp_results_l4k.jsonl: 10 SAME, 1 BETTER). Level1 half a5d62cb4 -> evaluator 2.
   MERGE with 7e's _volume_deformable edit (898c69ae) and rebase onto whatever is live (crease/tape).
8. MPM REWIND + BAND (from 7e; f7e on l4k): 898c69ae soft-on-soft, GX011574 MPM heap below free tray (library), band pre-strain (fx7b/usd_export_band.py
   _entity_of fix), cloth self-collision. Nothing handed over yet.

## OTHER OPEN ITEMS
- BULK RE-EXPORT (film agent): 188 screw/clamp scenes (fx1zb/reexport_screw_clamp.txt) queued 187 (GX011116 = 6b), pipe efc627af = b55b3531 + soft_contact,
  ~14 slots, ETA ~17-19Z. Check: bundle scene.usda has `def PhysicsJoint "seated_1"`. After crease deploys it rebases; paper scenes exported before -> 2nd pass list.
- GX011187 springs: released 05:58Z (scene.usda ab693169); L2h re-runs its timer groups.
- l4m when back: redeploy everything it missed (shared_deploy status): usd_export, crease*.py, mech_runtime, + coordinator: level2.py bb1f303d, packer isaac_pack_new.py 31400aa0.
- Backlog: axial gear compliance (threaded screw pushed 0.4-1.7 mm by 10-25 N; L2g), soft-vs-rigid penetration (0ebed0ea, 77a9ce61, d678405, 61ffc4dc; 1aj
  a374baa8c392df21c), 6dd5c6df film under load (SuperDex-side; 1ak a5970a00e5cd364ce), snap/seal total-load breaking, 74b66 marginal loose-thread row (fix queue).

## CONTACTS
coordinator = SendMessage "main". Evaluator 2 a7f35667289a6af98 (l4i gates, level1/doab_eval). L2h a896b67e2af444aa2 (Level 2; mech_prims/gap_connector).
L2g aaf61680a6cfa8aa1. Film agent ae01b5308bd9551b6. Release agent a9a5d1626ca41b2b5. 6b a7e34e100003c6a3b. 3d a649562ab8ab8016a. 1an aeab6c298422f7c16.
1ak a5970a00e5cd364ce. 1al ac08a659954ef80bf. 1aj a374baa8c392df21c. 7b a1f0170406004f9d7 (stopped). VM agents f7d/f7e (l4k), l2op (l4b) via OUT.md.
