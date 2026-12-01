
# PART 2 (fixer3b, 2026-11-13): the precision driver must be stowed IN the closed tool case
Ruling (capacity precedent): check the source; if the driver fits in reality, fix the case interior geometry, put the goal driver inside, weaken no check.
Source: clip t=55-60 s (ref/t055.00.jpg, t060.00.jpg): the precision driver is laid in the case tray and the lid is closed over it -> it fits in reality -> GEOMETRY BUG.
Defect: the driver (exported collider 178 x 18 x 20 mm: handle box 80x18x20, shaft 90 x 4, tip) could not fit the closed case: interior 118 x 180 mm with 16.2 mm under the lid top, slot rails at 16 mm pitch (14 mm gaps), and the lid's top panel had no collider (only the rims), so a "closed" lid would pass through a driver anyway.
Edit (staged/twin/assets/tool_case.usda, by f3b/edit_case656.py; pre-edit copy tool_case.usda.pre_f3b):
- tray walls 6 mm taller (top 21 -> 27 mm), lid parts and lid_hinge localPos raised 6 mm with them, side clasp tabs +6 mm: 22.2 mm clear under the lid top.
- interior 3 mm longer at each end (180 -> 186 mm): floor, side walls, end walls, lid top and rims.
- driver bay: the outermost +x slot rail (slotrail6) and its column of 9 visual bits (bit_5_*) removed -> 26 mm clear bay between rail 5 and the wall.
- lid transparent_top gets PhysicsCollisionAPI (it is the solid lid).
No scene.py / task.json change. Goal (goal_f3b.json = goal_fixed.json + driver moved): precision_driver lies in the bay on the tray floor, along the case, (0.046, -0.012, 0.0165) in the tray frame; the case stays closed (lid_hinge 0).
After (re-export, current evaluator): L1 12/12, stable, no joint breaks, start agrees. The driver check is distance(precision_driver, tool_case) <= 0.075 (value 0.050, closest-point gap 8 mm); the task has NO containment check for the driver. Geometrically the goal driver is fully inside the closed case (interior x/y/z clearances 2/4/1.7 mm).
