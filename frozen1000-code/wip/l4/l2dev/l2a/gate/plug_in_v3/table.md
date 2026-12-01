# plug_in gate v2 (l2a) 2026-11-15 13:00 UTC -- supersedes scratch/l2dev/l2a/plug_in/ (v1)
Base: LATEST toolkit l2tk_817c4a77. Diffs *.diff are against those live files.
| file | new | live base | change |
|---|---|---|---|
| level2gap/mech_prims.py | 48a94a73 | 045e4aff | new mech.plug_in / mech.plug_out (separate functions); plug_out grasps keep 3 mm head-room to the socket housing |
| level2gap/gap_connector.py | 8c0890f6 | 27f40517 | registers plug_in/plug_out; carry_held: goal spot must leave the holding gripper's palm clear (sets _EXT["goal_fit"]) |
| level2gap/author.py | d4f408b3 | 0a5e5aa1 | routes mechanism_state plugged/unplugged + height/distance on plug parts to plug_in / plug_out |
| level2gap/ext_patches.py | 59bc0f02 | 482c953e | patch 2l: derive_goal skips spots failing _EXT["goal_fit"] (only set by carry_held) |
planner_lib.py unchanged (09ff6d75).
NOTE: plug groups need graphs re-authored with this author.py; the shared pre-authored graphs never call plug_in.

## Results on toolkit ce7b5bff (= 8251d159 + these 4 files with ext_patches on cd7ea05e)
Target (template graphs): EM1-1129 g0 STRICT (plug_out 4 mm, carry_held picked candidate 2/216, 0 finger violations),
0e4b68eb g1 STRICT, 2ae0bd3f g2 STRICT. Earlier (493e45, same plug_in code): 0e4b68eb g1,g2, 2ae0bd3f g1,g2 STRICT.
1f6dace3 g1: still relaxed (charger needs a 90 deg regrasp; no plug_in grasp clear at the mated pose) -- known limit.
Controls (shared graphs): EM1-0114 g9 (the only shared graph using carry_held) STRICT, EM1-0572 g1, EM1-0409 g1, 84a4d2 g0, 7af68b g10 STRICT.
Earlier controls on 493e45: 7/7 strict (+16877b g0).
Rebase check on 817c4a77 (toolkit 7613de51): g8/gc8 6 jobs PENDING -- appended in OUT when done.

## v3 rebase (2026-11-15 13:10 UTC)
gap_connector rebased onto l2b 82cf3ed5 (3-way merge from base 27f40517, no conflicts; my delta byte-identical) -> d678cae5.
Other 3 files unchanged. Test toolkit l2tk_bd8087f1 = LATEST 11a54b8f + these 4 files.
Rebase check on 7613de (817c base): 0e4b68eb g2 strict, EM1-0114 g9 strict, 84a4d2 g2 strict, 7af68b g13 strict (EM1-1129 g0, 2ae0bd3f g1 pending).
On bd8087 (82cf base): 6/6 STRICT (EM1-1129 g0 plug_out, 0e4b68eb g2 + 2ae0bd3f g1 plug_in, controls EM1-0114 g9, 84a4d2 g2, 7af68b g13). 7613de: 6/6 strict.

Plug targets, graphs regenerated with the new author.py (template), on bd8087 (82cf base), all 6:
| group | op | result |
|---|---|---|
| EM1-1129 g0 | plug_out | STRICT |
| 0e4b68eb g1 | plug_in | STRICT |
| 0e4b68eb g2 | plug_in | STRICT |
| 2ae0bd3f g1 | plug_in | STRICT |
| 2ae0bd3f g2 | plug_in | STRICT |
| 1f6dace3 g1 | plug_in | relaxed: palm_contact charger_cable_edge t=15.05 (known limit: charger needs 90 deg regrasp) |
