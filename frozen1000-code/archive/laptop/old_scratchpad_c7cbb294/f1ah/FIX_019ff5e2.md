# 019ff5e2 seg_2 fix (fixer1q twin, film re-export; staged by fixer1ah, 2026-11-14)
Row: "The device could not be settled inside the closed bag within the 3 level1 runs." (L1 2/5 on the shipped export.)
Twin = twin_w86 (fixer1q, gs://.../film_reexport/fixer1q/<sid>/twin; scene.py sha in VERIFY.json):
- capacity precedent: pe_bag 0.130x0.073 -> 0.130x0.086 m (source t=78 s: bag width / device length 1.09); cells, film, seal unchanged.
- seal_closed moved UNCHANGED to task.json level2_checks_fixer2[seal_closed] + native_coverage_fixer2 (user ruling 2026-11-13: a seal
  that will not close in Isaac with the real film goes to Level 2; film folds are Level 2). Never dropped.
Root cause of the 47 mm label distance (fixer1ae/1ag): the exporter welded the stuck=False adhesive_label beside the device with 7
contact-adhesion bonds. Film agent re-export with the fold rule (RSS_FR_REST_BEND auto) and the fr_loosetape hook (stuck=False tape
bonds not exported: the label starts loose, as the twin and its REPORT state). Export: film_reexport/out/<sid>/isaac, scene.usda
de5c1cc6, ACCEPTED 2026-11-14T01:52Z (rest ok: 0 rigid over tol, max drift 14.7 mm, deformables ok; bag drop test on_top).
Goal: ref_doab/goal.json = the scene's doability L1 goal (pe_bag, red_device, adhesive_label, device_lanyard poses; pe_bag_seal
closed), unchanged.
L1 (standalone level1.py on the released bundle, twin_w86, Release M: level1 242f62f7, doab_eval 9187b244): PASS 5/5, stable,
finite; containment device/lanyard in bag 1.0, device/bag in tray 1.0, label-device distance 12.6 mm <= 15 mm.
