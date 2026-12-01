holoassist z095 MARIUS assembly (fixer2, 2026-11-13). STATUS: NOT ACCEPTED (21/22, one evaluator/runtime blocker, see end). Base: the NAS copy (rss/) + fixer 1's unreleased screw retrofit (screws, bolt and nut as rss.screw; results/<sid>__claude/retrofit.diff).
Changes (coordinator-approved: half-lap, components colliders, fasteners):
- Half-lap crossing. Both frames used one mesh with a 14 mm crossbar, so B stacked 14 mm higher and its end mounts could not reach the spacers. Now leg_frame_a.obj keeps the LOWER half of the crossbar centre and leg_frame_b.obj the UPPER half (visual). New crossbar collision boxes per frame (frame_lap_{a,b}_NN.obj) model the tube with:
  - a centre bolt bore of 9 mm;
  - end mounts with a 1.5 mm near wall, a 6.4 mm screw bore and an 11 mm head pocket.
  The frames sit at one height; tube pieces are unchanged.
- Seat screws, bolt and nut collide as components (head + shank; CoACD for the nut). Spacers collide as a 4-box ring with the true bore: CoACD narrowed it and pinched the shank.
- Bolt: a 22 mm shank is enough through 14 mm of laps, so the shank was NOT lengthened. Nut mated 0.3 mm clear of B's lap (bolt z -0.0168); bolt head mated 0.3 mm clear of A (frame z 0.0327).
- The seat has no boss collision (flat 8 mm plate), so the spacers rest on the plate (goal z accordingly).
Results (deployed evaluator):
- Export: validation, roundtrip (ok now), Isaac check STRICT, grain.
- measure_start agrees on all 22 checks and is stable.
- Level 1 with a scripted goal (goal_fixer2.json; frames crossed upright on the 4 spacers, all six fasteners seated): 21/22. Every containment, distance and upright check passes, and the frames stand.
- FAILS: central_bolt_thread seated_0 breaks. The cause is Level 1 / runtime, not geometry:
  - level1.apply_goal moves a mechanism's HOST (leg_frame_a, central_bolt) but leaves the screw CARRIER bodies (/root/Mechanisms/<screw>/carrier, joined to the host by threaded_slide) where they were built (0.43 m away for the bolt). The joints then tear.
  - Placing the carriers myself in the goal at host * threaded_slide frame fixed the four seat screws and the frames (21/22). The nut-on-bolt carrier still drifts about 31 mm and the bolt weld breaks.
  - Owner: evaluator (level1 apply_goal: move carriers with their host) and/or fixer 1 (mech_runtime/exporter: carrier of a screw whose host is itself a moving screw).
