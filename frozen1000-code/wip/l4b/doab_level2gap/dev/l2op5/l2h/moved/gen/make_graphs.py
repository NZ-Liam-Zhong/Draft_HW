"""L2h: authored gap v3 graphs for the moved Level 2 groups of caryx__EM1-0770 (K 3,4,5) and caryx__EM1-0796 (K 4,5)."""
import json, sys
from pathlib import Path
OUT = Path(sys.argv[1])

def chain(steps, verify=True):
    nodes, edges, prev = {}, [], "START"
    for i, (tool, ins) in enumerate(steps + ([("verify.check", {})] if verify else [])):
        nn = f"s{i:02d}_{tool.split('.')[-1]}"
        nodes[nn] = {"type": "tool", "tool": tool, "inputs": ins}
        edges.append([prev, nn]); prev = nn
    nodes["ok"] = {"type": "noop"}
    edges += [[prev, "ok"], ["ok", "END"]]
    return {"skill": "generic", "inputs": {}, "outputs": {}, "nodes": nodes, "edges": edges,
            "conditional_edges": {}, "exit": {"router_field": None, "success_values": ["ok"]}, "on_error": "failed"}

def graph(sid, desc, groups, grippers, notes):
    wf = {"version": 3, "meta": {"name": f"{sid}_level2", "grippers": grippers, "authored_by": "l2h (hand-authored)",
                                 "description": desc, "try_notes": notes},
          "nodes": {}, "edges": [], "conditional_edges": {}, "subgraphs": {}}
    for k, tries in groups.items():
        for i, (sn, steps) in enumerate(tries, 1):
            wf["subgraphs"][f"g{k}_{sn}"] = chain(steps)
            wf["nodes"][f"g{k}_try{i}"] = {"type": "subgraph", "ref": f"g{k}_{sn}"}
            nxt = f"g{k}_try{i + 1}" if i < len(tries) else f"g{k}_fail"
            wf["conditional_edges"][f"g{k}_try{i}"] = {"router_field": "exit", "mapping": {"ok": f"g{k}_done", "failed": nxt}}
        wf["nodes"][f"g{k}_done"] = {"type": "end", "status": "success"}
        wf["nodes"][f"g{k}_fail"] = {"type": "end", "status": "failure"}
    wf["edges"] = [["START", f"g{list(groups)[0]}_try1"]]
    return wf

# ---------------------------------------------------------------- EM1-0770 (jar + flat wooden lid lying stepped side up)
L = "wooden_lid"
SEAT70 = [0.0, 0.0, 0.69398, 0.0, 0.0, 0.0, 1.0]           # jar (origin 0,0,0.5712, identity) + snap rel_pose p (0,0,0.10678) + 16 mm: the pad under the pinched rim
# clears the jar rim (cap overhangs the rim < pad depth); the lid is let go just above its seat and mech.snap presses it home
HOME70 = [-0.0436, 0.1545, 0.5981, -0.8526, 0.5225, 0.0, 0.0]  # released start pose of the lid (stepped underside up), +14 mm (pad under the pinched rim)
W_HOLD = ("sim.wait", {"seconds": 0.9})                      # ever_held / any_past_interval: hold_s 0.5 + 0.3
def seat70(over=0.03, force=10.0, grab="pick"):
    if grab == "pick":     # r70_3a: after the slide the planner finds side grasps on the overhanging rim (18 valid)
        g = ("grasp.pick", {"object": L, "g": 0, "rank": 0, "mode": "hold", "lift": 0.02})
    else:
        g = ("grasp.edge_pinch", {"object": L, "g": 0, "lift": 0.02, "force": force, "flange": True})
    return [("place.slide_to_edge", {"object": L, "g": 0, "overhang": over, "force": 8.0}),
            g,
            ("place.carry_held", {"object": L, "g": 0, "goal": SEAT70}),
            ("mech.snap", {"mechanism": "jar_lid_snap", "g": 0}),
            W_HOLD]
