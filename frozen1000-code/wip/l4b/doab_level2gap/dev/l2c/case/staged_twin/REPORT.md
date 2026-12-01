# Round-device cleaning twin

## Shortcuts and departures from the reference

- The free background `tablecloth` contacts the fixed bench and fixtures only, in its own SuperDex island. Contact with loose objects, hands, and other deformables is disabled. The rigid bench supports the loose objects; loads do not pass through this cloth. This avoids the cloth climbing through the thin shells during initialization.
- `wipe_packet` uses the shipped bag shell with a custom open, hidden underside. A free rigid `packet_contents` block approximates the unseen compressed contents. The swab supply box is placed directly on the table at `(0.480, 0.420)`, about 129 mm right and 56 mm back from its inferred stacked location. Its packed spare swabs are visual geometry belonging to the box.
- The first-frame cotton swab rests inside the housing's left cavity instead of floating in the omitted person's grip. Its cotton heads are rigid visual geometry. The battery and PCB details belong to the rigid shell assembly; the three deformable electrical leads have free ends rather than solder constraints.
- Small tools and screws use flat contact proxies; the bowl has a floor and convex wall sectors preserving its cavity. The folding cover has a real passive hinge with limits 0–175 degrees. The housing has a free base, and all loose objects and deformables remain free.
- The requested YAM bimanual replaces the operator, mounted on a separate pedestal on the operator side. No human body, robot routine, take, scripted object motion, grasp attachment, or extra finger collider was added.

## What still differs from the reference

The PCB chips, ports, moulded ribs, screw wells, stitching, supply-box transparency and package printing are approximate. The rear cover remains about 8% short in image height. The grid and cloth folds are procedural, and the wipe has shallow authored creases rather than the exact bunching in the clip. The supply box is displaced as described above.

The camera is fixed to an estimated first-frame viewpoint; the head-mounted phone moves in the clip. The table fills the background, with assumed legs and a brown floor beyond it. The neutral soft-panel/dome light approximates the exposure but not the exact warmth, direction, highlights, or the person's reflections/shadows in the green bowl. No photograph is used as a texture: `grid_cloth.png` and `packet_print.png` are generated material patterns, not frame projections.

Motion and cleaning are not performed, as requested for this batch. Dirt removal is not modeled. `task.json` records the cleaning phases and terminal pose proxies; those proxies alone cannot establish wiping coverage or the intermediate swab placement.

## Readings judged

The whole clip was inspected on `ref/contact.jpg` (24 tiles, every 0.9 s), with anchors at 0, 3, 7, 9, 14, 18, and 20.96 seconds. The visible wipe pickup occurs earlier than the coarse dataset annotations, and the operator regrasped a swab for the final fine-cleaning pass.

The current visual baseline is `run/cmp_005_beside.png` and `run/cmp_005_look.png`: rear-cover size ratio 0.95, offset 3 px right / 3 px low, IoU 0.89; bowl ratio 0.98, offset 7 px right / 5 px high, IoU 0.93. `run/snap_003.png` was inspected from the side for support and robot clearance.

Final gate (`run/check_final.json`), every free item explicitly named, 100 steps = 2 simulated seconds: **all PASS**. Builds, finite state, camera aspect, objects present and finite-after all pass; worst penetration **0.47 mm** (housing/swab; 1 mm bar); worst drift **0.68 mm** (2 mm bar). The last save built successfully. The page is left paused in the initial state.

Both task checks were measured false initially in `run/start_measures.json`: wipe minimum height 0.750593 m (below 0.785 m) and wipe-centroid distance 0.224570 m (above 0.200 m). The live-page gate checks the declared Newton/MuJoCo/SuperDex scene; an external Isaac Sim export test was not run here. No take or strip exists because this batch explicitly excludes routines.

## Assumptions

`ref/camera.json` actually contains intrinsics only and explicitly says there are no camera poses. The supplied intrinsics are used directly: 1920×1080, fx=737.463745, fy=700.000044, principal point `(960,540)`, vertical FOV 75.295 degrees. The estimated camera eye is `(-0.119595, 0.031388, 1.165428)` m. The table-grid pitch was assumed to be 50 mm; it is a scale estimate, not a known measurement.

The scene uses the void/world frame, with table top z=0.750 m and the main housing near `(0,0)`. Assumed major dimensions are: table 1.32×1.02 m; housing diameter 168 mm; rear cover diameter 158.4 mm; folding cover diameter 138.9 mm; bowl diameter 199 mm and height 61 mm; battery length 72.8 mm and diameter 20.2 mm; wipe about 67×90 mm; packet 218×121 mm. The battery is only an approximate scale cue, not an identified cell standard.

Rigid plastic/metal geometry is used for the shell, mounted electronics, cover, tools, screws and containers. The folio cover is jointed. `cleaning_wipe` and `tablecloth` use `robosimstudio_materials.cloth`; `wipe_packet` uses the bag material and SuperDex shell implementation via `packet.py`; the black, white and red leads use the rod/cable material. Assumed shell Young's moduli are 10 MPa for the wipe, 2 MPa for the tablecloth and 0.2 MPa for the wrapper. Leads have 0.65 mm radius and 2 MPa modulus. Masses, friction, fabric thicknesses, exact depths and all hidden geometry are estimated rather than calibrated; their authored values are in `scene.py` and the supplied assets.
