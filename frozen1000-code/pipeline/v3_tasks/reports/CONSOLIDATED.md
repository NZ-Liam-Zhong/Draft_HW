# CONSOLIDATED v3 rewrite (frozen-1000)

Outputs: `rewrite/out/<sid>/task.json` (untouched, 1000/1000; 95 egoinfinity scenes are stored under the bare hash dir), respelled: `rewrite/v3/<sid>/task.json` (named by the all_dirs sid), index `rewrite/v3_index.tsv`.

## Totals (1000 scenes)
- CORE 3023, DETAIL 4286, PROCESS 343 checks.
- not-modelled labels: 366 total, by kind: fold/flap/roll/tuck 74, seal/zip 65, power/charging/sound state 65, wipe/clean 59, other 49, adhesion/peel 18, tension/band/string 13, machining/weighing/inspect 8, wrap 8, marking/stamping 7.
- Raw label counts: power_state 40, wipe 32, seal 20, flap_fold 20, zip_seal 14, wipe effect 10, bag_seal 9, band_tension 7, power/charging state 6, printer_sleep_power_state 5, wrap 4, seal/fold  effect 4, carton_end_flap_fold 3, mailer_flap_fold 3, label adhesion 3, carton_flap_fold_tuck 2, plastic_wrap 2, end_flap_fold 2, pouch_fold 2, charging_power 2, adhesion 2, marking 2, film_peel 2, peel protective film 2, pouch seal 2 (+ tail in v3_index.tsv).

## Lint (rewrite/tools/lint.py)
Checks: valid JSON, every check has a measure, no history measure in CORE (ever_state, sequence, joint_cycles, one_at_a_time, held_*, tool/wipe/contact, hands_clear, speed), names exist as text in the scene's twin/task.json, twin/scene.py, isaac/manifest.json (doab/task_rss.json if present); NEEDS_* placeholders skipped; free-text args skipped.
- out/ (as written by the batches): {"unknown_name": 2}
- v3/ (after respell): {"unknown_name": 6}
- v3 lint found 6 unknown names; 3 were fixed afterwards by hand (efef5552 side_of range reverted to NEEDS_MEASURE:side_of; GX011133 and Video_c5e968 count groups now explicit item lists; not re-linted). Remaining 3: EM1-0334 L2 height args `lowest_collision_point`/`support_top` (keyword args, not names, false positives in out/ too) and eval_3__GX011574_5ebbae78be99 CORE `on` with prim path `/World/asset_0079/authored/base_link` not found as text in that scene's files (human check).
- Details in `rewrite/lint_out.json`, `rewrite/lint_v3.json`. Name check is substring-in-text, so it confirms presence, not that it is a prim.
- Coverage: 1000/1000 sids in all_dirs.txt have an output.

## Respell (respell_v3.py + rewrite/tools/respell_all.py)
respell_v3.py handles only count{group,sub_check}, apart, side_of, on, joint_closed. The batches wrote ~40 different count arg shapes, so tools/respell_all.py first normalises the unambiguous shapes (items/within, of/members/target, items/region, group/inside, group/on, sub_check str or dict, state -> mechanism_state, near/max_dist -> distance) into respell_v3's input form, then calls it. Count with `fraction: true` becomes measure `fraction`. Interim/permutation-tolerant side fields are dropped when the count is respelled (the originals stay in out/).
- Respelled: see respell_report.json; scenes with at least one un-respelled CORE/DETAIL check: 233.
- Not respelled (left as NEEDS_MEASURE, count of checks): core:count 215, core:mated_pose 58, core:closed 3, core:outside 3, core:apart 3, core:threaded 2, core:flipped 2, core:beside 2, detail:aligned 1, core:stacked 1, detail:hung_on 1, core:on_support 1, core:unmoved 1, core:near 1.
- Main causes of left `count`: per-pair containment (pairs), region lists / "any of" targets / ranges as target, extra clauses (upright_min, one_per_*, tilt), sub_check string forms the parser rejects. mated_pose (58) has no v3 measure.
- Level2 (PROCESS) NEEDS_MEASURE:* are not measured by the grader; respell_v3.py does not touch them.