# removal: no planner grasp fits the seated lid (cap overhangs the jar rim by < 2 mm) and pulling it lifts the 0.27 kg
# jar (snap 10 N): gripper 1 pinches the jar handle's outer bar side-on (hand-planned; handle at jar-local
# (-0.033, -0.054), z 0.035-0.075), gripper 0 grips the lid top-down across its 77 mm minor axis (jar-frame y; fingertips
# 2 mm above the cap underside) and lifts it off; hand-over in free air to an edge pinch of gripper 1, which carries it
# back turned stepped side up to its start spot (let go 14 mm up: the lower pad is under the rim).
JAR_HANDLE70 = [-0.0333, -0.0544, 0.6262]
Q_JAR_HANDLE70 = [0.61885, 0.34209, -0.61885, 0.34209]     # fingers radially in, jaws tangential across the bar
LID_TOP70 = [0.0, 0.0, 0.6988]                             # seated lid, TCP 15 mm above the fingertips
def remove_return70(lid_force=20.0):
    return [("robot.approach", {"g": 1, "position": JAR_HANDLE70, "quat": Q_JAR_HANDLE70, "standoff": 0.06,
                                "open_width": 0.04, "speed": 0.03}),
            ("robot.close", {"g": 1, "force": 20.0, "mode": "hold"}),                    # steady the jar
            ("robot.approach", {"g": 0, "position": LID_TOP70, "quat": [0.0, 0.0, 0.0, 1.0], "standoff": 0.06,
                                "open_width": 0.085, "speed": 0.02}),
            ("robot.close", {"g": 0, "force": lid_force, "mode": "hold"}),
            ("robot.lift", {"g": 0, "dz": 0.05, "speed": 0.02}),                          # snap breaks at 10 N
            ("grasp.release", {"g": 1}),
            ("robot.lift", {"g": 0, "dz": 0.04, "speed": 0.03}),
            ("grasp.edge_pinch", {"object": L, "g": 1, "lift": 0.0, "force": 10.0, "flange": True}),  # hand-over
            ("grasp.release", {"g": 0}),
            ("place.carry_held", {"object": L, "g": 1, "goal": HOME70}),  # turned back stepped side up, beside the jar
            ("sim.wait", {"seconds": 0.9})]
g70 = {
    3: [("seat_pick", seat70()),
        ("seat_pinch", seat70(over=0.04, force=15.0, grab="pinch")),
        ("seat_tmpl", [("mech.snap", {"mechanism": "jar_lid_snap", "g": 0}), W_HOLD])],
    4: [("full_pick", seat70() + remove_return70()),
        ("full_pinch", seat70(over=0.04, force=15.0, grab="pinch") + remove_return70(lid_force=30.0))],
    5: [("full_pick", seat70() + remove_return70()),
        ("full_pinch", seat70(over=0.04, force=15.0, grab="pinch") + remove_return70(lid_force=30.0))],
}
n70 = {"seat_pick": "slide the flat lid (stepped side up) to the nearest table edge with room past it (auto skips the wall "
                    "edge), take its overhanging rim with the planner's side grasp, carry it turned over to 16 mm above the "
                    "jar seat (snap rel_pose), let go, snap press, hold",
       "seat_pinch": "same with a flange-centred edge pinch of the overhang (4 cm overhang, 15 N)",
       "full_pick / full_pinch": "seat as above, hold; gripper 1 pinches the jar handle (steady), gripper 0 grips the lid top-down "
                     "across its minor axis and lifts it off (snap breaks), hands it over in the air to an edge pinch of "
                     "gripper 1, which carries it back turned stepped side up to its start spot in lid_return_region; withdraw",
       "seat_tmpl": "template fallback: mech.snap with its seat pick-and-place"}
