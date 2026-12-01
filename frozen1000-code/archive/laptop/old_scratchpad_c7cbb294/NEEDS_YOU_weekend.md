# Scenes that need you (from 2026-11-09)

Each failed its builds/attempts AND E's automatic fix (or could not be tried). Newest last. The earlier list (44 of 46
resolved by the user on 2026-11-09: dropped, or fixed and delivered) is NEEDS_YOU_weekend.resolved_20261109.md.
019fe9aa (foam pad layout) moved to the hand-fix list (waits on library work). 019fd649 (wipes cap) has a second,
targeted E fix queued; it comes back here only if that fails.

- 2026-11-09 05:40 UTC  openaoe__raw_019fd649-46b3-48d4-bbff-b9223f232042_seg_1__t0078: TARGETED FIX (second attempt, approved by the user 2026-11-09). Diagnosis from the Isaac report: the only failure is wipes_cap, a rigid cap glued (rss.join 'wipes_cap_bond', it holds: 0 mm relative motion) to the soft wipes packet 'wipes_wrapper' (a PackSpec lofted ~20 mm over the sponge 'wipes_cont -- AND E's fix failed: verdict local: 1 of 44 bodies and 1 of 5 deformables failed; isaac_check False
- 2026-11-09 07:41 UTC  egoinfinity__6a56e9ab28b14b029c57a17ddff77969: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 07:41 UTC  egoinfinity__GX011449_cdd66942f7a2: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 07:41 UTC  egoinfinity__raw_343c4d385157: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 07:41 UTC  egoinfinity__raw_b8f1b53fb677: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 07:57 UTC  egoinfinity__GX011579_402110b7df75: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 07:41 UTC: these 4 new eval rebuilds were content-blocked; dropped and removed from the eval set per the user's rule (eval set now 127).
- 2026-11-09 09:35 UTC  holoassist__z119-aug-08-22-printer_big: Its build page crashed during the build (see REPORT.md); the live checks and comparisons were not finished. -- AND E's fix failed: verdict local: 0 of 41 bodies and 0 of 8 deformables failed; isaac_check False
- 2026-11-09 10:15 UTC  egoinfinity__6f1b235980b64238b8a13a1ed7fd58b4: eval rebuild never built on D (the agent did not run: likely the Azure content filter)
- 2026-11-09 10:15 UTC: egoinfinity__6f1b235980b64238b8a13a1ed7fd58b4 was content-blocked; dropped and removed from the eval set per the user's rule (eval set now 126).
- 2026-11-09 10:50 UTC  openaoe__raw_019fe064-01a1-419a-a58d-47644ac4e0ce_seg_1__t0068: E's fix (pagecheck) passed Isaac but autodeliver held it (fix_rules bounds); see handfix/
- 2026-11-09 12:01 UTC  openaoe__raw_150782_seg_7: Its build page crashed during the build (see REPORT.md); the live checks and comparisons were not finished. -- AND E's fix failed: verdict None: ; isaac_check None
- 2026-11-09 12:56 UTC  holoassist__R205-11Nov-CircuitBreaker: E's fix (pagecheck) passed Isaac on E but failed the re-check on C; see handfix/ and diag_holoassist__R205-11Nov-CircuitBreaker.log
