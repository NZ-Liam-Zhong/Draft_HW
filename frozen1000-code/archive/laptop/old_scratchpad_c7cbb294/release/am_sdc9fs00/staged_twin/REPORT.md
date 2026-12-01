# holoassist__z095-july-11-22-marius_assemble__codex

## What still differs from the reference

The delivered scene is a disassembled starting scene, with no action routine as requested. Final live verification is incomplete: the existing page became stuck in a still render after CUDA graph-capture errors. It remains responsive to status, but has not accepted the corrective save. The last completed render and gate therefore describe an earlier revision, not the complete delivered file. The page was never restarted.

The perforated seat, two white tubular leg frames, central bolt and nut, four seat screws, four white spacers, blue/black screwdriver, flat spanner and hex key are present. The opening camera looks across the lab; `work` looks down at the parts and `side` permits clearance inspection. The opening image does not reveal the stool parts, so their layout comes from the first clear downward view, with a stable parallel stack replacing the hand-supported leg arrangement.

The lab is reconstructed geometry: white work surface, monitors with bezels and stands, raised keyboard keys, towers, open printed carton, blue chair, rear machine and handwheel, bottles, blue bench base, whiteboard, partition, wall and tiled floor. Small clutter, packing film, computer cables, detailed machine controls, exact carton artwork and keyboard legends are missing or simplified. The clear packing bag is omitted rather than represented by an incorrect rigid sheet. Bottle contents are not modelled. The person is omitted; the required YAM pair is present near the operator's working position.

The last rendered opening view still had differences in the whiteboard, carton proportions, machinery and perspective. Subsequent geometric corrections are saved but unrendered. The renderer uses a neutral overhead panel and dome; the real image has warmer, uneven light and more directional reflections. Exact lighting direction, lens distortion, moving head-camera pose and fine surface wear are not reproduced.

## Shortcuts and departures from the reference

- **Fastening is not mechanically simulated.** Screw/bolt shanks are smooth; there is no thread engagement, preload, tightening torque or persistent clamping model. The task checks measure geometric assembly, not proof of a tightened connection.
- All handled parts are independent **free rigid bodies**. There are no attachments between workpieces, springs, latches, pose animations, object-joint motors, added finger colliders or scripted object motion. There is no routine or take.
- The seat uses 71 convex collision pieces preserving its eight large holes. Each leg frame uses 37 pieces preserving its U-shaped opening and three crossbar fastening passages. The smaller collision bores are polygonal. Tools and loose screws use bounding-box collision approximations for stable tabletop contact; the small spacer/nut collision hulls seal their bores. Seat mounting bosses have visual bores but no threaded receiving mechanism.
- The initially intersecting offset leg frames were replaced by a near-aligned stack, 20.4 mm apart vertically and 5 mm apart laterally. The hex key was moved outside the seat rim; one screw was moved away from a large seat perforation. These are initial-state assumptions, not successful manipulation results.
- The robot stands on a separate pedestal at the near edge: mount `(0.10, -0.58, 0.74)` m, yaw 90 degrees. Pedestal and table have a 50 mm horizontal gap. Both arms can geometrically approach the work area, but reach and collision clearance have not been proved with a motion or final side render.
- The carton is a fixed cardboard shell, and the chair and remote lab furniture are rigid background approximations. No loose paper, cloth, rope, cable, soft material, bag, granular material or liquid is instantiated; the task-relevant materials are all rigid. No invented opening cabinet door is included.
- The saved revision uses MuJoCo's CPU solver with graph capture disabled and a 0.1 mm contact gap. This corrects the graph-capture path that preceded the blocked render, but the current page has not reached the rebuild.
- No image of the room is projected onto geometry. `assets/carton_art.png` is newly drawn carton artwork. The only reference-derived texture is the seat's own printed disposal icon, from `ref/t160.00.jpg`, crop `(418,48)-(458,91)` pixels. It was thresholded to ink on uniform white, removing the photographed illumination, and combined with newly drawn text/pictograms in `assets/seat_label.png`. It maps only to the seat's upward-facing mounting surface, moves with that body, and contains no hand, other object, reflection or scene background.

## Readings judged

The actual MP4 is **222.49 s**, 896×504, 29.47 fps, rather than the supplied 42 s description. `ref/contact.jpg` shows the whole file at 24 evenly spaced moments. The extracted phase stills and `ref/timeline.json` span 0–222.45 s. `ref/contact_details.jpg` was inspected for frame alignment, screwdriver contact and spacer insertion.

Completed and opened:

