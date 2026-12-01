# plug_in gate (l2a) 2026-11-15 11:40 UTC
Files (live base = LATEST toolkit l2tk_8251d159):
- level2gap/mech_prims.py    9f15a280 base 045e4aff  (new mech.plug_in / mech.plug_out, separate functions; grip 4 N/finger during push)
- level2gap/gap_connector.py 20acfc0e base 27f40517  (registers mech.plug_in / mech.plug_out nodes)
- level2gap/author.py        d4f408b3 base 0a5e5aa1  (routes mechanism_state==plugged and height/distance-on-plug checks to plug_in)
Test toolkit: jobpool/inputs/l2a/toolkit/l2tk_493e45623c47b10e3efc6d4a1da2d466.tgz (= 8251d159 + 3 files)
NOTE: target groups need re-authored graphs (author.py --template-only); shared pre-authored graphs never call plug_in.

## Target groups (pl4, GM=template graph)
| group | result | how |
|---|---|---|
| 0e4b68eb g1 (adapter_in_outlet) | STRICT | plug_in plugged after 1 push, stays after release |
| 0e4b68eb g2 | STRICT | plug_in plugged after 1 push |
| 2ae0bd3f g1 | STRICT | plug_in plugged after 1 push |
| 2ae0bd3f g2 | STRICT | plug_in plugged after 1 push |
| 1f6dace3 g1 (charger_plug) | relaxed (palm on cable) | no_grasp for plug_in: every grasp collides at the mated pose (charger must turn 90 deg -> needs a regrasp); fallback pick_place. Known limitation, not a regression (was fail before). |
| EM1-1129 g0 | PENDING (claimed) | |

## Controls (pc4, shared graphs, toolkit 493e45)
1e8670 g1, 4486ab g1, 4f9243 g0, 4f9243 g2, 595c1f g10, 595c1f g13: 6/6 STRICT. Pending: 16877b g0, 4f3aa9 g7 (claimed).
Earlier plc1 on the pre-rebase build (1634c5): 7/7 strict (EM1-0697 g0, EM1-0572 g1, EM1-0409 g1, 84a4d2 g0,g2, 7af68b g10,g13).
