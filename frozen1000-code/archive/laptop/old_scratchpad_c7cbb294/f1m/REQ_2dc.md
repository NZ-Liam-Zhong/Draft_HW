egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f - flat-rest film re-export request (fixer1m, 2026-11-13)
Twin: gs://rss-frozen1000-sync/film_reexport/fixer1m/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f/twin/ (full twin dir)
= the staged twin (fixes_staged/<sid>/staged_twin; scene.py md5 22e084f6) plus one change:
  zip_bag_1 and zip_bag_2 (one loop in scene.py): rss.bag size (.10,.075) -> (.10,.095), i.e. depth 75 -> 95 mm;
  cells (12,9), lip .01, film material, positions unchanged. task.json: one notes sentence only.
Why: capacity precedent (as 91ab9c25). isaac_pack cannot wrap the 52x48x13.5 mm closed case in the 92x58 mm interior
  (tent -0.86 mm vs case_1). Source t=19.5-21 s: a closed case hangs inside a zip bag about two case sizes deep and wide
  (~95-100 mm deep, ~105-120 mm at the mouth); 95 mm is the lower end of that estimate.
Wanted: flat rest (same film pipeline as the current ACCEPTED out/<sid>/isaac), to film_reexport/out/<sid>/ when accepted.