## Rule (f) fix
EM1-1358: CORE `on(dustpan, marble_table)` moved to DETAIL (holds at start); its count hand-respelled to `count prefix tissue_ n_items 3, containment(dustpan_inside) >= 0.8` (soft point share). Only v3/ changed.

## Lists
- NO_CORE / no measurable CORE after respell (90; incl. 23 with zero CORE checks): see v3_index.tsv flags `CORE_EMPTY` / `NO_MEASURABLE_CORE`.
- CORE empty after respelling (23):
- caryx__EM1-0306
- caryx__EM1-0334
- caryx__EM1-0770
- caryx__EM1-0778
- caryx__EM1-0785
- caryx__EM1-0796
- egoinfinity__45889e3c4f184b02a632ef3b4188d586
- egoinfinity__GX011063_16f57b0b922d
- egoinfinity__GX011127_cac55dfd2113
- egoinfinity__GX011187_3a3f68cfc2e6
- egoinfinity__GX015697_8fe147ec2de3
- egoinfinity__GX020817_9579b9b8607c
- egoinfinity__raw_2cfc8bb3043a
- openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201
- openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_3__t0139
- openaoe__raw_019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0128
- openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_2__t0270
- openaoe__raw_019feeb8-5ac4-4bd5-bd56-128096b1d31c_seg_4
- openaoe__raw_019ff185-3656-4f8a-984e-3c1a16f347f4_seg_1__t0000
- openaoe__raw_019ff3d6-d804-40b4-a923-9a79736ffbd7_seg_4__t0125
- openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_2__t0175
- openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_3__t0000
- reka__629b69c2-e80f-4a54-b5f3-bf68a4bf8be3__t0037
- CORE with only unrespelled NEEDS_MEASURE checks (67): flag NO_MEASURABLE_CORE in v3_index.tsv.
- NEEDS_NAME scenes (20):
- egoinfinity__2e22c742133f4828a66e53838d0c9179
- egoinfinity__9b910aa3bfdd482faac19d53429aa36a
- egoinfinity__c1026f6a5784477bac6d6815ca2d7899
- egoinfinity__f800d4558dfd452bad1938d3369523c0
- egoinfinity__raw_2e8000cd4348
- egoinfinity__Video_e9676a18c09e
- egoinfinity__Video_f5ba7223ceb2
- eval_1__0a8734b471044db199b502995367ee52
- eval_3__GX011574_5ebbae78be99
- openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1
- openaoe__raw_019fd608-9b20-4cec-8d24-fb8eb8ff32f7_seg_1__t0000
- openaoe__raw_019fd6d4-779d-4347-8ec0-410a9b04e99a_seg_1__t0118
- openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0000
- openaoe__raw_019fee4a-12f2-4d29-a750-6c82ce01452b_seg_3__t0102
- openaoe__raw_019fefaf-fce5-4be5-991c-0d494d8c75c7_seg_1__t0218
- openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_2__t0160
- openaoe__raw_019ff440-22b1-4e56-91d1-a9afb8d8f89a_seg_4
- openaoe__raw_019ff92a-1f97-468a-9847-5339f366f884_seg_1__t0133
- reka__3e9e20dd-a053-4cd4-bef6-4650f7122d44
- reka__71471c9a-f8aa-42ec-a247-4f3a2dae7c5b__t0037
- Scenes with leftover CORE NEEDS_MEASURE (231): flag `CORE_NEEDS_MEASURE:n` in v3_index.tsv.

## Scenes flagged for human attention (verbatim from the batch reports; ids are the reports' truncations)

