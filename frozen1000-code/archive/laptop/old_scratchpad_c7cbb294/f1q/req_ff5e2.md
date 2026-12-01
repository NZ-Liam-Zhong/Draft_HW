openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 - flat-rest film re-export request (fixer1q, 2026-11-13)
Twin: gs://rss-frozen1000-sync/film_reexport/fixer1q/openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2/twin/ (full twin dir)
= fixer1n's twin_l2 (the shipped twin + pe_bag_seal check moved to Level 2; scene.py md5 cd17a92c, identical to the shipped scene.py) plus one change:
  scene.py: sleeve() takes an optional size; ONLY pe_bag (the task bag) changes: size (.130,.073) -> (.130,.086), i.e. width 73 -> 86 mm.
  cells (13,8), lip .013, lip_angle .15, PE material, pose unchanged. Stock and tray sleeves unchanged.
Why: capacity precedent (as 2dc16d71 / 91ab9c25). isaac_pack cannot tent the 55 mm-wide interior over the device (37 mm wide, 16 mm tall)
  plus its lanyard beside it (tent -5.90 mm vs red_device; the lanyard falls outside the interior).
Source measurement (ref/t078.00.jpg, finished packages on the table, e.g. crop x 980-1520, y 800-1080): bag width / device length = 175 px / 160 px = 1.09,
  so with the twin's 78 mm device the bag is ~85 mm wide (+-8 mm). The device and its coiled lanyard lie side by side inside it. The visible bag length
  (~110 mm + folded mouth) agrees with 130 mm within the uncertainty, so the length is kept.
Wanted: flat rest (same film pipeline as the current ACCEPTED out/<sid>/isaac), to film_reexport/out/<sid>/ when accepted.
