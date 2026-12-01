# Fixer 7b handoff state (2026-11-14 ~05:30Z). The detailed running log is STATE_7b.md.log_part, next to this file.
Rules carried over:
- Private copies only. Diffs go to the library owner fixer 1zb (a8ad70a3162e5dbd5; 1z aa8a0168c24cefe1f was its predecessor). The level1 owner is evaluator 2 (a7f35667289a6af98).
- Machines: l4g (1–2 jobs) and l4h (slots 6–7; 1z uses 0–5). l4i is RESERVED for gates, so start nothing there. Not l4f, l4j, l4m, l4k or l4e.
- Kill by PID only. ssh hosts: rss-fix-<vm>.asia-southeast1-c.domino-514406.
- Ask the coordinator before any NEW mechanism. Approved so far: crease (paper only), tape→stick (including contact labels), and band pre-strain (fidelity).

## 0. CREASE: DEPLOYED (~08:30Z)
- usd_export e967b220, crease.py 9ee9c714, crease_runtime.py 4309f358, level1 a7e271c4, level2 bb1f303d. l4m is unreachable and still needs level1/level2.
- 6b and the coordinator have been told, and the user summary is sent. Nothing is left for crease except the l4m redeploy, which the owners do.

### (history)
- The package went to 1zb and evaluator 2 at ~05:20Z: fx7b/crease_pkg/ (README.md). The evidence is in fx7b/evidence/crease_comparison.json (combine.py).
- 1zb rebased onto live b55b3531 → candidate e967b220 (crease.py 9ee9c714, crease_runtime.py 4309f358). It is re-exporting raw_7543, GX011116, 019fe12e, GX011187 and 019fd6be as a real check and HOLDS the deploy for my 019fe12e OK. Evaluator 2 has the level1 half as a7e271c4.
- FINAL: 71 of 72 compared (41 full-L1 same, 30 identical by construction), 0 worse (fx7b/evidence/crease_comparison.json). 019fe12e not compared: NOT a hang (evaluator 2). The cmp twin lacked a cached twin_info.json, so the level1 pose-map build (limit DOAB_POSE_MAP_TIMEOUT_S=2400 s) ran past my 25-min timeout. To finish it, rerun with a timeout of 45 min or more on l4g cmp/<sid> (the cache is then written), or copy the released twin_info.json. Orphan PID 2436301 was killed.
  - At ~07:20Z, 1zb was told OK to deploy, conditional on its own e967b220 re-export of 019fe12e not being worse.
  - Evaluator 2 adds a raise-if-marked-but-no-runtime guard (a7e271c4) and gates with 1zb's GX011116 bundle and the raw_7543 pair (paths sent).
- Old pending note: openaoe__raw_019fe12e…seg_3__t0000 was a renamed card_paper scene with 15 sheets.
  - It is running on l4g, lane_fe12.out → cmp/<sid>/{old,on}.
  - The l4h runs died silently after app ready, old run included, so the cause is environmental.
  - When it is done:
    - save its row to evidence/full_l4g_fe12.jsonl and add it to combine.py's file list;
    - if it is not worse, tell 1zb "OK to deploy" (1zb is holding for it).
- After the deploy:
  - get the md5s from 1zb and the evaluator;
  - tell fixer 6b (a7e34e100003c6a3b) for GX011116 and raw_7543ceeac700 (re-run);
  - the L2 hook request was forwarded to L2g (aaf61680a6cfa8aa1, level2.py base 0afc4ab0), L2g DEPLOYED the hook in level2.py bb1f303d on 10/11 VMs (l4m pending);
  - send the coordinator the user summary (below).
- User summary (draft): "Paper and cardboard now keep their folds in Isaac as they do in RoboSimStudio. A flap bent further than the material's yield (14° for cardboard) keeps the bend, minus that springback; a small bend still springs back. Isaac can only take a fold when it loads the scene, so folds already in a scene's start or goal are kept, but folds a robot makes during a Level 2 run do not yet set; that is a post-release item. Checked on 71 scenes (28 fold/flap tasks, 31 other paper and 12 film; a 72nd could not be run because the current Level 1 itself hangs on it): nothing got worse, and 14 scenes really crease at their goal. Film is unchanged by design."

