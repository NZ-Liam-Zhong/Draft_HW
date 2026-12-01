# Check-rigor rubric v2 (frozen-1000, approved 2026-11-21)

Purpose: the benchmark grades robot policies on new real-world tasks. Checks must be strict and truthful about the outcome, and generous about how the outcome was reached.

| Tier | Question it answers | Where | Effect |
|---|---|---|---|
| **CORE** | Would a person look at the end state and say the task is done? | Level 1 gate | All CORE checks must hold together for the hold window |
| **DETAIL** | Was it done the way the video did it (exact spot, tightness, neatness)? | Level 1, scored | Reported as a fraction. Never gates |
| **PROCESS** | What happened on the way (pressed, turned, wiped, order, counts per episode)? | Level 2 | Never gates Level 1 |

"At rest", "released" and "hands clear" are one generic Level 1 settle rule, not task checks.

## Hard rules
1. **Every outcome named in the instruction has a CORE check.** This includes secondary end-state clauses ("leave the tools on the table", "lay out the next bag", "close the drawer"). A CORE check can get a meaning-based tolerance. It is never dropped, scored-only or moved to Level 2.
2. **Twin can't reach a CORE state = twin defect (FLAG-T).** The tier stays. The rubric overrides earlier rulings when the closure or packing is the task's stated outcome. A scene that then fails is marked **PROVISIONAL** while it is fixed, not dropped.
3. **Clip ends mid-action:** CORE follows the instruction, not the last frame.
4. **"Closed" never counts from a mechanism_state alone.** It needs a geometric check: lips together (gap ≤ max(5 mm, 10% of mouth) over ≥ 80% of the mouth length), or the flap past the fold line. A snap, plug or screw state counts as geometric only when the grader checks the mated pose (≤ 5 mm, ≤ 5°). A seal or stick state never does.
5. **Counts.** End-state counts are CORE. Episode counts are PROCESS. Bulk transfers ("pour the pins", "sweep the scraps") need ≥ 90% of the items, never a hand-picked few.
6. **One CORE per meaning.** If a second check measures the same outcome (a region and a distance, a snap and a landmark), it becomes DETAIL.
7. **Interchangeable items are counted, not named.** Write "any 4 cartons in each mailer". Accept every valid assignment of items to slots, sockets or holes.
8. **Preservation clauses are DETAIL,** unless the instruction is about not disturbing something ("leaving the other adapters inserted").
9. *(Proposed, needs OK.)* **Changes the sim does not model** (wiped, stamped, inked). These are CORE when they are the instruction's outcome. They are read at the end from an accumulator: coverage, or a per-item stamped flag. The Level 1 goal must be able to set that accumulator, otherwise the scene is PROVISIONAL. Pure actions (inspect, try fitting, wake then sleep) are PROCESS.

## Meaning-based tolerances
- Set tolerances from the object and the meaning, never from the video's final pose or distance.
- **Inside** = in the cavity, from the floor to the rim. For a rigid body the grader tests the origin, so a 0.95 threshold is really 0 or 1; say so, or use the vertex mode. For soft bodies: centroid in the region and ≥ 0.8 of vertices (film), ≥ 0.9 (cloth), ≥ 0.95 for rigid contents in a soft container.
- **On X / stacked** = supported by X with ≥ 50% footprint overlap. Exact slot fill is DETAIL.
- **Beside / near** ≈ one object width. **Left/right of** = the half-plane relative to the reference object; a distance alone is not enough. **Separately / apart** = not inside and not touching.
- **Upright** = tilt ≤ 25° when the instruction names or implies it. Tighter limits, "aligned" and "parallel" are DETAIL.
- **Rigid revolute closures** (lids, box flaps): within about 5–10° of fully closed.
- **Neat, in a row:** order and membership are CORE when named. Spacing and straightness are DETAIL.

## Flags
**U** unmeasurable · **W** measures the wrong thing (can pass with the outcome absent, or fail with it present) · **T** twin defect · **S** scope differs from the instruction · **N** negative control: the outcome is already true at the start, or nearly true.

## Rollout requirements
**#5 Negative control.** Evaluate the CORE checks on the start state and on a "robot does nothing" rollout. The CORE conjunction must FAIL in both. Each CORE change-clause must fail at the start by a clear margin: more than 25% of its threshold, or more than 2 cm. A CORE check that holds at the start is allowed only as a qualifier tied to a failing change-check on the same object (for example "upright" with "on the plate"). Anything else is **FLAG-N**: the outcome is not being measured. It is respelled, or moved to PROCESS when only its history can show it.

**#6 Grader validity.**
- (a) No check arg is silently ignored, and the guard covers every measure, encircles and fill_fraction included.
- (b) "Closed" needs geometry (rule 4).
- (c) Alternative valid solutions pass: items are counted, not named; any valid slot, socket or side is accepted; there is no single-pose replication.
- (d) Repeatability: the same end state gets the same verdict across runs and grader versions. History args give the same result (pending) everywhere.
- (e) Thresholds mean what they say (the rigid origin-versus-fraction semantics are stated).

## Rollout criteria (a scene ships for policy rollout only when all hold)
1. **Physics ready.**
   - The start state is at rest: rest gate passes, no drift beyond 2 mm.
   - Nothing overlaps.
   - Mechanisms are real (snaps, plugs, screws, seals, hinges with breakable mated poses).
   - Materials are real, and no task object is a rigid stand-in.
2. **CORE target state.** It passes Level 1 three times out of three. It is not knife-edge: it still passes after small nudges (±5 mm, ±3°, ±10% on each CORE subject), so a correct policy is not failed by settling noise.
3. **Doable.** A floating gripper can go from the start to the goal: reach, grasp and clearance with no teleports, run as a scripted or planner rollout.
4. **Mechanisms operable at realistic forces.** Every CORE mechanism can be actuated in the rollout runtime (mech_actuate) within human-plausible forces and torques: snaps ≤ ~30 N, plugs ≤ ~60 N, a hand torque for screws. The goal must not only be reachable by enabling joints.
5. **Negative control passes** (#5): measured, not author-declared. A start run and a robot-idle run are stored with the scene.
6. **Grader validity passes** (#6). Every CORE check is linted against the instruction: every named clause has a CORE check, and a permutation test of interchangeable items gives the same verdict.
