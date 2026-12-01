# stick_lay gate (l2a) -- 2026-11-15 18:40 UTC
Base: live LATEST ac623a67 / 329fa824 (mech_prims 48a94a73, gap_connector d678cae5, author d4f408b3; planner_lib ee49720b, mech_runtime fe9961e8).
| file | new | live base | change |
|---|---|---|---|
| level2gap/mech_prims.py | 2ad4a6d4 | 48a94a73 | new mech.stick_lay (separate function): grasp the device, place it flat on the sheet, then slow descent + force-limited fingertip presses along the sheet's long axis until the runtime bonds it |
| level2gap/gap_connector.py | 9b028f28 | d678cae5 | registers stick_lay; resolves stick mechanisms via rt.sticks |
| level2gap/author.py | 65709a73 | d4f408b3 | routes stick/adhesive mechanism_state goals to stick_lay (t2 retries at 10 N) |
planner_lib / ext_patches / mech_runtime unchanged. Target groups need graphs re-authored with this author.py.

## Target (template graph)
| group | toolkit | result |
|---|---|---|
| raw_6dd48 g0 (label re-stick) | d1b86b (same 3 files, older planner/runtime) | STRICT: t1 at 5 N (press F 4.1-4.4 N) left 1.47 mm gap, no bond; t2 at 10 N bonded, check passed |
| raw_6dd48 g0 | aa5870 (= live 329fa8 + 3 files) | STRICT (pass_strict true; ran on l4i, 5167 s). run1: bonded in t1. run2: t1 5 N + t2 10 N presses report no bond, a single label node bonded at t=44.4, then budget exceeded in the final check |

## Controls (shared graphs, toolkit aa5870)
9/10 STRICT: 0de508 g9, 1e8670 g1, 4486ab g1, 4f9243 g0, 4f9243 g2, 595c1f g10, 595c1f g13, 16877b g0, 16877b g3.
4f3aa9 g7 FAIL guard finger_force in place.pick_place (screw part); no stick_lay node runs in it, so the stick code is not involved.
This group has never passed for me (earlier runs timed out on budget).

## Caveat: bonding is marginal (runtime tolerance vs contact gap)
In every run the device rests about 1.5 mm above the label's mesh (device bottom 0.7700 vs label top 0.7685; reported nearest 1.46-1.85 mm, also at 10 N).
The runtime bonds a restick node only within pos_tol_m = 1 mm of the body surface. That only happens transiently, and each success so far was a 1-node bond.
The label collider has restOffset 0.5 mm and contactOffset 2 mm, so pressing harder cannot close the gap. That is a runtime/scene parameter question, not a motion one;
a runtime-side fix is proposed in OUT.md. This gate adds only the contact-only primitive and routing.
