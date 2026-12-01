"""Write the HOLD chain for one group into a scene graph (workflow.json, in place): grasp the object, lift it, verify
WITHOUT releasing (the run is judged with --judge-holding). Usage: hold_graph.py GRAPH_DIR K OBJECT CHECKS"""
import json, sys
from pathlib import Path
gdir, k, obj, checks = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], [int(x) for x in sys.argv[4].split(",")]
wf = json.loads((gdir / "workflow.json").read_text())
for n in [n for n in wf["nodes"] if n.startswith(f"g{k}_")]:
    ref = wf["nodes"][n].get("ref")
    wf["nodes"].pop(n)
    wf["conditional_edges"].pop(n, None)
    if ref:
        wf["subgraphs"].pop(ref, None)


def chain_slide(dz, overhang):
    nodes = {
        "slide": {"type": "tool", "tool": "place.slide_to_edge", "inputs": {"object": obj, "g": 0, "overhang": overhang}},
        "pinch": {"type": "tool", "tool": "grasp.edge_pinch", "inputs": {"object": obj, "g": 0, "lift": dz}},
        "check": {"type": "tool", "tool": "verify.check", "inputs": {"indices": checks, "release": False,
                                                                     "settle_s": 0.3}},
        "ok": {"type": "noop"}}
    order = ["slide", "pinch", "check", "ok"]
    edges = [["START", order[0]]] + [[a, b] for a, b in zip(order, order[1:])] + [["ok", "END"]]
    return {"skill": "generic", "inputs": {}, "outputs": {}, "nodes": nodes, "edges": edges, "conditional_edges": {},
            "exit": {"router_field": None, "success_values": ["ok"]}, "on_error": "failed"}


def chain_edge(dz):
    nodes = {
        "pinch": {"type": "tool", "tool": "grasp.edge_pinch", "inputs": {"object": obj, "g": 0, "lift": dz}},
        "check": {"type": "tool", "tool": "verify.check", "inputs": {"indices": checks, "release": False,
                                                                     "settle_s": 0.3}},
        "ok": {"type": "noop"}}
    order = ["pinch", "check", "ok"]
    edges = [["START", order[0]]] + [[a, b] for a, b in zip(order, order[1:])] + [["ok", "END"]]
    return {"skill": "generic", "inputs": {}, "outputs": {}, "nodes": nodes, "edges": edges, "conditional_edges": {},
            "exit": {"router_field": None, "success_values": ["ok"]}, "on_error": "failed"}


def chain(rank, dz):
    nodes = {
        "grasp": {"type": "tool", "tool": "grasp.select", "inputs": {"object": obj, "rank": rank}},
        "approach": {"type": "tool", "tool": "robot.approach", "inputs": {
            "g": 0, "position": {"$ref": "grasp.position"}, "quat": {"$ref": "grasp.quat"},
            "open_width": {"$ref": "grasp.open_width"}}},
        "close": {"type": "tool", "tool": "robot.close", "inputs": {"g": 0, "force": 10.0, "mode": "hold"}},
        "lift": {"type": "tool", "tool": "robot.lift", "inputs": {"g": 0, "dz": dz, "speed": 0.02}},
        "check": {"type": "tool", "tool": "verify.check", "inputs": {"indices": checks, "release": False,
                                                                     "settle_s": 0.3}},
        "ok": {"type": "noop"}}
    order = ["grasp", "approach", "close", "lift", "check", "ok"]
    edges = [["START", order[0]]] + [[a, b] for a, b in zip(order, order[1:])] + [["ok", "END"]]
    return {"skill": "generic", "inputs": {}, "outputs": {}, "nodes": nodes, "edges": edges, "conditional_edges": {},
            "exit": {"router_field": None, "success_values": ["ok"]}, "on_error": "failed"}


tries = [("edge", 0.08), ("slide", 0.08, 0.02), ("slide", 0.12, 0.03), (0, 0.10)]
for i, tr in enumerate(tries, 1):
    kind = tr[0]
    wf["subgraphs"][f"g{k}_hold{i}"] = (chain_edge(tr[1]) if kind == "edge" else
                                        chain_slide(tr[1], tr[2]) if kind == "slide" else chain(kind, tr[1]))
    wf["nodes"][f"g{k}_try{i}"] = {"type": "subgraph", "ref": f"g{k}_hold{i}"}
    nxt = f"g{k}_try{i + 1}" if i < len(tries) else f"g{k}_fail"
    wf["conditional_edges"][f"g{k}_try{i}"] = {"router_field": "exit", "mapping": {"ok": f"g{k}_done", "failed": nxt}}
wf["nodes"][f"g{k}_done"] = {"type": "end", "status": "success"}
wf["nodes"][f"g{k}_fail"] = {"type": "end", "status": "failure"}
wf.setdefault("meta", {}).setdefault("hold_groups", []).append(k)
(gdir / "workflow.json").write_text(json.dumps(wf, indent=1))
print(json.dumps({"hold_group": k, "tries": len(tries)}))
