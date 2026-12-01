# dev/seal (E) -- rss.seal coupling in Isaac, library dev (2026-11-07)

Nothing here is deployed. base/ = snapshot of the shared exporter (base/md5.txt, base/SNAPSHOT_TIME 13:31 +08);
dev/ = dev exporter (usd_export.py with patches/01 applied). Gate = the SHARED isaac_check.py (md5 0d921c9d), unchanged.

Layout: scenes/, regress/ = twins from the NAS (no clip.mp4, no run/); delivered/ = delivered isaac/ dirs;
out/<tag> + logs/; export_dev.sh (copy of ~/rss/runner/export_e.sh, DEV_TREE first; SKIP_RT/SKIP_GRAIN);
chk_prod.sh (production gate on an export copy); run_var.sh <tag> <src> k=v.. (tools/variant.py edits a COPY of a
stage, then the production gate). tools/: pull_test.py (2 strips + joint, ramped pull), stage_pull.py (pull one seal
point inside an exported stage), overlap.py / near2.py / lipclear.py / atterr.py (t=0 geometry), summ.py.

## How a seal is built
RSS (Newton/SuperDex): no bodies. Lip node pairs tied by springs (hold 500 N/m per node), grouped in `points`; a point
peels when its pairs' summed PULL exceeds break_force. Exporter (_seal): per point two 2 g rigid strips (box over the
point's 2 node rows x 3 columns + 1 mm pad, 1.5 mm thick, tilted to the mean lip normal) attached to the lip nodes by
OmniPhysicsVtxXformAttachment, joined by a FixedJoint closed_k (breakForce = break_force N, excluded from articulation),
strips filtered only against their own bag and their partner. isaac_check judges point 0 (bottom_0/top_0) only:
relative motion < 2 mm and < 0.02 rad over 1.5 s.

## Findings
- Scope: 70 delivered scenes use rss.seal; 14 start with a closed seal. Failing: 043d8f03 (5 of 8 closed),
  GX011122 (2/2, but its bags themselves move 11-26 cm; scene instability), 019feb7b (delivered pass 0.54 mm/0.020
  rad, but FAILS the current gate on the delivered stage: 0.40 mm/0.052 rad). The other 11 hold at <= 0.05 mm.
- Units are right: pull_test (2 g strips, FixedJoint breakForce 1.5 N, GPU TGS 500 Hz): breaks at 1.51-1.53 N at 4, 16
  and 64 position iterations, one side or both pulled; probe strip matched the applied force to 1e-7 m.
- PhysX breakForce counts every linear constraint force (contact pushes, compression) -- RSS only counts the pull.
- joint_break_events [] proves nothing: the checker steps sim.simulate/fetch_results and never pumps the event stream.
- 043d delivered stage: brk=inf -> no positional slip (0.04-0.15 mm; rotation 0.024 on 2 seals). Joints break, not slip.
  breakForce sweep: 3 N -> 3 fail, 6 N -> 1 fail, 15 N -> 2 fail on rotation only. 20 g strips: 7 fail (worse).
- Cause 1 (contact): at t=0 the strip boxes of stacked/shingled pouches interpenetrate each other by up to 4.1 mm
  (seal_4/top_0 vs seal_5/bottom_0) and the table by up to 3.3 mm (seal_10/bottom_0); PhysX pushes the 2 g strips out
  (max_depenetration_velocity 0.05 m/s: a sustained push) against their attachments -> joint load > 1.5 N.
  All 5 failing seals have such an overlap. Fresh base export on E (different settle): only seals 3 and 7 fail (7.2 mm),
  exactly the two whose bottom strips start inside the table (-0.93 / -1.15 mm); no other strip touches anything.
  Strip collisions off: 7/8 hold (delivered).
- Cause 2 (bag-side load, layout dependent): seals of pouches lying under a stack still break collider-free
  (delivered seal_7 p0 2.4 mm in 6 ms; fresh seals 3/7 8.9 mm); load 3-6 N (collider-free holds all at 6 N, not at 3 N).
  Not inertial (0.5 g strips same), not attachment error (0.000 mm at t=0), not membrane modulus (exporter writes
  E=6.67e7 from tri_ke vs SuperDex shell_young 1.5e7: setting 1.5e7 changed nothing), not compression only (an
  unbreakable one-sided stop still lets it break, 0.1-0.24 rad), not removed by compliance (D6 soft limits 3000 N/m)
  or by a spherical joint (rotation then fails everywhere). The rigid 2x3-node strip + 6-DOF joint over-constrains the
  bent lips; RSS ties node pairs individually.
- Hand-fix lane (aux1, interim isaac_check, no REPORT.md yet): particle_radius .003 + tighter stack -> 7/8 fail.

