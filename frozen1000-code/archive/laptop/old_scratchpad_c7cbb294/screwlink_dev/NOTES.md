# dev/screwlink (E) -- backlog #3: rss.screw whose part or host is a link of an articulation (2026-11-07)

Nothing here is deployed. base/ = snapshot of the shared files patched (base/md5.txt; base/md5_lib_all.txt and
base/md5_exp_all.txt = md5 of every shared lib/exporter .py at SNAPSHOT_TIME). dev/ = full copies of the shared
`robosimstudio` package and `rss_isaac_export`, with patches/01 (library) and patches/02 (exporter) applied.
Gate = the SHARED isaac_check.py (md5 0d921c9d), unchanged.

Layout: scenes/<scene>/{orig,rf,mj,...} twins (NAS, no clip.mp4/run); regress/<scene>/twin + delivered_isaac/;
out/<scene>/<tag> exports; logs/. run.sh <py> (DEV_LIB=dev|none first on PYTHONPATH, ROBOSIMSTUDIO_ASSETS set);
export_dev.sh (copy of ~/rss/runner/export_e.sh: DEV_TREE first on PYTHONPATH, cwd = the dev tree because
`python -m` puts the cwd first on sys.path -- with cwd ~/rss/robosimstudio the dev library was silently shadowed);
chk_prod.sh (production isaac_check on an export copy). tools/: probe.py (build, describe the screw's joints, 1.5 s
rest, first-NaN mode), behave.py (MODE=crack|break|out|in in the real scene), lidbolt.py (the library's own screw
cycle, tests/test_mechanism_cpu.py TestTheScrew, on a bolt screwed into a hinged lid link), hostlink_test.py /
hostlink_dbg.py, svariant.py (edit screw prims of an export copy), mkvar.py (scene variants).

## Scene variants
- orig = delivered twin (GENERIC/VBD, no screw).  rf = the failed Gemini retrofit (rss.screw on the link, MuJoCo
  rigid, rods+paper on VBD).  mj = rf with rods on MuJoCo (cable lane routing, now deployed).
- fx = delivered asset (screw on its revolute) + rods on MuJoCo + MuJoCo contact law kept + the retrofit's screw
  (019fd4de: JointSpec list without terminal_screw_1; fxj = with it). 019fe064 fx = mj.  fxs = fx built seated.
- rfx = free-screw reference: the screw joint deleted from the asset (019fd4de: the retrofit did that by hand).

## Root causes
1. Library (both scenes, and 019fd755 delivered): the screw's part is an articulation LINK still held by the
   asset's revolute (019fe064: enclosure/terminal_screw_1 on joint_terminal_screw_1_joint_00; 019fd4de delivered
   asset: terminal_device/screw_1 on terminal_screw_1). _add_screw adds weld rows to a body that is not free:
   friction_dofs=() (no thread friction), the revolute pins the axial travel (no helix, seat, unthread, loose),
   crack/break never trigger (the revolute carries the load), and the rows fight the joint:
   019fd4de fx base: threaded -> loose by itself at 0.52-0.68 s at rest, screw turning 0.2-0.3 rad;
   seated: 1.5x crack torque does not crack (reads 0.11 N m), 2x break force does not break, then NaN.
   019fe064 fx base: seated 1.5x crack never cracks (reads 0.163), 2x break never breaks; turning -> loose at once.
   Isaac (base exporter on these stages): the link stays in the PhysX articulation and the exporter's carrier
   slide/turn/gear closes a second loop on it: 019fd4de 0.00 mm / 0.866 rad, device 3.7 mm; 019fe064 0.00 mm /
   0.860 rad, device 12.4 mm (both FAIL, mechanisms_ok false).
