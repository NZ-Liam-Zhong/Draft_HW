# Class 1: snap with `mated=` on a body-less static part (slab) -- diagnosis, prototype, before/after

PROPOSAL ONLY. Nothing deployed. Prototype = a patched copy of the robosimstudio package used for STAGED re-exports on
rss-fix-l4h (~/rss/fixes/_exporter/pkg, put first on the exporter's path); production code untouched.

## Root cause (it is in RoboSimStudio's mechanism build, not in the USD writer)
`scene.py` writes e.g. `slab('black_socket', at=(-.205,.203,.818), ...)` and
`rss.snap('new_toner_seat','black_socket','black_toner_new', state='separate', mated=(0,-.253,0,*q))` -- `mated` is
"b in a's frame", and the author gave it in the socket's frame (old toner = socket + (0,-.253,0)).
A slab owns no body, so `resolve_part` returns -1 (the world) and `relative_pose(None, b)` is world: the mated pose is
taken as a WORLD pose, (0,-0.253,0) = in the floor. This is wrong in the RoboSimStudio twin as well (the new toner can
never seat there either); the exporter copies `m.rel_pose` faithfully into both the disabled FixedJoint frame and the
`rss:mechanism` descriptor (`params.rel_pose`, bodies `/root`), so Isaac / doab_eval inherit it.
A static part that DOES own a body keeps its body frame and is unaffected; a snap built joined (old toner) computes
rel from the start poses and is unaffected.

## Change (static_mech_mated.diff, robosimstudio/scene/mechanisms.py, 30 lines)
When `spec.mated` is given and part a resolves to -1, compose `mated` with the static entity's spec xform
(`EntityStatic.spec.xform`, the slab's `at`). The exporter needs no change: it re-exports `m.rel_pose`.
Re-export every scene with a separate `mated=` snap/plug on a slab (static scan: static_mech_suspect).

## Before (shipped) / after (staged re-export with the patched library)
mated pose in world (descriptor rel_pose; part a = /root) vs where the old toner is seated:

| scene | before mated | after mated | old toner seat | L1 before | L1 after | gates after |
|---|---|---|---|---|---|---|
| Video_ed2a305838d7 | (0,-0.215,0) | (-0.205,0.050,0.897) | (-0.205,0.050,0.897) | 5/7, replacement_toner_seat=separate | 6/7, snapped | all pass |
| Video_a0b9a4aead96 | (0,-0.253,0) | (-0.205,-0.050,0.818) | same | 6/8, new_toner_seat=separate | 7/8, snapped | all pass |
| Video_96e0ff4daf70 | (-0.179,-0.236,0.004) | (-0.179,0.012,0.809) | same | swap goal 3/8, separate | 4/8, snapped | all pass |
| Video_acddec63918a | (0,-0.312,0) | (-0.213,-0.045,0.877) | same | swap goal 3/7, separate | 4/7, snapped | roundtrip fails (also fails shipped) |
| ae9b57fed79c... | (0,-0.199,0) | (-0.183,0.015,0.803) | same | swap goal 2/5, separate | 3/5, snapped | all pass |

Every run: stable, finite, nothing moved > 20 mm, measure_start agrees with every holds_at_start.
L1 goals: ed2a / a0b9 = the saved Level 1 goals; the other three = a "swap" goal (new toner at the old toner's seat with
its snap joined, old toner at the new toner's resting start pose) -- only the mechanism checks are meaningful there.
Remaining L1 failures are NOT this defect: the printer sleep/power checks are button SEQUENCES (awake->asleep, 2
presses) that Level 1 cannot show (no history), and the swap goal does not place paper / covers.
Unpatched re-export control (same exporter, no library patch): unchanged, still in the floor (results under control/).
