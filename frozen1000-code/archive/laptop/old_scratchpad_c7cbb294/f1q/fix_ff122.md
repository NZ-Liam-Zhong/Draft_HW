openaoe__raw_019ff122-b314-4e54-9e71-e3818f6659e0_seg_1__t0000: the only check moved to Level 2 (held clause); Level 1 NOT APPLICABLE (fixer1q, 2026-11-13).

Evidence: in the clip (ref/t022.00.jpg, ref/t029.96.jpg) the bundle is never resting partly inserted. At the end of the clip (29.96 s), the left hand holds
the sleeve upright in the air and the right hand holds the bundle with its ends partly inside. The task final_state agrees: "The sleeve and bundle remain held".
So no resting Level-1 goal (partial insertion with no hand) exists in the source.
Ruling (coordinator 2026-11-13, user rule: held clauses go to Level 2): the only success check, containment(gather_bundle, packing_sleeve) >= 0.15
(hold 0.5 s), is moved UNCHANGED into level2_checks_fixer2[held_inserted] (clause: "The leading part of the bundle is inside packing_sleeve...").
It is not dropped or weakened. native_coverage_fixer2 records the split. success.checks is now empty, so the scene's Level 1 is NOT APPLICABLE
(existing class l1_not_applicable; reason: held clause only).
Change: staged_twin/task.json only (DIFF.patch); scene.py and the scene bundle are unchanged. No goal is staged.
