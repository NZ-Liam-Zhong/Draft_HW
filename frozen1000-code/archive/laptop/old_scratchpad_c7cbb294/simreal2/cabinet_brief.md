PREVIOUS ATTEMPTS (rebuild requested by the user, 2026-11-09). This sim-vs-real clip was built once already; that
build is kept on the NAS. Build it again, better, using what the first build learned:

- Read the clip as the first build did (it was right): the screen-LEFT upper door opens on its LEFT-edge hinge, the
  green printed food packet goes onto the lower shelf inside, the door closes; then the screen-RIGHT door opens on its
  RIGHT-edge hinge and closes. Both doors are passive revolute hinges with limits (left -110..0 deg, right 0..+110 deg),
  bar handles attached, no motor; a test pushed each door open to its limit and back closed and both work. Keep that.
- The first build's page CRASHED 11 minutes in (SuperDex grid_sdf, building collision SDFs for open/curved background
  meshes such as the sink, faucet, pots and lid). Give such background meshes simple primitive collision shapes (or no
  collision where nothing touches them) from the start. If the page crashes anyway, bring it back as step 1 of the
  method says and keep working.
- Because of the crash the first build finished only 2 of its comparison rounds against the video. Do all of them this
  time: first frame, door open with the shelf visible, packet on the shelf, both doors closed at the end, and a side
  view. Match the cabinet's size and position, the shelves, the rice box, the packet, the counter, sink and cooktop.
- Write task.json checks that also show the doors operate: besides "both hinges closed at the end" (true at the start
  too) and "the packet is on the lower left shelf", describe the open-close cycle of each door in the phases.