## ORDERED BACKLOG
1. TAPE→STICK: TAKEN OVER BY 1zb (05:40Z). Rebased 5e041afc on b55b3531, in comparison on 24 tape/label scenes; evaluator 2 gates mech_runtime_tape 2b746fb3. I told 1zb to make sure the _entity_of and _spec_is fixes are in. The notes below are for reference.
   - fx7b/usd_export_tape.py (base 61ec8ea4) and fx7b/mech_runtime_tape.py (base b6e9b150, file owner 1zb).
   - Each bonded_<body> attachment of a TapeSpec (class gate; renamed entities such as repair_tape count) becomes an rss stick at /root/Mechanisms/<tape>_<bodyleaf>.
   - Opening law: hold = tack × cell area, break = hold × break_opening, peel_law "opening" along the face normal (entity.normal).
   - Contact law (stuck=False): hold = model attachment stiffness, break = strength × bond area, restick True. This replaces the permanent weld from settle-time bonds (019ff5e2 adhesive_label/red_device).
   - Affected: 3696cdb0f993, 019fd9b5 seg_2 (fixer 3d a649562ab8ab8016a; its goal must set "mechanisms": {"protective_film_screen_assembly": "peeled"}) and 019ff5e2 seg_2, plus the film agent's list (fr_loosetape.py hook, not received yet).
   - Kit on l4g ~/rss/fixes/f7b:
     - tapeproto/ (PROTO for FIX_PYPATH; re-copy the latest fx7b/usd_export_tape.py first);
     - xlane.sh LIST PROTO OUTDIR SLOT (old/new re-export + fixv L1);
     - tape_peel.sh BUNDLE_PARENT (stick_test.py peel and shear, private vs deployed runtime).
   - The first l4i run of 3696 used a broken proto (handle, not entity). Discard it.
   - Deliverables: test, compare all affected scenes, diff to 1zb, summary with the changed-scene count to the coordinator.
2. BAND PRE-STRAIN (approved fidelity fix). fx7b/usd_export_band.py (`_entity_of` fix, untested).
   - Conditions: other rods byte-identical (show it), k and target from EA and stress_free only.
   - Test: l4g band_s1s.sh (fixer 1s rigid-card twin, the 30.04 mm slide) plus the shipped 8b05 new export vs bandcmp/<8b05>/old.
   - Compare: band_family.txt (35) plus 8752272, e1461cff and 347354e9. Notify 6b.
3. FILM MAPPING / REST PUFF family. Find the cause, fix with film still modelled, compare, summarize.
   - bec580c8: puff 33–40 mm (fixer 1af ad534be1c5044eb44; bundles 9068a97c and 790d5b43).
   - 39fc7ea2 pouches flatten and b9f27076 bags slump in Isaac only (fixer 1ah/1ak; l4f ~/rss/fixes1x/<sid>/f1ah/).
   - 6dd5c6df mailers tunnel in RSS itself (fixer 1ak a5970a00e5cd364ce; l4f ~/rss/fixes1x/<sid>/f1ak/{fa..fg}, ~/rss/fixes1x/f1ak_stack.py).
   - Suspect: `_surface_deformable`'s cloth mapping (youngsModulus / surfaceBendStiffness vs shell_young and thickness) and the rest-shape choice.
4. 61ffc4dc soft-surface tunnelling (film through the thin hair_tie_card). film_reexport/out/<sid>/isaac (58021170); goal at l4f ~/rss/fixes1x/<sid>/x1M/goal.json; debug evaluator at ~/rss/fixes1x/f1ah_doabdbg/.
5. 898c69ae soft-on-soft volume settling (soft_overlap_inset ~1 mm per packet, restOffset 1e-4). The bundle copy on l4i f7b/soft/ is read-only; use l4g. Notify 6b.
6. GX011574: an RSS LIBRARY defect. An MPM heap is below a FREE hollow_tray already at build, while static is fine (l4g ~/rss/fixes/f1s/tray). Start in robosimstudio_materials/mpm (containers) and the free-body collider. Notify 6b.
7. Cloth self-collision (04e8f42b, dde3410a); 0ebed0ea static-mesh-tray fall-through (scratchpad/f1g/STATE_1y.md); MuJoCo arena (019fe40d, low).
- Springs: handed to 1z/1zb.
- A known gap that is NOT built: the library RodSpec.stress_free bend pre-shape (exported bend drives target the start pose).
