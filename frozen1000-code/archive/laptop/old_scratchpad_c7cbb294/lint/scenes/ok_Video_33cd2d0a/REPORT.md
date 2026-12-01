# egoinfinity__Video_33cd2d0ab3df

## What still differs from the reference

The main mechanical limitation is the fastening model: smooth screw shanks in open clearance holes replace helical threads and clamp torque. A policy can pull a screw out without unscrewing it. The twin reconstructs the assembled first frame and the removable components; it does not establish a faithful screw-turning benchmark.

The white tray, circular support ring, crossed tubular frames, fasteners and Allen key are present. The tray has a shallow rim, rolled lip, underside seating bead and small pierced wall hole. Its pressed transitions and highlights remain cleaner and flatter than the real tray. Frame bars use square-edged primitive sections and approximate mounting lands; the real ends are more rounded. The ring section and bolt sockets are simplified.

Behind the tray are two dark monitors with stands and small bezel labels, a keyboard, pale desk and wall, a dark left panel, a right cabinet and a power strip. Monitor angles, keyboard legends and screen reflections differ; thin background power cords and small clutter are omitted. The left dark unit is a thin background panel because its depth is not established. Lighting is brighter and reasonably similar in exposure, but more neutral and even than the reference's warm light from the left; the shadow direction and specular gradient differ.

The excerpt ends with the crossed frame still upright while its final fastener is handled. Complete frame separation is the dataset's stated intent, not an observed final state. task.json therefore scores the visible endpoint: tray and support ring detached and placed on the right desktop. Fastener turning and frame loosening remain annotated phases. No motion routine or take was requested or created.

## Shortcuts and departures from the reference

All nine handled things are independent free rigid bodies: tray, support_ring, frame_a, frame_b, ring_screw_1, ring_screw_3, top_cross_screw, bottom_cross_screw and allen_key. The two welded leg/bar assemblies are each one compound rigid body. There are no object motors, attachment constraints, latches, springs, scripted object poses or extra finger colliders. Gravity, ordinary contact and friction support the initial assembly.

The through-holes are 6.6 mm square clearance holes around 4.4 mm shanks. Coplanar mounting lands, two small support plugs and a 2.5 mm underside tray bead approximate partially hidden real support features. The hoop uses an 8 by 4 mm section. These support/contact dimensions were chosen to avoid a precarious tray balance and are assumptions, not measured manufacturing details. The parts stay removable.

The required yam_bimanual replaces the person's reach. Its mount is (-0.50, 0, 0.20) m in the desk frame, on two solid pedestals. The two first-joint home angles are +1.2 and -1.2 rad to keep the folded hands outside the reference view. No human body is modeled and no grasp performance is claimed.

No texture was cropped from any reference frame. assets/monitor_label.png is a generated DELL text label on each bezel. All other surfaces use geometry and plain material colors. No reference image is projected onto scene geometry.

## Readings judged

Reference: ref/contact.jpg covers the whole 88.57 s clip; ref/timeline.json marks the phases, with the last still ref/t088.53.jpg. ref/contact_details.jpg shows the central, ring and lower-frame fastener contacts.

Accepted visual readings: run/cmp_006_look.png, run/cmp_006_beside.png and run/snap_007_vs_ref.png, against ref/t000.00.jpg. The manually drawn ref/tray_mask.png avoids an unreliable white color key. Tray overlap is 0.85 IoU, width ratio 0.98, height ratio 0.99, centre 4 pixels left and 3 pixels low. Mask edges near the occluding leg are approximate. run/snap_005.png and run/snap_006.png were inspected for the complete scene, feet, tray seating, robot pedestals and background clearance.

run/cmp_005_beside.png had a transient dark table render inconsistent with the model's white color arrays and the other cameras. It was rejected; a fresh ego snapshot and comparison confirmed the white materials without changing the scene or restarting the page.

Final gate, log entry 14, saved in run/final_check.json, after the last scene edit:

