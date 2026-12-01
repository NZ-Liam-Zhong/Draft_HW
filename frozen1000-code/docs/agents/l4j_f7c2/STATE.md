# f7c2 STATE (soft items / small bodies tunnelling through film)
## Session 1 (2026-11-15T18:15Z, l4j)
- inbox: empty (nothing to handle).
- OUT.md: 18:35Z NOTE (findings), 18:35Z REQUEST fg1 (b0d6 drape run, 81aae run), 18:45Z DECISION (A dynamic mirror recommended),
  19:10Z NOTE (A prototyped + rigs + regression posted).
- Findings: RSS film-vs-FEM contact one-sided (film samples vs band SDF); full bands hold in rigs; 0.45 bands fall (only shell EXP_Q12 helps).
  81aae charms = rigid 1.2 g, launched by explicit hand-back (kinematic mirror). Fixed by dynamic mirrors (stageA).
- CANDIDATE: ~/rss/fixes/f7c2/stageA (live + f7c A1c + dynamic mirrors). bridge 43f3504e (live 03aa66e3, A1c 8ce52e3e), mirror 1628c638
  (live 06d7e575), feedback a78df376 (A1c; live 31a28edf). Kill switch ROBOSIMSTUDIO_DYNAMIC_MIRRORS=0.
  stageB = abandoned prototype B (capped constraints). bridge_base_8ce52e3e.py = A1c copy.
- Rigs (ROBOSIMSTUDIO_SUPERDEX_THREADS=4, PYTHONPATH=stageA for stage arm): rigs/charm.py (CH_KINDS/CH_MASS/CH_LIFT/CH_AWAY/CH_SUB),
  rigs/ab_charm.sh (SFX=..), rigs/ab_more*.sh, rigs/hammock.py, bagrig.py, keff.py; kl/run_kl.sh STAGE TAG (f7c known-load + seal ut,
  -P path-safe); tri2: probe_ef6f.py on copy of f7c staged twin (tri2/). Final local set = rigs/abA7*, kl/A7, tri2/tri2_A4.out: all green.
- POOL: pkg gs://.../jobpool/inputs/f7c2/dmpkg.tgz 549bc36d (base=live snapshot, stage=candidate), dmjob.sh 93528a78; specs
  ~/rss/fixes/f7c2/pool/jobs, list.txt. Queue 5_f7c2_f7c2dm02..14 posted ~19:09Z. dm01 (81aae) local on l4j: bash PID 1938697
  (~/rss/pool/f7c2dm01). Results -> gs://.../jobpool/out/f7c2/f7c2dmNN/RESULT.md.
- LESSON: never pgrep -f / pkill a pattern; it matched my own shell. Kill only exact PIDs from ps.
## Next
1. Collect dm01..14 RESULTs -> table (probe excursions old/new, check ok, L1 n/stable/breaks). Investigate any WORSE.
2. If clean: upload candidate + tests + table to gs scratch/f7c2/ (MD5SUMS) and post REQUEST GATE (base md5s live; note dependency on f7c A1c).
3. b0d6 bands: wait fg1 drape run (REQUEST 18:35Z). Small-cord option: shell contact_element_type EXP_Q12 (experimental) - not proposed yet.
4. Waiting coordinator on DECISION 18:45Z (A already prototyped).
- 19:22Z session end: only waiting (pool dm02-14, local dm01 PID 1938697 in old-arm probe ~11 min, fg1, DECISION).
## Session 2 (2026-11-15T19:32Z, l4j)
- inbox handled: 18:45Z (items 1-3 noted; 1 = shell stacks started), 18:56Z + 19:27Z (A approved -> finish regression, GATE).
- Pool dm02-14 still in queue (962 jobs, none claimed at 19:35Z). dm01 local: old probe rc=124 (no step printed in 30 min, l4j load ~39), now export.
- STACKS (8b05/fc14): repro ~/rss/fixes/f7c2/stack/ (dl/ = tri1 bundle, miniA/ mini twin, rig/sc.py raw SuperDex rig: K cards on plane,
  env K L N PITCH R EXCL MODE SELF SUB CET CTET SHIFT PAD).
  Finding: shell contact is point-cloud vs point-cloud (sample vs sample, range ~2R). Default P1Q3 samples on 17 mm cells are mm apart
  -> no contact regardless of R/self_contact; separate actors same. Q16 both sides (contact_element_type + point_cloud_collider.
  collider_triangle_element_type) holds aligned stacks; misaligned (SHIFT) needs sample spacing ~<2R. EXCL must be >1 (engine).
  scan1 (N x elemtype x shift at R=0.5mm) PID 2187621 -> rig/scan1.out.