2. Twin (019fd4de only): the retrofit switched GENERIC -> MUJOCO_500HZ but kept
   `replace(physics, collision=rss.CollisionSpec(contact_matching='sticky'))`, which throws away MUJOCO_500HZ's
   contact law (contact_ke 6e4, kd 500, rigid_gap 2 mm). With that line the scene goes NaN in 2-15 control steps
   on MuJoCo WITH NO SCREW AT ALL (orig + MuJoCo: NaN at step 6 / 9, robot arm first); with
   `replace(physics.collision, contact_matching='sticky')` it is finite (o_mj_c1). The rf NaN in the retrofit
   check is this, not the screw. (rf with rods on VBD also throws the screwdriver 5.8-13.8 m: backlog #2.)
3. Exporter (019fd4de, independent of links): a 1.5 g, 0.5 mm-pitch screw (I_axis 7.7e-9) creeps 0.0289 rad in
   1.5 s threaded in Isaac (gate 0.02) -- identical on the free-screw reference rfx with the production code
   (0.02888). Damping x10/x100 0.028, maxAngularVelocity default 0.029, iterations 32 0.029, 64 0.0143, 128 0.0072
   (but relaxed: device 18 mm, rope 64 mm), carrier inertia x100 0.0159, x1000 0.0157, carrier mass x10 0.0162,
   iterations 64 + carrier inertia x100 0.0079 strict.

## Patch 01 (library; patches/01_screw_links_library.patch: scene/build/imports.py, domains/articulated/entity.py,
## scene/mechanisms.py, scene/compiler.py)
- mechanisms.screw_links(): entity -> {part body -> host body} for every rss.screw whose part is "entity/body".
- compiler._tell_screw_links(): an articulated entity hears it before it builds (EntityArticulated.screw_links).
- imports.detach_bodies() / add_usd_stage(detach=): on the session layer, deactivate every joint touching the
  named body; split_articulations then makes it its own tree -> a loose free part of the asset (like a jar lid).
- EntityArticulated: records detached_joints; a JointSpec naming one is ignored with a warning (not an error);
  a part cut loose from a non-root link gets host/rel and _ride_hosts() places it on the host link after the
  host's joints are set at reset (a lid built open).
- add_mechanism_rows (screws only): rel from _start_pose() (forward kinematics through revolute/prismatic/fixed
  joints at their start q) instead of the authored body_q, or the cut-loose part's authored pose on its host.
  Fixes a free screw into a link that starts at q != 0 (lid open 0.6 rad: base 42 mm drift at rest, dev 0.011).
- No change for screws whose part is a free entity or an already jointless body (019fd4ba, GX011418, EM1-0697:
  identical rest numbers base vs dev).

## Patch 02 (exporter; patches/02_screw_light_exporter.patch: rss_isaac_export/usd_export.py)
- A screw with I_axis < 1e-7 kg m^2 (SCREW_LIGHT_INERTIA): solverPositionIterationCount 64 on the screw and its
  carrier, carrier rotational inertia floor 1e-6 (the carrier is fictitious: no collider, no gravity, rotation
  locked by the slide). Manifest: summary.screw_light_stiffening. seated_0's break limits on an articulation-link
  hole are scaled by the count as before (_articulation_break_limits reads the authored 64).

## Results (production gate 0d921c9d)
Isaac, base = shared lib + exporter, dev2 = patches 01+02 (all with roundtrip skipped/failed: rods-on-MuJoCo
cable joints are orphans to roundtrip.py, as in the cable lane; GX011418 roundtrip false as delivered):
- 019fd4de fx  base FAIL 0.00 mm/0.8656 rad (device 3.7 mm) | rfx (free, prod) FAIL 0.01/0.0289 | dev (01 only)
  FAIL 0.01/0.0289 | dev2 PASS strict, mechanisms_ok, 0.004 mm/0.0078 rad. fxs (seated) dev2 PASS strict 0/0.0008.
- 019fe064 fx  base FAIL 0.00 mm/0.8597 rad (device 12.4 mm) | dev (01 only) PASS strict 0.061 mm/0 |
  dev2 PASS strict 0.053 mm/0.0. fxs dev2 PASS strict 0/0.
RSS rest 1.5 s (probe): base fx 019fd4de threaded->loose at 0.54 s, turn 0.634 rad; dev fx/fxj/rfx threaded,
0.0 mm/0.0002 rad; 019fe064 dev fx 0.0 mm/0.0001 (base 0.0/0.0, held only by the revolute).
Behaviour in-scene (dev; base in brackets): 019fd4de seated: rest 0.0, 0.5x crack read 0.1001 N m (turns
0.076 rad elastically), cracks at 1.000x [base: no crack at 1.5x]; turn out: helix 0.999 pitch/turn [base: none];
turn in: seats, 0.998 pitch/turn (dev == rfx free reference exactly); break: 0.48x from threaded and from
seated (dev == rfx free reference 0.48x: the stiff weld row's reading on a 1.5 g part, not the link)
[base: no break at 2x, NaN]. 019fe064: seated crack at 1.025x [base none at 1.5x], break 1.04x seated, 1.08x
threaded (== free reference rfx 1.08x) [base none at 2x].
lidbolt (the library's TestTheScrew cycle, 20 g bolt into a hinged lid LINK): base link: nothing happens (no
crack at 1.5x, no turn-out, events []); dev link q=0: crack 1.025x, 1.000 pitch/turn, unthread at 7.99 mm,
re-engage, re-seat (== free bolt); dev link lid open q=-0.6: rest 0.011 mm, crack 1.025x, 1.000/turn, unthread
(the re-engage step drops the bolt along gravity, not the tilted axis: misses, also for the free bolt);
free bolt on the opened lid: base 42.2 mm drift at rest (seat taken on the closed lid), dev 0.011 mm.
Regressions dev2 (delivered in brackets), all strict + mechanisms_ok: 019fd755 (4 link screws now cut loose)
rest 1.008 mm [1.009], screws 0/<=0.0002 rad [<=0.0019]; GX011418 1.096 [3.822]; 019fd4ba (6 screws + 4 snaps)
5.259 [7.855]; EM1-0697 0.008 [0.008].