# ---------------------------------------------------------------- EM1-0796 (mug + lid seated and snapped at the start)
SEAT96 = [0.0118, 0.0253, 0.899, 0.0, 0.0, 0.0, 1.0]        # mug + snap rel_pose = the released start pose, +16 mm (pad under the pinched rim clears the mug rim)
TABLE96 = [0.0118, 0.2775, 0.762, 0.0, 0.0, 0.0, 1.0]       # plug down on the tabletop, disk 25 mm past the +y edge
TABLE96_P = [0.0118, 0.2775, 0.776, 0.0, 0.0, 0.0, 1.0]     # same, let go 14 mm up when held by an edge pinch
# the lid (95 mm) is wider than the stroke and its disk overhangs the mug rim by only ~4 mm: no planner grasp
# (r96_4a: "408 geometric grasps, all collide"); grasp.pick on the mug tipped it over (r96_4a). So: gripper 1 pinches the
# handle's top arc from above (hand-planned, mug yaw 45 deg, handle along mug +x), gripper 0 takes the lid with a shallow
# flange-centred edge pinch whose lower pad pushes up under the 4 mm overhang (snap breaks at 12 N).
HANDLE96 = [0.0542, 0.0677, 0.867]                         # TCP over the handle top arc (local x 0.06), tips 15 mm lower
Q_HANDLE96 = [0.0, 0.0, 0.38268, 0.92388]                  # top-down, jaws across the handle (mug local y)
def steady96(force=20.0):
    return [("robot.approach", {"g": 1, "position": HANDLE96, "quat": Q_HANDLE96, "standoff": 0.06,
                                "open_width": 0.045, "speed": 0.03}),
            ("robot.close", {"g": 1, "force": force, "mode": "hold"})]
def remove96(reach=0.003, force=15.0):
    return steady96() + [
            ("grasp.edge_pinch", {"object": L, "g": 0, "lift": 0.03, "force": force, "reach": reach, "flange": True}),
            ("grasp.release", {"g": 1}),
            ("place.carry_held", {"object": L, "g": 0, "goal": TABLE96_P}),
            ("sim.wait", {"seconds": 0.6})]                         # any_past_interval hold_s 0.2 + 0.3
def reseat96(force=12.0):
    return [("place.slide_to_edge", {"object": L, "g": 0, "overhang": 0.025, "force": 8.0}),
            ("grasp.edge_pinch", {"object": L, "g": 0, "lift": 0.02, "force": force, "flange": True}),
            ("place.carry_held", {"object": L, "g": 0, "goal": SEAT96}),
            ("mech.snap", {"mechanism": "mug_lid_snap", "g": 0}),
            ("sim.wait", {"seconds": 0.8})]
g96 = {
    4: [("remove_pinch", remove96()),
        ("remove_pinch_b", remove96(reach=0.002, force=20.0))],
    5: [("round_pinch", remove96() + reseat96()),
        ("reseat_only", reseat96(force=15.0))],
}
n96 = {"remove_pinch": "gripper 1 pinches the mug handle's top arc from above (steady), gripper 0 lifts the lid off with a "
                       "shallow (3 mm) flange-centred edge pinch under the disk overhang (snap breaks), gripper 1 lets go, "
                       "the lid is set plug down on the tabletop overhanging the +y edge by 25 mm (let go 14 mm up), hold",
       "remove_pinch_b": "same, 2 mm shallower bite, 20 N",
       "round_pinch": "remove as above, then edge-pinch the overhang, carry it back above the mug seat (16 mm), snap press, hold",
       "reseat_only": "retry after a failed reseat in the same run (lid already off and placed): reseat steps only"}
OUT.mkdir(parents=True, exist_ok=True)
for sid, g, notes, desc in (("caryx__EM1-0770", g70, n70, "moved groups 3-5: seat the flat lid (slide-to-edge + edge pinch), hold, remove, return"),
                            ("caryx__EM1-0796", g96, n96, "moved groups 4-5: lid off onto the table, back on the mug (edge pinch)")):
    d = OUT / sid
    d.mkdir(parents=True, exist_ok=True)
    (d / "workflow.json").write_text(json.dumps(graph(sid, desc, g, 2, notes), indent=1))
    print(sid, sum(len(v) for v in g.values()), "tries")