- 19:50Z: aligned 2-card rig (N=1 cells) at R=0.5 mm: 4 mm cell holds, 6/8 mm cells fall through (also separate actors; penalty x100 /
  smoothing / exclusion no effect) -> a coverage limit of SuperDex point-cloud contact vs cell/R, not stiffness. scan2 (PID 2210474,
  rig/scan2.out) = max L/R per element type (P1Q1..Q16), R 0.5/1 mm, aligned/shifted. scan1 killed (load).
- fcf71dbd lid (tri2 probe4_PROBE.txt in ~/rss/fixes/f7c2/lid/dl): exported film vertices 0.1-1 mm inside the 2 mm lid near its rim
  (local x 18-19.7 mm, lid edge 21) = film wrapping the lid edge, vertices between contact samples; likely same coverage family.
- 20:00Z: mechanism (confirmed by f7c's twin ~/rss/fixes/f7c/cmp/egoinfinity__cb12f671.../src/twin/film_contact.py): colliding = triangle
  quadrature samples (contact_element_type), collider = VERTEX cloud of spheres radius R (default). Sparse sphere bed: samples miss or
  slide between spheres. Aligned meshes hold by luck (same samples stacked). Shifted cards fail even at R=1 mm, 3 mm cells (P1Q1).
  Working rule to verify: collider sample spacing <~ R. Implication for 8b05 cards (R~0.5 mm, 17 mm cells): needs ~0.5 mm sample spacing
  -> Q16 + ~3.4 mm cells, expensive (H run 12x24 cells: 46 s/control step). Alternative to raise: cards on VBD cloth (vertex-triangle
  contact) via the twin physics map -- coordinator/film decision.
- 20:20Z scan2 done-ish (rig/scan2.out). Reach (shifted card held, cell edge in R): P1Q1<3, P1Q3 5, Q6 5-6, Q7 8-10, Q12 12, Q16 12 (same at R 1 mm).
- stageS = live + bridge _shell_contact_samples (auto matched P1Q12 both sides when median edge > 5R; warning naming refinement when
  > reach; contact_samples param; kill switch ROBOSIMSTUDIO_SHELL_SAMPLES=0). Base bridge 03aa66e3.
- Running: stack/minis1.out (PID 2331667): stage 3x6, live 8x16, stage 8x16 on 8b05 mini (R 0.6 mm), PROBE_STEPS "1 5 20".
- 20:20Z minis1 (stack/minis1.out): stage 3x6 -> warning fires, doublets; live 8x16 -> full collapse, ~23 s/control step;
  stage 8x16 (Q12) -> 12 cards hold, ordered, stable (run5==run20), ~11 s/step. Stack compressed: 5.7 mm for 12x1 mm cards (gap ~0.5 mm).
  Testing shell-shell smoothing (engine default 5 mm; mirrors use 0.5 mm): rig/smooth.out PID 2423291 (K=12 N=8 R 0.6 Q12).
- 20:26Z smoothing rig (rig/smooth.out): 12 cards Q12 N=8 R 0.6: default 5 mm smoothing 0.6 mm/layer; 0.5 mm -> 1.2 mm/layer (=2R); 0.2 -> 1.26.
- OUT 20:26Z DECISION posted (A recommended: gate stageS + twin refinement; smoothing as separate gate).
## Next (session 3)
1. Pool: collect f7c2dm02..14 (still unclaimed 20:15Z); dm01 local PID 1938697 (old probe rc=124; export running). Then REQUEST GATE (stageA).
2. Stacks: stageS bridge md5 64d8c82a (base 03aa66e3; + info log on switch). Wait coordinator on 20:26Z DECISION.
   Regression plan: pkg like dmpkg (pool/dmjob.sh reusable; stage=stageS) on the 13 scenes + 8b05/fc14/fcf71; post after decision. Meanwhile census of shells > 5R in live twins (which scenes stageS changes) and
   a pool regression for stageS (bags/films). Keep stageS separate from stageA (both edit bridge.py -> merge before any gate).
3. fcf71dbd lid: DONE diagnosis (OUT 20:28Z): R 1.6 mm vs 1.0 mm clamp gap; needs R<=0.45 + stageS + ~18x16 cells (twin owner).
4. b0d6 bands: still waiting fg1 (REQUEST 18:35Z).
## Session 3 (2026-11-15T20:29Z, l4j)
- inbox: nothing new (latest 20:14Z 84d6 FYI already noted; waits on tri5 repro).
- Pool: gs out/f7c2/ empty (dm02-14 unclaimed). dm01 local PID 1938697: old probe+export both rc=124 under l4j load ~45 (old arm will be N/A).
- stageAS = stageA + stageS hunks (patch clean; 3rd hunk = shell param whitelist "contact_samples"). bridge 191e53cd, py_compile ok.
  Not rig-tested yet (l4j load 47 > 1.2x32). Next: rerun rigs/ab_charm.sh STAGE=stageAS SFX=AS1 + kl/run_kl.sh stageAS when load < 38.
- 20:29Z session end: waiting (pool, dm01, coordinator 20:26Z DECISION, fg1).
## Session 4 (2026-11-15T20:33Z, l4j)
- inbox handled: 20:32Z (stacks A APPROVED -> gate stageS + regression; separate smoothing gate later; dev tests at band 4; local sparingly).
- stageS regression posted: 20 jobs 4_f7c2_f7c2ss01..20 (list ~/rss/fixes/f7c2/pool/ss/list.txt: 11 dm scenes incl. GENERIC control 04, 8b05/fc14/fcf71,
  6 paper/shell picks from census). pkg gs inputs/f7c2/sspkg.tgz 74125bad (base=live bridge 03aa66e3, stage=stageS 64d8c82a), ssjob.sh 7fbc8553.
  summary 'shell_samples' = per-arm count of 'contact samples' info / 'Refine its cells' warnings (probe logs INFO for bridge).
- census: ~/rss/fixes/f7c2/census (scene.py of 900 twins; 471 use superdex/SEAL/BAG/CPU presets).
- dm01 local PID 1938697 now in new arm.
- 20:50Z local stageAS rigs all green: charm c4/m50/m200 (rigs/abAS1.out), known-load identical to A7 (kl/AS1), seal ut 4/4 OK,
  8b05 mini 8x16 stageAS == stageS (stack/minisAS.out). stageSm (stageS + shell smoothing 0.5 mm default, bridge 13e9516b, env
  ROBOSIMSTUDIO_SHELL_SMOOTHING=off|<m>) mini: 1.2 mm/layer, run20 82 s vs 238 s (stack/minisSm.out).
- smoothing regression posted: 13 jobs 4_f7c2_f7c2sm01..13 (old=stageS, new=stageSm), smpkg.tgz ce4b0de5, smjob.sh 2ee20444 (pool/sm/).
- gate A bundle staged ~/rss/fixes/f7c2/gateA (candidate/base/tests/rig_out); needs dm table, then upload to gs scratch/f7c2/ + REQUEST GATE.
- pool: dm02,04,05,07-13 claimed 20:52Z; dm03 (2cfa, 145 dyn mirrors, L1 22/22=) and dm06 (=) DONE clean.
  Collect: bash ~/rss/fixes/f7c2/pool/collect.sh dm|ss|sm
## Next (session 5)
1. collect dm -> if clean, gate A (gateA/ + table + MD5SUMS to gs scratch/f7c2/gateA/, REQUEST GATE; dep f7c A1c 8ce52e3e).
2. collect ss -> gate S (bridge stageS 64d8c82a on live 03aa66e3, and stageAS 191e53cd on stageA 43f3504e).
3. collect sm -> gate Sm (on stageS). 4. fg1 b0d6 still pending.
## Session 5 (2026-11-15T22:03Z, l4j)
- inbox: 20:44Z (stageS pool pkg for tri1/tri3) HANDLED: gs scratch/f7c2/stageS_pkg/ (tgz 6cbda9bc, bridge 64d8c82a, run_export.sh 9e98f1e3,
  README a1d3ecdf, MD5SUMS); OUT 22:10Z NOTE. Local copy ~/rss/fixes/f7c2/stageS_pkg.
- dm01..13 all DONE (collect.sh dm). Clean except: dm12 GX011526 pad launched 20 m (fixed below); dm08/dm07 changes = bridges 0
  (identical code, noise); dm02 old arm diverged (680 explosions) so its tiny excursion is an artefact; dm01 all rc=124 on l4j (rerun on pool).
- An earlier unrecorded session (21:46-22:03Z) added the twinfix (_settle_ridden places the stand-in via _place before contacts; stageA
  59803dbc, stageAS f5344a01; pre copies dbg/bridge_*_pre_twinfix.py).
- GX011526 2nd defect: teleport tick (first tick) dropped the outside force -> dynamic pad free-fell 2 mm with the liner, re-placed
  1.1 mm into it -> liner thrown 11 mm -> only 48-116/193 stick pins. Tried: (H) twin swap on teleport tick -> charms fall through
  (a tick out of contact desyncs); (E) gravity-cancel -> charms fall (a guess, wrong for bodies on film). FIX G: on teleport the
  outside force = the rigid solver's contacts from its step at the placed state (no stale pin pulls). stageA a6b2f5d0, stageAS de11a964
  (pre copies dbg/bridge_*_pre_hold.py = 59803dbc/f5344a01). G: charm c4 identical to AS1 (held); GX1526 pad dips 0.18 mm, liner flat.
  Debug rigs: dbg/gx1526/{settle_rig,pins_rig,probe_dbg}.py, rigs/{hold_dbg,tr_dbg,tp_dbg}.py.
- Running: rigs/G_seq.sh PID 3610083 -> rigs/abG1.out (m50, m200, kl G1, gx1526 G.json 300 steps).
- Pool pkg v2 staged at pool/dh (dhjob.sh = dmjob.sh with dhpkg.tgz); MUST rebuild dhpkg with stageA a6b2f5d0 before posting
  (current dh/dhpkg.tgz 927b196b has the abandoned hold patch d448bbd2).
- 23:35Z G rigs: charm c4/m50/m200 = AS1; kl 50g/200g/x = AS1; ut OK; GX1526 193 pins, pad 0.5 mm. BUT kl 2g k50/k2000 unstable
  in hold (raw 64-512x). Bisect: twinfix fine (pre_hold -1.0008), G causes it via the label's settle (pins at local z 1.547 vs 1.605 mm),
  i.e. the ridden twin's explicit contact hand-back fighting the glue pins. G + twin contact off -> stable (dbg/bis/G_nc.out).
- OUT 23:35Z DECISION posted (A twinfix-only / B pin rest offset / C implicit twin-contact hand-back, recommend C, relay f7c).
## Next (session 6)
1. Wait coordinator on 23:35Z DECISION. If C: add the ridden stand-in's contact to _implicit_pulls (contact as a unilateral spring
   from SuperDex's own reported force + d(force)/dx estimate? design with f7c), rigs kl 2g/charm/gx1526, then rebuild pool/dh pkg
   (current dh/dhpkg.tgz 927b196b is STALE: hold patch) and rerun dm 01,02,03,05,09,10,11,12 at band 4.
2. Collect dm14, ss01/11/13, sm01/10/11/12 (collect.sh). Then gate S (stageS 64d8c82a) and gate Sm if clean.
3. fg1 (b0d6 bands) still pending.
- 23:40Z session end: WAITING posted.
## Session 6 (2026-11-15T22:31Z, l4j) -- clock check: real UTC 22:31Z; session-5 OUT headers "23:35Z/23:40Z" were wrong (corrected in OUT 22:40Z)
- inbox: nothing new. Pool: dm01-13 done; ss 17/20 (missing 01,11,13 claimed); sm 10/13 (01,10,12 claimed, 10/12 running on l4j pool runner).
- ss02 b0d6: live arm explodes/frozen; stageS runs but 65 g pink_timer on packing_paper (17.5 mm cells) thrown 20 m (explicit kinematic hand-back).
  L1 3/21 both. Local stageAS (de11a964) b0d6 probe: ~/rss/fixes/f7c2/b0d6AS (PID 3716517, AS.log -> AS.json), started 22:34Z.
- OUT 22:40Z NOTE posted (interim table + caveat). Results: res/ss02 extracted.
- C design notes: on the ridden strip, pins (implicit, -k dt v1) and label contact (explicit) are internal label<->strip forces; correcting
  only the pins breaks their balance. Need contact stiffness or joint treatment; wait coordinator + f7c.
- 22:42Z stageAS b0d6 probe done: timer 0.0 mm, 25 explosions, bands <=10 mm. OUT 22:45Z NOTE (recommend gate S as stageAS with/after gate A).
## Next (session 7)
1. Wait coordinator on gate A DECISION (C recommended). If C: design with f7c (ridden-body soft contact into _implicit_pulls; needs contact stiffness).
2. Collect dm14, ss01/11/13, sm01/10/12 -> then REQUEST GATE S (stageAS) / Sm. 3. fg1 b0d6 drape still pending.
- 22:46Z session end: WAITING.
## Session 7 (2026-11-15T22:44Z, l4j)
- inbox handled: 22:32Z (C approved; f7c owns _implicit_pulls, I add contact rows on top). f7c had not yet posted its interface/low-k fix.
- stageC = stageA a6b2f5d0 + C (patch dbg/mkC.py + fallback hunk): bridge a2d9d88c. Ridden stand-in soft samples -> _implicit_pulls force +
  frictionless unilateral rows; hand-back = reported + J^T lam/dt (direct). Kill switch ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit.
- OUT 22:47Z REQUEST relay f7c (interface).
- Running: kl/C1 2g k50 PID 3819015, 2g k2000 PID 3819016.
- bugfixes in stageC: empty samples / touching None -> bridge 9dbb92f4. kl/C1 2g k50: hand -1.00x, raw -1.012x, z 30.59 steady, tilt 0;
  2g k2000: hand -1.00x, raw -1.031x, steady (G had raw 64-512x). Running rigs/C_seq.sh PID 3884849 -> rigs/abC1.out
  (GX1526 dbg/gx1526/C.json, charm c4/m50/m200, kl/C1 full set + ut).
- ss: 18/20 back (ss01 81aae, ss11 019ff620 missing). ss08 ef6f both arms explode (live fed-pin bug, not S); ss13 fc14 new probe NA (check).
- C solver: v-space PGS too slow/inexact; final = active set (violated samples added 6 at a time) + _pgs (copy of f7c's PGS returning impulses,
  zero tangents skipped, 200 its). Unit tests dbg/solve_test2.py (frictionless exact vs SLSQP). bridge 5d81461d (pre: dbg/bridge_C1_9dbb92f4.py).
- C3 rigs all green (kl/C3 full set, ut 34 s OK, GX1526 C3.json 193 pins). C1 charm c4 = explicit switch (no effect on free charms).
- Pool: dc pkg pool/dc (dcpkg.tgz b58a6976, dcjob.sh 7c260a56; jobs dc/jobs) posted 23:14Z as 4_f7c2_f7c2dc01..05,09..12. Collect: adapt collect.sh (prefix dc).
- OUT 23:14Z NOTE posted (C results). Coordinator 22:57Z inbox: relayed interface to f7c; fg1 re-pinged (handled).
## Next (session 8)
1. Collect dc -> table -> REQUEST GATE A (stageC 5d81461d; dep f7c A1c). 2. Rebase C onto f7c's low-k solve when posted.
3. ss01/ss11, sm remaining -> gate S (stageAS rebase onto C) / Sm. 4. fg1 b0d6 pending.
- stageCS = stageC + S patch (dbg/S.patch = live->stageS, same delta as in stageAS): bridge 2056ca79. rigs/abCS1.out: kl 2g k50 -1.00x,
  charm c4 = AS1 (1.6/1.5/1.8/1.7), seal ut OK. This is the gate S candidate on top of gate A (stageC).
- 23:15Z session end: WAITING (pool dc01-12, ss01/11, sm01/10/12; f7c low-k md5; fg1 b0d6).
## Session 8 (2026-11-15T23:15Z, l4j)
- inbox: nothing new. Pool: no dc results yet; ss01/11, sm01/10/12 still missing. f7c: no low-k md5 posted (its OUT last 23:13Z, tape work).
- 23:17Z session end: still WAITING (OUT 23:15Z WAITING header stands; no new header).
## Session 9 (2026-11-15T23:29Z, l4j)
- inbox: 23:29Z (tri4 fcf71 film-through-case relay) noted: FYI, Isaac-side, only if film agent finds engine cause.
- f7c 23:20Z: no low-k change; C on A1c 8ce52e3e is final; recommends gate A1c+C together. 23:22Z: C turns strip on tri2 ef6fe8df twin.
- Diagnosis (stageCd = stageC + F7C2_DBG prints; logs ef6f/Cd*.log, Cx.log): strip body 23: liner contact -0.92 N / +3.2e-3 Nm balanced by
  liner pins (+0.90 N/-3.17e-3). Bag flap_carrier_bond: 30 pins k=1 N/m each stretched 2.9 mm (anchors a radius off surface for nodes up to
  reach 6 mm) -> +0.087 N up at strip edge x=-7.7 mm (4.4x weight). C hands that correctly -> strip turns. Explicit path applies contact at shape
  origin (drops per-sample couple) -> -2.4e-3 Nm unbalanced pressed into table -> 'still' (masked).
- Running: C on no-flap-bond twin ef6f/twnb -> ef6f/C_nobond.log PID 4166716.
- Pool: dc03 clean, dm14 clean; others pending.
- C_nobond done: strip still 100 steps (identity, z 0.7666). OUT NOTE posted (turnover = flap bond preload 30 x k1 x 2.9 mm = 87 mN; relay f7c/tri2).
- dc11 (tri2 staged twin): old explodes; C check ok 11.7 mm (strip drift = the turn), L1 9/9 stable. dc12 GX1526 clean. ss11 clean.
- gateA/ refreshed to stageC (candidate bridge 5d81461d, mirror 1628c638, feedback a78df376; base 03aa66e3/06d7e575/31a28edf) + rig_out/C, tests/solve_test2.py.
## Next (session 10)
1. collect dc (01,02,04,05,09,10 pending) -> table in gateA/ + MD5SUMS -> gsutil cp -r to gs scratch/f7c2/gateA/ -> REQUEST GATE A (stageC = A1c + A + C, one change, per f7c).
2. f7c/tri2 reply on flap-bond preload (twin edit). 3. ss01, sm01/10/12 -> gate S (stageCS 2056ca79) / Sm. 4. fg1 b0d6.
- 23:38Z session end: WAITING.
## Session 10 (2026-11-15T23:41Z, l4j)
- inbox: nothing new. dc04 clean (= dm04 pattern). f7c a1cen census live vs C identical on 4/5 (7680 running). OUT NOTE posted.
- Still pending: dc01,02,05,09,10; ss01; sm01/10/12; tri2 flap bond; fg1. Next steps unchanged (session 10 list above).
- 2026-11-15T23:41Z session end: WAITING (OUT 23:38Z WAITING header stands).
## Session 11 (2026-11-15T23:57Z, l4j)
- inbox: nothing new. dc05/09/10 DONE clean -> gateA/TABLE.md (dc+dm). OUT NOTE 2026-11-15T23:59Z.
- Pending (claimed): dc01, dc02, ss01, sm01/10/12. Next: when dc01/02 land, refresh TABLE.md, MD5SUMS, gsutil cp -r gateA gs scratch/f7c2/gateA/, REQUEST GATE A.
- 2026-11-15T23:59Z session end: WAITING.
## Session 12 (2026-11-16T00:15Z, l4j)
- inbox: nothing new. sm10 clean, sm12 clean (old probe NA like ss13). dc01 (s6), dc02 (s5), ss01 (l4), sm01 (l4k, since 21:12Z, timeout 300) still claimed.
- OUT NOTE + WAITING posted. Next steps unchanged (session 10 list).
