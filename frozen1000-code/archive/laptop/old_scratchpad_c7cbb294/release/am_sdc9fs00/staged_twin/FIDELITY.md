# Fidelity: MARIUS stool assembly (hand fix, 2026-11-07)

This hand fix changed only the seat's own body frame (mesh and body rotated together, so its place, shape and look stay the same) and the seat-attached mount regions. The rows below are from the four compare rounds of this session: `run/cmp_001` (work vs t008), `cmp_002` (opening vs t000), `cmp_003` (work vs t042) and `cmp_004` (side vs t139). The other rows record the delivered scene as it renders now. Nothing else was changed.

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| perforated seat | seat | Y | 1 / 1 | Y | Y | 0.32 m disc, 8 open holes, 4 screw bosses; mounting side up as in the clip (bosses and printed label face up, label at the rim on the right) |
| leg frame (U tube) | leg_frame_a, leg_frame_b | Y | 2 / 2 | Y | Y | white tubes; stacked parallel to the left of the seat |
| central bolt | central_bolt | Y | 1 / 1 | Y | Y | loose on the seat |
| central nut | central_nut | Y | 1 / 1 | Y | Y | loose on the seat |
| seat screws | seat_screw_1 ... seat_screw_4 | Y | 4 / 4 | Y | Y | loose on the worktable just in front of the seat (retrofit: moved off the seat, see REPORT.md Retrofit; the clip has them on the seat) |
| white spacers | seat_spacer_1 ... seat_spacer_4 | Y | 4 / 4 | Y | Y | grouped on the seat as in t008 |
| screwdriver (blue/black) | screwdriver | Y | 1 / 1 | Y | Y | on the bench |
| flat spanner | spanner | Y | 1 / 1 | Y | Y | on the seat |
| hex key | hex_key | Y | 1 / 1 | Y | Y | on the bench beside the seat rim |
| worktable | worktable, table_leg_0 ... table_leg_3, table_front_rail | Y | 1 / 1 | Y | Y | white top |
| keyboards and monitors | keyboard_*, monitor_*, background_* | Y | 3+4 / 3+4 | Y | Y | black, raised keys |
| printer carton | carton_* | Y | 1 / 1 | Y | Y | open flaps, drawn print |
| whiteboard, partition, walls, floor | whiteboard*, partition*, back_wall, left_wall, floor* | Y | - | Y | Y | reconstructed geometry |
| rear machine and handwheel | machine_*, machine_handwheel | Y | 1 / 1 | Y | Y | simplified |
| bottles | bottle_* | Y | 3 / 3 | Y | Y | rigid shells, no contents |
| blue chair | chair_* | Y | 1 / 1 | Y | Y | rigid background |

## Known differences

- The clear packing bag, computer cables and small clutter are left out (unchanged from delivery; see REPORT.md).
- The light is neutral and even; the clip has warmer, directional light.
- The person is not modelled; the YAM pair stands at the operator's place.
