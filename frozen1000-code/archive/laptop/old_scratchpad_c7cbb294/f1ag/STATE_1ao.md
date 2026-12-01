fixer1ao state, 2026-11-14 ~06:00Z (handed back early on a handback order). Took over fixer1an's rows (STATE_1an.md).
Laptop: scratchpad/f1ao/ (claim1ao.py, resolve_1ao.py, cordbeside_1ao.py, asm_1ao.py, link_1ao.py, mk_5d7_goal_1ao.py,
SLEEVE_MEASURE_5d7.md, ref/ frame crops). Same scripts on l4f ~/rss/fixes1x/. Live at handback: Release N (7bc4ab57 / 9df9422c), packer 3d017466.
CLAIMS: superseding claims appended for all 11 fixer1an queue rows + 2dc16d71 (line 303) + 019ff5d7 (line 304).

019ff5d7 (label still PARKED on tape->stick, fixer1zb):
  SLEEVE MEASUREMENT (SLEEVE_MEASURE_5d7.md; t040 tray packages, t046 held package, t018/t023 cord; housing 63x30.6 mm as scale):
  real sleeve ~60 mm wide x ~83-88 mm long; real cord band ~20 x 60-65 mm laid beside the housing. Twin bag 125x95 (interior 114x74)
  is already ~1.5x the real sleeve; twin cord band ~33 x 100-108 mm (~1.6x real). => The source does NOT support widening (the coordinator
  approved it only if the source supports it). No widening done, no REQUEST.md / film re-export sent.
  INSTEAD (goal layout tweak, in my remit): cordbeside_1ao.py (homotopy least squares over the 24 jointed segments) found layout B:
  cord packed compactly at the ring end, beside the housing; joints closed (gap 0.000 mm), housing/ring penetration 0, label 0.02 mm,
  self min 1.48 mm (0.12 mm worst wire overlap, under the 1.6 mm contact diameter), assembly 77.4 x 68.9 x 15.0 mm (layout A was 96 x 85.6 x 17.7).
  It fits the current 114 x 74 interior with ~3 mm per side across. link_1ao.py: |Lk| with the eyelet = 1 (still threaded once; the sign
  flipped from -1 to +1 during the solve, so the cord passed through the tube on the way; the final state is a valid single threading, but note it).
  Files on l4f <sid>/f1ao/: cord_B2.json (+asm_centre), goal_B.json (mk_5d7_goal_1ao.py, bag args -0.3 -0.05 0.7855), cfg_B.json, B1.log, B2.log.
  TRIAL PACK RUNNING at handback: l4f q1ae.sh qAO1.txt (PID 3175533), output <sid>/B, <sid>/B.log, qAO1.out. NOT yet read.
  Next: read B.log (gate: film pts in device, seam, tent stretch; L1 containment of device/cord). If it fits, the row needs no bag change and
  no re-export; it stages only after tape->stick deploys (then re-run mk_5d7_goal_1ao.py on the final bundle; seal_x and asm centre are now computed).
  If B still fails on capacity, the options for the coordinator: (a) resize the twin cord to the clip (band ~20 x 65 mm) via re-export
  (fidelity fix), (b) widen anyway against the source (not recommended).
91ab9c25: WAITING the film agent's ACCEPTED for the tw_c12 (12,12)-cell twin (not in film_reexport/out at 05:45Z). Then sync, pack, l1rep x3, stage.
2dc16d71: WAITING Release O (live still N at handback). Then rN1/goal_GATE_FAILED.json -> goal, l1rep_1ak.sh x3, STAGE_INTO_EXISTING=1, DIFF.patch non-empty.
39fc7ea2: PARKED on film fidelity (fixer 7c acc7180e2814719e6).
Running of mine: only the trial pack PID 3175533 on l4f (q1ae.sh qAO1.txt). No messages sent to other agents. No denials.

=== COORDINATOR (after handback 1): layout B approved as a recorded tweak; note the Lk sign flip in FIX.md (done: <sid>/f1ao/FIX_5d7_draft.md,
also scratchpad/f1ao/FIX_5d7_draft.md). If trial pack B fits: keep ready, stage after tape->stick. If it still fails on capacity: option (a),
resize the twin cord to clip proportions (band ~20 x 65 mm) and re-export through the film agent (film_reexport/fixer1ao/<sid>/ + REQUEST.md).
Then continue 91ab9c25 / 2dc16d71 as they unblock. Handed back a 2nd time (enforced) while pack B was still running.

=== TRIAL PACK B RESULT (finished after handback 2; <sid>/B, B.log, qAO1.out) ===
Packing step FITS now (vs A): items inside interior (A: no), items_to_seam +2.1 mm (A: -6.6), tent stretch max 1.05 (A: 2.09),
film points inside items 0 (A: 1 in device), gate red_device-in-bag 1.0 PASS (A: 0.0). Gate still FAILS: spring_cord in bag 0.833 (20/24 segs).
L1 then: all containments 0 (device/cord in bag, bag+device in finished_region), label 19.3 mm (parked), seal OPEN, UNSTABLE.
So it is not a footprint/capacity failure: next step is to find which 4 cord segments count as outside (probably the ring-end apex segs
0/23 rising to z 8.8 mm, or the ring end near the seal / closed end: assembly centred -11 mm in u) and why L1 loses the bag from the tray
(compare A's L1, where packing_bag was 0.996 in the tray). Decide on option (a) (cord re-export) only if that turns out to be a capacity issue.

=== COORDINATOR (after addendum): 019ff5d7 PARKED "blocked: tape->stick (f1zb) + film fidelity (f7c)". Done: queue row line 315,
status row appended (frozen1000_fixes_status.csv), fixer 7c (acc7180e2814719e6) sent the layout-B pack/L1 paths as a test scene.
Re-try steps 1-2 (which cord segments count outside; why the bag leaves the tray) once BOTH fixes deploy. Nothing more now.

=== COORDINATOR FYI: Release O is LIVE. 2dc16d71 is now fixer 1ak's (a5970a00e5cd364ce) -- released by fixer1ao (queue row appended).
My rows: 91ab9c25 (film agent re-export after fixer 7c's film fix deploys), 019ff5d7 and 39fc7ea2 (both parked). Note: re-check
019ff5d7 / 91ab9c25 L1 numbers on Release O (not N) when they resume.
Film agent (ae01b5308bd9551b6) on 91ab9c25: current pipe FAIL on the bag-drop gate only (capsule_base_1 ~0.4 mm through zip_bag_1, 4/4 runs;
rest ok, L1 14/18, roundtrip tool_limit; failed export film_reexport/fixer1ak/<sid>/failed_export/). Coordinator: no sub-mm allowance, no
clearance tuning. ON HOLD until 1zb deploys 7c's mapping fix; the film agent re-exports then and reports. Released 91e9aab8 stays in out/<sid>/.
Told the film agent: no widened 019ff5d7 twin is coming (layout B instead; row parked).