### batch 00
- `egoinfinity__45889e3c…` (drill press): the end-state checks already hold at the start, and the machining isn't modelled. It has no CORE check, only PROCESS ones.
- `egoinfinity__016591a6…`: "prepare a red pencil bundle" can't be measured, so it has no CORE check.
- `egoinfinity__10eff463…`: there is no region for "set the old cartridge on the ledge".
- `egoinfinity__2e22c742…`, `__54e41b59…`, `__59e417b6…`: no closure checks for the tray and front door, so I added two `joint_closed` entries each as `NEEDS_MEASURE` with guessed joint names.
- `caryx__EM1-1065` and `caryx__EM1-1076`: "cable still connected" has no measure.
- `caryx__EM1-1129`: I moved the "leave the other adapters inserted" clause to DETAIL per v3. Under v2 it would have stayed CORE, so you may want to overrule me.
- `egoinfinity__34735…` (hangtags): I treated the rubber-band binding as wrapping, so its `encircles` check is DETAIL. `3cf90ff9` and `61ffc4dc` have a hair tie around a card, which I treated as physical and added as a CORE `encircles` check.
- The 3 printer scenes and a few others contain guessed names or regions, marked "to confirm" in their notes. `caryx__EM1-0357` and `-0366` (camera lens-up) use `upright` with an assumed local +z axis.
- I set "upright" to ≥0.9 (about 25°) wherever the instruction names it. The existing grader semantics for soft pouches and bags may not measure that.

### batch 00_fix
- **NO_CORE (7):**
  - Six round trips: `caryx__EM1-0306`, `0334`, `0770`, `0778`, `0785` and `0796`.
  - `egoinfinity__45889e3c` (drill press). Bore machining is not modelled, so nothing is left to gate.
- **NEEDS_NAME:** `egoinfinity__2e22c742`. It has no `printer` object, only `printer_housing`. I could not tell which of `drawer_slide` or `lower_slide_N` is the first tray, or whether `door_hinge` is the front door.
- **Unmeasurable clauses:**
  - `EM1-1065` and `EM1-1076`: "cable still connected".
  - `egoinfinity__44184bd0` (tag sorting): removing the string and label from `tag_10`.
  - `mated_pose` applies to `EM1-0770`'s round trip and to `00be8c5b`, `45867f5c`, `17877abc`, `2cfa0172`, `34ab3bde` and `49c4b4d9`.
- **Check conventions:** `2dc16d71` and the printer scenes use inconsistent hinge sign conventions per scene. Please sanity-check the closed values.

### batch 01
- **9b91, c1026f6a:** "close the cassette/drawer/cover" has no usable joint. I wrote `NEEDS_NAME` placeholders (9b91: cassette has no joint in the manifest; c102: arg names for `/Asset/paper_tray_1` and `/Asset/front_cover` are unconfirmed). 9b91 has 1 placeholder, c102 has 2.
- **b972174a:** the per-compartment "5 each" has no region names, so it's `NEEDS_NAME`; the total count of 17 is kept.
- **a583c548:** "lift and align the front panel for insertion" has no target pose.
- **8be6936c:** "roll the bag closed" is not modelled, and "sort and weigh" is ambiguous.
- **916b2e03:** "begin inserting ten more" has no gating target, and "close box 1" has no check.
- **8b05e381:** the hangtag row semantics ("far left", "left end") rest on `side_of`.
- **93f66181:** "strings at the top" is unmeasured.
- **94b35784:** "flush beside" is only approximated by distance plus `side_of`.
- **6e9caff2:** the rice amount is unspecified; I kept the original ≥5% check.
- **e0c9e555, 9502d061:** the pins-on-card clip and band-around-stack are proxied by containment.
- **63eb4b3d:** the pin clamp is only a proximity proxy.
- **e819b4ff:** I added an `encircles` check for the string on a guess that the string supports it.

### batch 02
- **Cardboard flaps:** these carton and box scenes have a rigid flap hinge in the twin, but I treated "close/fold/tuck flaps" as not modelled and moved the hinge to DETAIL. They need a ruling on whether the hinge should be CORE instead.
  - `e943303a…`, `ef29e1f3…`, `febb2c4b…`
  - `GX011421`, `GX011422`
  - `GX011206`, `GX011216`
  - `GX011111`, `GX011112`, `GX011115`, `GX011116`, `GX011117`, `GX011109`, `GX011136`
  - `GX011110`, where only the lid hinge stays CORE