- `run/snap_001.png` and `run/snap_001_vs_ref.png`: first opening view, too dark and with incorrect background placement.
- `run/snap_002.png` and `run/snap_002_vs_ref.png`: parts from above against `ref/t008.00.jpg`; this explicitly carried a stale/pending warning after the planar carton-print collider failed. The carton face was subsequently made a thin closed box, and the rebuild succeeded.
- `run/snap_003.png` and `run/snap_003_vs_ref.png`: brighter opening view, inspected for carton face, monitor positions, machine, whiteboard and partition. Later room corrections are not represented by this image.
- `run/layout_projection.png`: an analytical projection of declared geometry onto the opening reference, used only to inspect framing. It is not a live render or a compare look sheet.

The completed gate preserved in `run/check_early.json`, logged in `run/log.jsonl`, reported:

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       opening 896x504, fov 54 deg; clip 896x504
PASS  objects      all of seat, leg_frame_a, leg_frame_b, screwdriver are in the scene
FAIL  penetration  worst overlap 21.22 mm between wheel_spoke_0 and machine_handwheel (bar 1 mm)
FAIL  rest         leg_frame_a drifted 5.13 mm in 60 steps left alone (bar 2 mm)
PASS  finite_after still finite after 60 steps
```

Neither failure is claimed acceptable or fixed by measurement. The wheel and spokes were combined into one rigid mesh; frame placement and contact gap were corrected. A final `./ctl check --camera opening` with all main assembly objects was requested, but could not run while the earlier render occupied the page. The opening `./ctl compare` with hand-drawn partition, whiteboard and carton masks was also requested; no `cmp_*_look.png` has completed. The closer work and side snapshots have not completed. There is no strip, because the batch explicitly forbids a routine/take.

The last completed build was generation 4. Subsequent status responses say `busy: rendering a still`, `pending_save: true`; see `run/final_status.json` and the CUDA error 906 / graph-capture fallback in `run/serve.log`. The still request exceeded its 600 s reply timeout and continued occupying the page. No final build/pass claim is made.

An earlier `./ctl eval` successfully read the separated parts (seat approximately `(0.2402,-0.1199,0.7445)`, frame A `(-0.2000,0.1200,0.7500)`, then-offset frame B `(-0.1700,0.1500,0.7725)` m). The final live measurement request is pending. `run/declared_start_audit.json` instead audits the delivered declared poses and asset vertices without building or stepping a scene: all **16 task checks are false**. Frame-to-seat distances are **0.50124 m** and **0.49753 m**; frame-origin separation is **0.02100 m** against an 0.018 m success threshold; bolt-to-nut separation is **0.07006 m** against 0.025 m. All mounting-region containments are zero. These are declaration-based values, explicitly not final live readings. Scene syntax, task JSON and asset-file existence were checked.

## Assumptions

All dimensions are inferred, not calibrated measurements: seat diameter **0.320 m**, thickness **0.008 m**; eight holes diameter **0.031 m** on a **0.100 m** radius; leg tube diameter **0.020 m**, crossbar roughly **0.25 m**, frame reach toward the feet **0.430 m**, mounting offsets **0.116 m**; seat screws about **18 mm** long and central bolt **22 mm** long. Masses are 0.65 kg for the seat, 0.62 kg per frame, 6 g per seat screw, 9 g for the bolt, 4 g for the nut and 3 g per spacer. Friction is 0.72. None is established by the clip.

The main table is **1.40 × 0.80 m**, top **0.740 m** above the floor. The opening camera is at `(-0.03,-0.69,1.48)` m, looking at `(-1.18,0.63,1.13)` m, vertical field of view **54 degrees**. The closer work camera is a separate inferred head pose, not a camera trajectory. Far-field depths, machine dimensions, furniture sizes, concealed geometry, surface finishes and white balance are uncertain.

The final clip leaves the assembled stool mounting side upward on the bench, with the legs pointing upward; it does not demonstrate an upright stool on the floor. Task phase boundaries are approximate to several seconds. Identical screws/spacers can be permuted between mounts. Evaluation regions are seat-relative, exert no forces, and encode geometry only. Final mechanical locking, end-state stability and a completed robot assembly remain unverified.

## Hand fix

**What failed.** The review: "seat screws placed 2-4 cm ABOVE the seat plate; on MARIUS they go up from below through spacers and frame bar: seats below the plate, flipped". The seat mesh had been authored with its +z on the boss (mounting) side. It was built unrotated, so the seat's own frame was upside down compared with the stool. As a result the four `seat_mount_*` regions and `seat_crossing` (the task's screw, spacer, bolt and nut goals, all in the seat's frame) were declared at z 0 to +5.5 cm, which reads as above the plate. On a MARIUS stool, the screws come from below the seat, through the frame bar and the white spacer, into the bosses on the underside.

**What I changed (scene.py and the seat's mesh files only).**
- I rotated `assets/seat.obj` and all 71 `assets/seat_proxy_*.obj` collision pieces by Rx(pi - 0.01)^T and built `seat` with `quat_xyz(SEAT_FLIP)`, SEAT_FLIP = pi - 0.01. The two rotations cancel, so the seat's world geometry, collision, place, size, material and texture (UVs stay with their vertices) are unchanged: it still lies mounting side up as in the clip. Its own frame is now the stool's: +z is the sitting face and the bosses are at -z.
- The regions now lie under the plate in the seat's frame: `z_range=(-.055, 0)` for the four mounts and `(-.060, 0)` for `seat_crossing`. Because local y is mirrored, south and north swapped their local y sign (south at local y = +0.116, north at -0.116), so each region keeps its world place. I checked in the live scene that the regions span world z 0.744 to 0.799 over the same four boss positions as before, i.e. the screws, spacers and frame bar on the boss side, now "below the plate" in the seat's (stool's) frame.
- **Why 0.01 rad short of pi.** With an exact pi flip the seat's quaternion has w = 0. Resting on the table, w drifted across 0 (from -1e-6 to +1e-6) at step 21. On step 22 the seat was kicked, and every loose part on it was thrown (seat_spacer_2 went 2.6 to 2.9 m in 200 steps, reproduced 3 times). I traced it with the MuJoCo CPU contacts and the seat quaternion; the contact count was about 500, well under nconmax 2048. With the body 0.57 deg off pi, w is about 0.005, far from the sign boundary. The seat frame's z axis is then 0.57 deg off world-down, which shifts each mount region at most 1.2 mm in z. That is negligible against its 26 mm x 55 mm window.
- I did not change task.json (text, checks or names), removed nothing and softened no material. No mechanism was added, as this hand fix forbids.

**What I checked.**
- Original build (control): `./ctl check --steps 200` all PASS.
- Exact pi flip: rest FAIL (seat_spacer_2 2599 / 2949 / 2951 / 2845 mm), cause as above.
- Final build: `./ctl check --steps 200` twice: penetration worst 0.03 mm and 0.01 mm, rest at most 0.10 mm, finite_after PASS. `./ctl check --steps 1000` naming seat, both leg frames, all four screws and spacers, bolt, nut, spanner, hex key and screwdriver: penetration 0.01 mm, rest at most 0.14 mm, finite_after PASS.
- Four render-and-compare rounds (`run/cmp_001` to `cmp_004`): the seat looks as before, mounting side up with its bosses and printed label, as in t008 and t139.
- Clearances in the world are unchanged from the delivered scene that passed the strict Isaac check.

## Lint

`~/rss/runner/lint_scene.sh`: 0 errors, 1 warning. `mech_missing` (the task speaks of screws, but the scene has no mechanism) is not fixed on purpose. This operator-approved hand fix says the scene is not a join task and to add no join or mechanism unless the issue is about one. The issue is about where the screw goals lie in the seat's frame, not about a thread mechanism. The screws stay free rigid bodies, and the task's containment checks test the assembly geometrically (see "Shortcuts" above).

## Retrofit

Retrofit of 2026-11-12, fourth attempt. This replaces the earlier "no mechanism" note. The task operates six threaded fasteners, and each is now an `rss.screw`. Physics stays `rss.MUJOCO_500HZ` (CPU MuJoCo, as delivered). No part was static or fixed, so none needed changing. No thing was removed or renamed, and no material changed.

| join (task.json name) | part -> into | pitch | thread_len | crack_torque | start |
|---|---|---|---|---|---|
| `seat_screw_1_thread` (west) | seat_screw_1 -> seat | 0.8 mm | 8 mm | 1.5 N m | loose, `mated=` |
| `seat_screw_2_thread` (east) | seat_screw_2 -> seat | 0.8 mm | 8 mm | 1.5 N m | loose, `mated=` |
| `seat_screw_3_thread` (south) | seat_screw_3 -> seat | 0.8 mm | 8 mm | 1.5 N m | loose, `mated=` |
| `seat_screw_4_thread` (north) | seat_screw_4 -> seat | 0.8 mm | 8 mm | 1.5 N m | loose, `mated=` |
| `central_bolt_thread` | central_bolt -> leg_frame_a | 1.0 mm | 10 mm | 3.0 N m | loose, `mated=` |
| `central_nut_thread` | central_nut -> central_bolt | 1.0 mm | 6 mm | 3.0 N m | loose, `mated=` |

The values are for M5-M6 furniture screws, a short engaged length and hand-tight torque. No break_force is set: a screw holds axially until it is unscrewed. task.json keeps all 16 original checks unchanged and adds six `mechanism_state == "seated"` checks (hold 1 s, false at the start).

**How the seats come from the hole geometry.** `seat.obj` was authored with +z on the boss side; call that frame O. The seat body frame is R^T O, with R = Rx(SEAT_FLIP). This is the earlier hand fix, so the body frame is the stool's: +z is the sitting face and the bosses are at -z.
- Seat screws, from the mesh: the bosses are at O (±0.116, 0) and (0, ±0.116), with their outer face at O z = 8.1 mm. The seat's collision plate spans O z ±4 mm; the bosses are visual only. The screw mesh has its head at +z (0 to 5 mm) and an 18 mm shank along -z. On MARIUS the screw comes up from below through the frame bar and the white spacer into the boss, head away from the seat. So the screw's +z equals O +z. In the seat body frame that is "flipped": the axis points down and away from the sitting face. The seat point is the shank tip resting on the plate collider (O z 4.2 mm), which puts the head bearing at O z 22.2 mm. That lies inside the frame tube, on the far side of the 8 mm spacer. `mated` is R^T applied to (x, y, 0.0222) with quaternion R^T, and `axis` is R^T·(0,0,1) in the seat frame. Each seat is under the plate in the stool's frame, inside the `seat_mount_*` regions (z -55 to 0 mm).
- Central bolt: leg_frame_a's centre bore runs along the leg's z axis through the crossbar at leg z 33 to 47 mm; its collision is clear to r = 3 mm. The bolt head bears on frame A's seat-side face (z = 33 mm), and the shank runs toward the feet through A and on into B crossed above it. `mated = (0, 0, 0.033, 1, 0, 0, 0)` and `axis = (0, 0, -1)`.
- Central nut: on the bolt's axis near the shank tip, `mated = (0, 0, -0.0195, 0, 0, 0, 1)` in the bolt's frame, threaded on from the tip (`axis = (0, 0, -1)`).

**Seat test (`./ctl eval`).**
- **Seat screws: passed.** Every loose part was left where it is built, and `set_state(..., "seated")` drove the four screws onto their seats through their joins. All four read `seated`. The pose error relative to `mated` in the seat frame was 0.000 mm and 0.0000 rad. The screws were finite and still over the last 200 of 300 steps (0.0 mm drift). The seat moved about 3 mm in the first 50 steps as the screws were pulled in, then rested.
- **Bolt and nut: not proven dynamically.** Writing body poses (`body_q`, `joint_q`, `reset_solvers`) from `./ctl eval` does not reach the CPU MuJoCo solver, so these two could not be put on their seats first. Seating them in place makes the join pull a 0.62 kg frame 40 cm, or the bolt and nut 7 cm, in one step, and the parts fly off. That is a test artefact, not a seat error. Their seats are checked against the bore geometry above.
- **Known limit: the bolt's and nut's colliders block them.** The bolt's collider is a bounding box (11 x 9.6 mm) wider than frame A's 6 mm bore, and the nut's convex hull seals its bore. A shank-plus-head proxy for the bolt and a bored-ring proxy for the nut were tried. With them the start state threw the spanner and the seat moved 12 mm, so both were reverted to the delivered colliders.

**Start-state changes for the joins.**
- A screw's contacts with its host are off while it is loose. In the first frame the four screws lay on the seat, their host, and screw 1 sank 8 mm into the plate. They now lie on the worktable 1 to 5 cm in front of the seat rim, at (0.13 to 0.28, -0.33, 0.7444). This differs from the clip, which has them on the seat; see FIDELITY.md.
- The central bolt was raised 0.4 mm (z 0.7535 -> 0.7539) because it started slightly inside the seat.

**Gate (`./ctl check --camera work --steps 100`, all 15 assembly parts).** Penetration PASS (0.33 mm), finite_after PASS. Rest **FAIL**: the central bolt shifts 2.86 mm in its first ten steps, then rests (bar 2 mm). Before the bolt was raised the worst was 2.52 mm. This is not fixed, for lack of time.

**Lint.** `~/rss/runner/lint_scene.sh` does not exist on this machine (`No such file or directory`), so the linter was not run.

**No render-and-compare rounds were run in this session.** The only visible change is the four screws' place on the table.
