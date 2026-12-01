# mech_prims 2852c47f (sticky needs_tool + 24-angle palm sweep) re-test, runtime 10991b7b, pool A/B/D, all 12 groups
| group | 90a24824 (l2v) | 2852c47f | change |
|---|---|---|---|
| caryx__EM1-0725__g3 | DONE False / guard | DONE False / guard: screw_out lid_screw: guard:finger_closing_speed_in_contact lid after 1 strokes | same |
| egoinfinity__Video_1ddaa6de304d__g0 | DONE False / guard | DONE False / guard: guard:palm_contact: palm (kinematic) touched scene bodies at t=234.52s: /root/Objects/frame_screw_top/frame_sc | same |
| egoinfinity__Video_4cf679cbb19b__g0 | DONE False / guard | DONE False / guard: screw_out seat_screw_1_joint: guard:finger_force seat pinch: no palm-clear grasp found around the head (all az | same |
| egoinfinity__Video_91d7dab0ff26__g14 | DONE False / guard | DONE False / guard: guard:palm_contact: palm (kinematic) touched scene bodies at t=25.266s: /root/Objects/frame_1/frame_1_collisio | same |
| egoinfinity__Video_c90edfac4866__g0 | DONE False / primitive | DONE False / primitive: mechanism check 0: no_engage: pinch: only 1.5 mm of the head can be pinched (< 1.8 mm): the pads slide off or  | same |
| openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4__g1 | DONE False / guard | DONE False / physics: connector_bracket: slipped: 4 grasp attempts did not lift the object | CHANGE |
| openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4__g4 | DONE False / guard | DONE False / guard: screw_out camera_screw_1_joint: guard:finger_force desk_aabb pinch: only 1.0 mm of the head can be pinched (<  | same |
| openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4__g5 | DONE False / guard | DONE False / guard: screw_out camera_screw_1_joint: guard:finger_force desk_aabb pinch: only 1.0 mm of the head can be pinched (<  | same |
| openaoe__raw_019fd4ff-99e2-45a7-91b2-14f80e6c9b96_seg_4__g6 | DONE False / guard | DONE False / guard: screw_out camera_screw_1_joint: guard:finger_force desk_aabb pinch: only 1.0 mm of the head can be pinched (<  | same |
| openaoe__raw_019fda26-718f-4642-81ec-5efa0131bc18_seg_1__t0270__g6 | DONE False / guard | DONE False / guard: screw_out screw_1_joint: guard:finger_force device_housing pinch: no palm-clear grasp found around the head (a | same |
| egoinfinity__Video_706f315fba2d__g0 | DONE False / guard (palm into support_ring) | DONE True / STRICT (both ring screws loose) | FIXED (fleet d8057606: budget) |
| openaoe__raw_019fd5fb-cffa-4e2e-a481-a229fc4acaaf_seg_1__t0083__g2 | DONE False / primitive needs_tool | DONE False / primitive needs_tool (palm-clear none; twist sticky 'earlier in this episode') | same (expected) |

Summary: 12/12 back. No strict regression. 706f g0 now STRICT (was guard under 90a24824, budget on fleet d8057606). 019fd5fb g2 needs_tool as expected. 019fd4ff g1 guard -> physics (screw marked needs_tool, bracket then slips because the screw is still in). Other 9 unchanged. No palm contact inside any twist.