```
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       ego 896x504, fov 35 deg; clip 896x504
PASS  objects      all of frame_a, frame_b, support_ring, tray, ring_screw_1, ring_screw_3, top_cross_screw, bottom_cross_screw, allen_key are in the scene
PASS  penetration  worst overlap 0.05 mm between bottom_cross_screw and frame_b (bar 1 mm)
PASS  rest         nothing moved more than 1.56 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

100 control steps are 2.0 simulated seconds. Every free part is named in the gate; the worst drift is the bottom crossing screw. The prior support/penetration failure mode was checked explicitly. No final FAIL is accepted. Physics uses MuJoCo's C solver at 500 Hz with contact/constraint capacity 4096 and CUDA graph capture disabled; RTX renders the pictures.

run/task_initial_measurements.json records both task containment values as 0.0 at simulation time 0, with the final scene.py SHA-256. Both holds_at_start values are false. All task object and region names resolve. The live page is left loaded, finite, paused and reset to the assembled start, with no pending save. No take or strip exists under the batch's no-motion instruction.

## Assumptions

No physical dimension or mass was supplied. All geometry, placement, friction, material parameters and camera calibration are inferred assumptions; scene.py and geometry.py contain the complete values. Principal dimensions are:

| Item | Assumed value |
| --- | --- |
| Tray | 450 mm outside diameter, 2 mm floor, 24 mm wall plus rolled lip |
| Upright table | approximately 528 mm high; 17 mm tubes with 19 mm flat foot plugs |
| Support ring | 416 mm centreline diameter, 8 by 4 mm section |
| Fasteners | two opposed ring screws plus upper/lower crossing screws; 18/22 mm smooth shanks, nominal 9.6 mm heads |
| Allen key | approximately 64 by 22 mm, 3.4 mm square section |
| Desk | 740 mm high, 930 by 1800 mm top, 30 mm thick |
| Masses | each frame 0.8 kg; tray 0.55 kg; ring 0.16 kg; ring screws 4 g; crossing screws 5 g; key 15 g |
| Friction | approximately 0.6–0.7 sliding coefficient on handled parts and desk |

The scale follows the tray/hand and tube/diameter ratios; depth and background dimensions are not calibrated. The fastener count follows the repeated opposed ring contacts and two crossing contacts, with some occlusion. Plastic foot/end plugs are treated as rigid because no compression is visible.

The dataset's flexible tag does not correspond to visible bending of the handled table. Painted metal tray, hoop, frames, screws and tool are rigid; desk and surrounding fixtures are static rigid geometry. No cloth, rope, bag, soft body or other deformable is substituted for these metal parts.

The ego camera is 896 by 504 pixels with 35-degree vertical field of view, world eye (-0.63, -0.045, 1.285) m, target (0, 0.012, 1.194) m and a small roll. LAB lighting uses key_intensity 2.3 and neutral ambient (3.2, 3.2, 3.2), which are renderer parameters rather than measured illumination. White paint uses roughness 0.32 and metallic 0.05.

tray_parts_area is the right desktop, x [-0.39, 0.46], y [-0.86, -0.26], z [0, 0.080] m in the work-surface frame. Its initial containment values are false and its intended final values are true for the detached tray and ring. The toolkit rigid containment measure tests the body reference centre; it does not measure thread torque or prove complete frame disassembly. frame_parts_area is an unscored region reserved for a possible later full-disassembly task.

## Retrofit

Added four `rss.screw` mechanisms in `scene.py` to model the threaded fasteners operated with the Allen key during tray-table disassembly:

1. `ring_screw_1_thread` (`rss.screw('ring_screw_1_thread', 'ring_screw_1', 'frame_a', pitch=0.0008, thread_len=0.012, crack_torque=0.4)`):
   - **Why**: `ring_screw_1` passes through the northeast mounting tab clearance hole of `support_ring` (`a = pi/4`) and threads into `frame_a`'s stepped mounting land and upper bar, clamping `support_ring` down onto `frame_a`. In the clip, it is unscrewed with the Allen key and removed (`"seated"` -> `"loose"`) so `support_ring` can be lifted off.
   - **Parameters & loads**: M4.5-scale pitch `0.8 mm/turn` (`0.0008 m`), engaged thread length `12 mm` (`0.012 m`, below the 4 mm ring tab along the 18 mm shank), loosening crack torque `0.4 N m` (appropriate for finger-turned short Allen key operation). Resting weld load over 100 steps is `~0.50 N` force and `0.0 N m` torque.

2. `ring_screw_3_thread` (`rss.screw('ring_screw_3_thread', 'ring_screw_3', 'frame_a', pitch=0.0008, thread_len=0.012, crack_torque=0.4)`):
   - **Why**: `ring_screw_3` passes through the opposing southwest mounting tab hole of `support_ring` (`a = 5*pi/4`) and threads into `frame_a`, securing the opposite side of `support_ring`. It is unscrewed and removed (`"seated"` -> `"loose"`) prior to detaching `support_ring`.
   - **Parameters & loads**: Pitch `0.8 mm/turn` (`0.0008 m`), engaged thread length `12 mm` (`0.012 m`), loosening crack torque `0.4 N m`. Resting weld load over 100 steps is `~0.44 N` force and `0.0 N m` torque.

3. `top_cross_screw_thread` (`rss.screw('top_cross_screw_thread', 'top_cross_screw', 'frame_a', pitch=0.0008, thread_len=0.008, crack_torque=0.5)`):
   - **Why**: `top_cross_screw` passes downward through the central clearance hole of `frame_b`'s upper bar and threads into `frame_a`'s upper bar at the central crossing, clamping `frame_b` to `frame_a`. In phases 3 and 7 of the clip, it is cracked with the Allen key, unscrewed completely, and removed (`"seated"` -> `"loose"`).
   - **Parameters & loads**: Pitch `0.8 mm/turn` (`0.0008 m`), engaged thread length `8 mm` (`0.008 m`, the thickness of `frame_a`'s upper bar), loosening crack torque `0.5 N m`. Resting weld load over 100 steps is `~0.37 N` force and `0.0 N m` torque.

4. `bottom_cross_screw_thread` (`rss.screw('bottom_cross_screw_thread', 'bottom_cross_screw', 'frame_a', pitch=0.0008, thread_len=0.006, crack_torque=0.5)`):
   - **Why**: `bottom_cross_screw` passes downward through the central clearance hole of `frame_b`'s lower bar and threads into `frame_a`'s lower bar. In phase 8 (`75.4–88.57 s`), the person turns it with the Allen key to loosen the lower crossing while the crossed leg frames remain upright and pinned by the screw at the end of the excerpt (`"seated"` -> `"threaded"`).
   - **Parameters & loads**: Pitch `0.8 mm/turn` (`0.0008 m`), engaged thread length `6 mm` (`0.006 m`, the thickness of `frame_a`'s lower bar), loosening crack torque `0.5 N m`. Resting weld load over 100 steps is `~0.56 N` force and `0.0 N m` torque.

No mechanism is added to `tray`: in the reference clip (`0.0–3.8 s`), the tray simply rests by gravity on `support_ring` (guided by its underside seating bead) and is lifted straight off with one hand without unfastening or unsnapping anything.

Physics uses `rss.MUJOCO_500HZ` (with `nconmax=4096, njmax=4096, enable_multiccd=True` on the standard MuJoCo-Warp backend so the stiff `SCREW_ROW` weld constraints are solved natively without CPU-GPU float32 state-copy jitter). Verified with `./ctl check --camera ego --steps 100 --object frame_a --object frame_b --object support_ring --object tray --object ring_screw_1 --object ring_screw_3 --object top_cross_screw --object bottom_cross_screw --object allen_key`:

```
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       ego 896x504, fov 35 deg; clip 896x504
PASS  objects      all of frame_a, frame_b, support_ring, tray, ring_screw_1, ring_screw_3, top_cross_screw, bottom_cross_screw, allen_key are in the scene
PASS  penetration  worst overlap 0.03 mm between frame_a and support_ring (bar 1 mm)
PASS  rest         nothing moved more than 0.14 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