## Patch 01 (patches/01_seal_strips_no_collider.diff)
Seal strips get no CollisionAPI (cube stays as a visual guide), explicit box mass/inertia (no collider to derive it
from); manifest strip.collides; note. RSS_SEAL_STRIP_COLLIDE=1 restores the old strips.

## Results (production gate 0d921c9d; closed seals: rest motion mm/rad, * = fails 2 mm / 0.02 rad)
- 043d delivered stage (D export) recheck: FAIL; 3:4.83/0.094* 4:3.44/0.192* 5:2.69/0.248* 9:2.99/0.116* 10:7.28/0.777*; 6,7,8 <=0.04.
  same stage, strips collider-free (= patch 01): FAIL, only 7:2.36/0.112*; others <=0.04/0.009.
  collider-free + breakForce 6 N: PASS strict (all <=0.05/0.009) -- but that is not the seal's break force.
- 043d export on E, base tree: FAIL 3:7.17/0.175* 7:7.19/0.181* (others <=0.04); roundtrip timed out (900 s).
  dev tree (patch 01): FAIL 3:9.45/0.291* 4:8.35/0.130* 7:8.91/0.274* (others <=0.04). Patch 01 does not fix 043d here.
- 019feb7b delivered stage: base FAIL 0.40/0.052*; collider-free 0.64/0.069*; dev export (patch 01) 0.28/0.058*;
  soft D6 3000 N/m (colliders kept) PASS 0.28/0.013; collider-free + soft D6 PASS 0.17/0.020 (borderline).
- GX011122: brk=inf holds seals (0.03/0.003) but deformables fail anyway (bags 11-26 cm); collider-free 22-26 mm.
- Break: seal_6 p0 in the 043d stage, pulled on its top strip: hold 0.75 N (0.5 B): 0.061 mm (deliv 0.072);
  2.25 N (1.5 B): open in 3 ms (32.8 mm); ramp 0->4.5 N: >1 mm at 1.125 N (deliv 1.359 N).
- Regressions, dev exports (no roundtrip/grain): EM1-0697 screw strict, EM1-0796 snap strict, 2e8e8537 6 seals strict
  (<=0.01), 019ff5d0 3 seals + 3 sticks strict, 127905b7 snaps relaxed (delivered strict; rescore of the delivered json
  with the current gate is also relaxed: today's soft-motion gate, packing bags ~0.10 m).

## Verdict
Do not deploy patch 01 alone: it removes the contact loads (cause 1) but 043d still fails (worse on E's layout) and
019feb7b fails either way. Next: a coupling without rigid 2x3-node patches (per node-pair ties, B split over pairs),
then re-test; or a twin-side fix (lips of closed pouches off the table / not under a stack).

## Phase 2 (coordinator 2026-11-07): RoboSimStudio-style node-pair couplings (seal_ties.py, patches 02-04)
RSS_SEAL_COUPLING = pairs | hub | strips (dev default now hub; strips = old strips, RSS_SEAL_STRIP_COLLIDE as patch 01).
- pairs: per lip node pair two 0.3 g tie bodies (single-node attachment, no collider), FixedJoint at B/pairs.
- hub: per point and lip a 0.5 g hub; each node's tie drawn to its hub by a 1000 N/m D6 drive (pair = RSS hold
  500 N/m), hubs joined by one FixedJoint at B (= the pairs' pull summed).
Gate results (closed seals mm/rad, * fail): see the final report table. Key points:
- pairs: 043d deliv 1 fail (seal_3 14.2), fresh 3 fail; 019feb7b strict 0.82/0.002; 2e8e REGRESSES (2/6 open 17.4, 15.0);
  hold 0.5 B FAILS (opens 21.6 mm); ramp 1.161 N (0.77 B); single-node 0.225 N. Rejected.
- hub: 043d deliv strict, fresh relaxed (rope drift 0.071 m, base has 0.074), 019feb7b strict, all 0.00 mm at the hubs, BUT
  lip pair gaps move 1.35-3.5 mm (043d), 4.6 mm (019feb7b) at rest (the gate sees hubs only); regressions 2e8e 4-5/6 fail on
  rotation (0.018-0.035 rad, variant and full export), b9f2 6/6 fail (0.10-0.35 rad); hold 0.5 B ok (pairs gap 7.3 mm),
  1.5 B opens, ramp 1.539 N (1.03 B), single node 1.476 N; press (4656cd5e closed): 0.5 N 0.06 rad fail, 2 N opens.
  hub 5000 N/m: 043d fresh 8/8 fail. Rejected.
- press test (4656cd5e, seal set closed in a dev twin copy, base export strict 0.00/0.002): strips (base) and patch 01 hold
  at 0.5 N and 2 N (<=0.013 mm, <=0.0016 rad).
Verdict: no coupling deployable; shared md5 unchanged at end.