- **Ambiguous instructions:**
  - `GX011275`: lift-only task, so the `count` of rods above height 1.01 is really a held pose and may belong in PROCESS.
  - `GX011295`: "corresponding engine block" is ambiguous, so I accepted either pan-to-engine assignment.
  - `GX011212`: wrap, latch and measure have no accumulator, so they are not gated.
- **Guessed thresholds:**
  - `GX011106`: the "beside" check uses 0.25 m.
  - Mated-pose distances of 0.05–0.12 m in the head/attachment, adapter/outlet and connector/gun scenes carry a "calibrate" note.
  - `GX011148`: the 1.0 rad lid-open threshold is my own choice.
- **Weak against the negative control** (new CORE check starts near passing):
  - `GX011092`: the start distance of the cover-removal check is unverified.
  - `GX011145`: the first wristband already starts on the mat.
  - Door-closed checks that hold at the start, kept because the instruction names them: `GX011309`, `GX011477`, `GX011453`.
  - `fe5f0e5e…`: broom on table, kept under pilot correction (b).
- **Not named by item:** `GX011110` names carton_4 and carton_1, so it is not permutation-tolerant.
- **Twins not ready** (per the original notes): `GX011415`, `GX011421`, `GX011472`.
- **Gaps with no CORE check:** sleeve-over-cap in `ed17ffdc…`, pin-clip-on-card in `ef6fe8df…`, and liner-inside-rim in `ea83fcee…`.

### batch 03
- raw_2e8000cd4348: "without detaching any component" needs component names.
- GX015697, GX020817, raw_2cfc8bb3043a: NO_CORE.
- Close tray, drawer or cover is unchecked in 7 printer scenes: Video_1a85, 244f, 2ea3, 99e5, 9eba, b0dc, 32d3.
- Placement or separation is unmeasured in some stool/table disassembly scenes. These are listed in the TSV's missing column: Video_0d4e, 10a0, 1dda, 3ee9, 5192, 7f5d, 8417, 626e, 5af7, 8c32, a860.
- GX011587: press cycling has no check name, so it is not expressed.
- Thresholds are still video-derived in some separation checks. GX011526 adds a pad-on-bottle distance of 0.1 m as a meaning tolerance, and raw_f04b swaps its tool-in-case distance for a count of containment in `tool_case`.
- Judgement calls to review: named-but-already-true closing checks (trays, drawers, covers; GX011566's jigsaw-on-bench) were kept CORE as qualifiers per rules (b) and (f).

### batch 04
- **Missing names (`NEEDS_NAME`):** these scenes have a CORE outcome with no usable region or joint name, so I flagged it instead of guessing.
  - Table or desk region for hardware: `bb15a8926986`, `bf036a05b465`, `d64d8e6b8aa6`, `ea8a915eea9f`, `f6fe3701c544`, `f8a56768d6de` (all `egoinfinity__Video_` prefix).
  - Toner-bay region or drawer joint: `e32e6641f94e`, `e9676a18c09e`, `f5ba7223ceb2`.
  - Per-compartment regions: `eval_1__0a8734b471044db199b502995367ee52`.
  - `eval_1__b786b02b7140455399d4c08c0adf72cb` is flagged for a similar gap: part 1's "rightmost compartment" has no name of its own.
- **Ambiguous instruction:**
  - `eval_1__c5a56d60b76b446bb2d54b5832b5f32d`: the instruction says 12 spools but the checks cover 10 new ones.
  - `eval_1__a176627b349448d986a061aa612e60ba`: the chips end up held, so the end state is only "off the table".
  - `eval_1__ae1ba99185eb49d1a0503b9f2d95299c`: which tags go to which stack is decided by name.
  - `eval_1__6a56e9ab28b14b029c57a17ddff77969`: "next to the dustpan" has a placeholder threshold, `NEEDS_VALUE`.
  - `eval_1__GX011579_402110b7df75`: five of the original checks (7–11), which use raw prim paths, have unclear meaning. I kept them as DETAIL.
- **Printers (`ed2a305838d7`, `f0cf6e1afc2a`, `e32e6641f94e`, `e9676a18c09e`, `df8655086bac`):** I kept the cover and drawer closure checks as CORE because the instruction names them. They already hold at the start.
**Not modelled:** printer sleep and power state, band tension, strings tied together, chip crumbs.
**Method notes:**
- 41 eval scenes have no `task.json` or `task_rss.json`, so I converted their `task_definition.json` predicates into checks.
- I added `tools/`-style helpers in `b04/`: `ev.py` and `build2.py` handle all three source formats, and `lint2.py` is the lint.

### batch 05
- **NO_CORE:** `openaoe…53a-7188…t0201` (wipe/clean not modelled; the battery-reseat check already holds at start).
- **Ambiguous instruction:**
  - `eval_4__1e6e342c…`: the instruction is "pick up camera, adjust bowl", and only the bowl stays on the tabletop gates.
  - `eval_3__GX011070…`: "adjust the destination box" is vague, so I used box-on-floor.
- **NEEDS_NAME:**
  - `eval_3__GX011574…`: `box_stack` has no bound prim.
  - `openaoe…0d89…t0123`: screw mechanism names for the three loosened screws.
  - `openaoe…5235…seg_1`: not applicable; see `…53b…t0043` for the hinge joint.
  - `openaoe…53b…t0043`: hinge joint.
  - `openaoe…53e…`: device flip axis.
  - `openaoe…ccd4ef`: face-up axis, and no check for the speaker wire connection.
- **Named outcome with no usable CORE** (the state holds at start, rule f):
  - `holoassist R150` (side cover and card reseat)
  - `holoassist R205` (panel closed)
  - `eval_4__07fba252` (mug back on table)
  - `z113` (no on-workbench check)
  - `z028` (Allen key tool not named in the checks)
- **Inferred, please verify:**
  - `eval_2__15510f07`: which devices are cylinders versus rectangular is inferred from check order.
  - `openaoe…540…` and `…53f…t0000`: flip axes are assumed.
  - `…53f…t0201`: the 0.12 m swab-beside-screwdriver threshold is my choice.
  - `eval_3__662fb483`: the inside-bowl region is only ±3.5 cm wide.
  - `eval_4__59e0c36b`: the only CORE is "towel rests on table", which may already hold at start.
- **Not checked:** I did not check start-state truth for the native "upright" checks; they qualify the placement check.

### batch 06
- #11: the "loosen fasteners" outcome has no mechanism or name in the scene (see name check).
- #17 (`019fd64d-…_seg_4`): which object is "the black inner frame" is unclear. I used `phone_housing` on `work_box`, and the old `rear_cover` check went to DETAIL.
- #50 (`019fdba4-…`): the laptop `lid_hinge` starts at q=−1.765. I assumed larger q means open and set the check to ≥ −1.0. The sign is unverified.
- #59 (`019fdf12-…`): I assumed the tool case is closed at `lid_hinge` ≤ 0.1 rad. The sign is unverified.
- #48 (`019fdb5a-…`): I added `upright laptop ≤ −0.9` for "bottom-up". This assumes the laptop's z axis points up when it is top-up.
- #71 (`019fe07a-…`): the instruction says "the desk", but the scene has `desk_left` and `desk_right`. I used `desk_left`.
- #18: I changed the internal screw check from `== threaded` to `== loose`, since the instruction says to loosen it.
- #1, #2, #46, #54: these depend on `count` or `side_of`, which don't exist yet, so they can't gate until those measures are built.
- #59, #60: the new thresholds I added (case-closed angle for #59, 0.05 m bit-to-case for #60) are guesses and need checking.
**Not modelled** (labels written to `not_modelled`): wipe or clean (#3, 13, 17, 36, 48, 49, 54, 71), pouch seal (#57), folding carton flaps (#31), peeling film or backing (#5, 20, 35), adhesion (#5), loop or wrap tightness (#5, 6), thread torque (#2).

### batch 07
- **NO_CORE (2):** nothing modelled gates in these, so they may be "not ready".
  - `…16c-3198…_seg_1__t0128`: open the pen package. No package mechanism exists in the scene (NEEDS_NAME), and the inspect step is PROCESS.
  - `…71c-3f9c…_seg_2__t0270`: knob, test-fit, lift and inspect are all PROCESS.
- **Main outcome with no check:**
  - Scene 23 (`…5b7…_t0251`): "press the keyboard assembly together".
  - Scene 31 (`…630-6b8f…_seg_6`): "move the stack toward the bench edge".
  - Scene 36 (`…684…_t0000`): "screen frame beside the phone". Only the exact video slot exists, so it is DETAIL.
  - Scene 41 (`…6f9…_t0142`): "quarter turn of the device".
  - Scene 48 (`…9a6…_t0208`): "tighten the cover screw". There is no screw mechanism in the manifest (NEEDS_NAME), so a screw_1 distance stands in as the CORE check.
- **Judgement calls to confirm:**
  - Scene 0: film removal is kept as CORE, because the fold is not modelled.
  - Scene 10: carton flap joints are DETAIL only, because flap folding is treated as not modelled.
  - "On the left" or "beside the pile" is checked only by distance to a nearby object in scenes 1, 6 and 22.
**Caveats:**
- Original tolerances were kept, so rigid-in-container checks still test only the object origin.
- The only value I changed is upright in scene 68, relaxed from 0.98 to 0.9063 (25°).

### batch 08
- `feeb8-5ac4…seg_4`: press then pull off, so the end state equals the start.
- `ff39f`: "refasten the selected screws" doesn't say which ones.
- `feff3…t0027`: the check names (`right_lower_case` vs `left_mat`) don't match "stack the mats on the left".
- `feff3…t0000`: "adjust the stack" is unspecified.
- `fefc8`: "adjust the switch" is unspecified.
- `fefd2`: "adjust the key assembly" is unspecified.
- `feb95…t0000`: only 1 of 15 unused cards had a check.
- `febea…seg_4__t0257`: "replace the parts tray" has no check.
- `ff3d6…seg_3__t0256`: "set the cover down" has no check.
- `ff0a1-0191`: "secure the ghost's pins" has no defined outcome.
- `ff426`: the bit install and remove ends at the start state.
- `ff073`: which side counts as "right" is unclear.
- `ff07c`: "return the tool to the table" is only checked as distance to `green_box`.
- `fef0d` and `fef5a`: "turn over" needs `NEEDS_MEASURE:flipped`.

### batch 09
- **Case closed** (`4f3`, `656`, `66d`): I wrote "closed" as `lid_hinge ≥ -0.17` (about 10°), assuming opening is negative. Please confirm the sign.
- **Carried-over nut** (`…ff620`): "carry the nut over the tray" is kept as nut-in-tray, though carrying would otherwise be PROCESS.
- **Handset beside phone** (`…ff64a`): the `beside` check has no interim, because the original measures separation.
- **Count from the video** (`reka__efa05883…`): the 7 inserted contacts come from the video; the instruction gives no count.
- **Unmeasured named outcomes** (listed in the TSV): turn-over and orientation clauses, gather-into-central-pile, spread rings, and unplaced items. Examples are `…ff4ae`, `…ff613_t0116`, `…ffb05` and `reka__10fd8fae`.
- **Start-true reinstall/tighten clauses** (`…ff59c`, `…ff59e`, `…ff52d`): demoted to DETAIL under rule f.
- **Per-cavity interim only** (`reka__0b49f28c` carrier cavities): not permutation-tolerant.
- **Left/right placement** (`…ff440` tissue, `…ff582`, `…ff50b_t0196`): the region is assumed to be on the correct side, or the `side_of` check is NEEDS_MEASURE.
