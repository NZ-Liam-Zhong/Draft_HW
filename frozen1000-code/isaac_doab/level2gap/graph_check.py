"""Validate an authored Level 2 graph against the Isaac tool schema, and cut the per-operation workflow out of it.

    <isaac python.real> graph_check.py SCENE_GRAPH_DIR FACTS_JSON [--extract K OUT_DIR]

A scene graph (workflow.json, graph-as-policy v3) holds one retry chain per target operation group K:
    top-level subgraph nodes g<K>_try1, g<K>_try2, ...  (each refs a SubgraphDef; exits "ok" / on_error "failed")
    end nodes g<K>_done (status success) and g<K>_fail (status failure)
Rules (beyond gap's own validate_workflow, which is run too, with the Isaac tool registry):
  * only tool / noop nodes inside subgraphs, only subgraph / end nodes at the top level (no scripts: an authored
    graph is data, it carries no LLM-written code); no streaming, no routers (no fan-out);
  * every subgraph is one straight chain START -> ... -> <success noop> -> END, has on_error, and its last tool node
    is verify.check (the check-and-retry gate);
  * tools exist and get only parameters they declare, all required ones, literal types matching (or a $ref to an
    earlier node of the same subgraph);
  * object / mechanism / region names exist in the scene facts; check indices in range; gripper indices below
    meta.grippers;
  * the top level is acyclic (every retry chain terminates) and each g<K> chain reaches g<K>_done and g<K>_fail.
Prints JSON {ok, errors[], warnings[], groups[]}; exit 1 on errors."""
import argparse
import copy
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAP_SRC = os.environ.get("GAP_SRC", str(Path.home() / "rss" / "gap_src" / "graph-as-policy"))
for p in (str(HERE), GAP_SRC + "/gap-core/src", GAP_SRC):
    if p not in sys.path:
        sys.path.insert(0, p)

NAME_ARGS = {"object": "object", "mechanism": "mech", "body": "object", "item": "object", "bag": "object",
             "screw": "mech", "seal": "mech", "region": "region"}
GRIPPER_ARGS = ("g", "g_lip", "g_item", "g_pin")
TYPE_OK = {"str": (str,), "int": (int,), "float": (int, float), "bool": (bool,), "list": (list,), "dict": (dict,)}


def _is_ref(v):
    return isinstance(v, dict) and set(v) == {"$ref"}


def check(wf, facts, catalog):
    errs, warns = [], []
    tools = {t["tool"]: t for t in catalog}
    for t in catalog:  # gap's NodeContext.tool(name, **kw) would collide with a tool parameter called `name`
        bad = [p for p in t["inputs"] if p in ("name", "ctx", "self")]
        if bad:
            errs.append(f"tool {t['tool']} declares reserved parameter(s) {bad}")
    objects = set(facts.get("object_names") or [])
    mechs = set(facts.get("mechanism_names") or [])
    regions = set(facts.get("region_names") or [])
    n_checks = len(facts.get("checks") or [])
    n_grip = int((wf.get("meta") or {}).get("grippers") or 2)
    if wf.get("version") != 3:
        errs.append("version must be 3")
    nodes, subs = wf.get("nodes") or {}, wf.get("subgraphs") or {}
    for n, d in nodes.items():
        if d.get("type") not in ("subgraph", "end"):
            errs.append(f"top-level node {n}: type {d.get('type')} (only subgraph / end)")
        if d.get("type") == "subgraph" and d.get("ref") not in subs:
            errs.append(f"top-level node {n}: unknown subgraph {d.get('ref')}")
    for sn, sg in subs.items():
        sgn = sg.get("nodes") or {}
        if not sg.get("on_error"):
            errs.append(f"subgraph {sn}: no on_error")
        if sg.get("conditional_edges"):
            errs.append(f"subgraph {sn}: conditional_edges inside a subgraph are not allowed (straight chain)")
        out = {}
        for a, b in sg.get("edges") or []:
            if a in out:
                errs.append(f"subgraph {sn}: {a} has two outgoing edges (fan-out)")
            out[a] = b
        order, cur, seen = [], out.get("START"), set()
        while cur and cur != "END" and cur not in seen:
            seen.add(cur)
            order.append(cur)
            cur = out.get(cur)
        if cur != "END":
            errs.append(f"subgraph {sn}: chain from START does not reach END")
        if set(order) != set(sgn):
            errs.append(f"subgraph {sn}: nodes off the chain: {sorted(set(sgn) - set(order))}")
        tool_nodes = [x for x in order if (sgn.get(x) or {}).get("type") == "tool"]
        acts = [x for x in tool_nodes if not str(sgn[x].get("tool", "")).startswith(("sim.", "verify.", "grasp.select",
                                                                                      "robot.get_"))]
        if not acts:
            errs.append(f"subgraph {sn}: no action tool (a try must act on the scene, not just measure)")
        if not tool_nodes or sgn[tool_nodes[-1]].get("tool") != "verify.check":
            errs.append(f"subgraph {sn}: last tool node must be verify.check")
        succ = (sg.get("exit") or {}).get("success_values") or []
        if not order or order[-1] not in succ:
            errs.append(f"subgraph {sn}: chain must end at a success noop listed in exit.success_values")
        for i, x in enumerate(order):
            d = sgn[x]
            t = d.get("type")
            if t not in ("tool", "noop"):
                errs.append(f"{sn}.{x}: type {t} (only tool / noop inside subgraphs)")
                continue
            if d.get("streaming"):
                errs.append(f"{sn}.{x}: streaming not allowed")
            if t != "tool":
                continue
            tn = d.get("tool")
            if tn not in tools:
                errs.append(f"{sn}.{x}: unknown tool {tn}")
                continue
            spec = tools[tn]["inputs"]
            ins = d.get("inputs") or {}
            for k in ins:
                if k not in spec:
                    errs.append(f"{sn}.{x}: {tn} has no parameter {k!r} (has {sorted(spec)})")
            for k, v in spec.items():
                if v["required"] and k not in ins:
                    errs.append(f"{sn}.{x}: {tn} needs {k!r}")
            for k, v in ins.items():
                if k not in spec:
                    continue
                if _is_ref(v):
                    head = str(v["$ref"]).split(".")[0]
                    if head != "in" and head not in order[:i]:
                        errs.append(f"{sn}.{x}: $ref {v['$ref']} is not an earlier node of this subgraph")
                    continue
                ts = spec[k]["type"]
                base = next((b for b in TYPE_OK if b in ts.lower()), None)
                if v is None:
                    if "optional" not in ts.lower() and "none" not in ts.lower() and spec[k]["required"]:
                        errs.append(f"{sn}.{x}: {k} is None")
                    continue
                if base and not isinstance(v, TYPE_OK[base]) or (base in ("int", "float") and isinstance(v, bool)):
                    errs.append(f"{sn}.{x}: {k}={v!r} is not {ts}")
                if k in NAME_ARGS and isinstance(v, str) and not v.startswith("/"):
                    kinds = NAME_ARGS[k]
                    ok = (("object" in kinds and v in objects) or ("mech" in kinds and v in mechs)
                          or ("region" in kinds and v in regions))
                    if tn == "mech.press":
                        ok = v in mechs or v in objects
                    if not ok:
                        errs.append(f"{sn}.{x}: {k}={v!r} is not a known {kinds} of the scene")
                if k in GRIPPER_ARGS and isinstance(v, int) and not (-1 if k == "g_pin" else 0) <= v < n_grip:
                    errs.append(f"{sn}.{x}: {k}={v} but meta.grippers={n_grip}")
                if k in ("indices", "check_indices") and isinstance(v, list):
                    bad = [j for j in v if not isinstance(j, int) or not 0 <= j < n_checks]
                    if bad:
                        errs.append(f"{sn}.{x}: check indices {bad} out of range (0..{n_checks - 1})")
                if k == "check_index" and isinstance(v, int) and not 0 <= v < n_checks:
                    errs.append(f"{sn}.{x}: check_index {v} out of range")
    # top level: acyclic, chains per group
    adj = {}
    for a, b in wf.get("edges") or []:
        adj.setdefault(a, set()).add(b)
    for src, ce in (wf.get("conditional_edges") or {}).items():
        for v, dst in (ce.get("mapping") or {}).items():
            adj.setdefault(src, set()).add(dst)
        if src in nodes and nodes[src].get("type") == "subgraph":
            sg = subs.get(nodes[src].get("ref")) or {}
            vals = set((sg.get("exit") or {}).get("success_values") or []) | {sg.get("on_error")}
            missing = vals - set(ce.get("mapping") or {})
            if missing:
                errs.append(f"top-level {src}: exits {sorted(missing)} not routed")
    for n, d in nodes.items():
        if d.get("type") == "subgraph" and n not in (wf.get("conditional_edges") or {}) and n not in adj:
            errs.append(f"top-level {n}: no outgoing edge")
    state = {}

    def dfs(u):
        state[u] = 1
        for v in adj.get(u, ()):
            if state.get(v) == 1:
                errs.append(f"top-level cycle through {u} -> {v} (retry chains must terminate)")
            elif v not in state:
                dfs(v)
        state[u] = 2
    for u in list(adj):
        if u not in state:
            dfs(u)
    groups = sorted({int(n[1:].split("_")[0]) for n in nodes if n.startswith("g") and "_try" in n
                     and n[1:].split("_")[0].isdigit()})
    for k in groups:
        for need, st in ((f"g{k}_done", "success"), (f"g{k}_fail", "failure")):
            if (nodes.get(need) or {}).get("status") != st:
                errs.append(f"group {k}: end node {need} with status {st} missing")
        if f"g{k}_try1" not in nodes:
            errs.append(f"group {k}: no g{k}_try1")
    want = facts.get("target_groups") or []
    for k in want:
        if int(k) not in groups:
            errs.append(f"target group {k} has no g{k}_try* chain")
    return errs, warns, groups


def extract(wf, k):
    """The workflow for one group: START -> g<K>_try1, only what is reachable from it."""
    w = copy.deepcopy(wf)
    adj = {}
    for a, b in w.get("edges") or []:
        adj.setdefault(a, set()).add(b)
    for src, ce in (w.get("conditional_edges") or {}).items():
        for dst in (ce.get("mapping") or {}).values():
            adj.setdefault(src, set()).add(dst)
    keep, todo = set(), [f"g{k}_try1"]
    while todo:
        u = todo.pop()
        if u in keep:
            continue
        keep.add(u)
        todo += list(adj.get(u, ()))
    w["nodes"] = {n: d for n, d in w["nodes"].items() if n in keep}
    w["edges"] = [["START", f"g{k}_try1"]] + [e for e in w.get("edges") or [] if e[0] in keep and e[1] in keep]
    w["conditional_edges"] = {s: c for s, c in (w.get("conditional_edges") or {}).items() if s in keep}
    refs = {d.get("ref") for d in w["nodes"].values() if d.get("type") == "subgraph"}
    w["subgraphs"] = {s: d for s, d in (w.get("subgraphs") or {}).items() if s in refs}
    w.setdefault("meta", {})["group"] = k
    return w


def gap_validate(wf_dir):
    """gap's own structural validation, with the Isaac tool registry (schemas from the tools' type hints)."""
    from gap.runtime.workflow import load_workflow
    from gap.runtime.validate import validate_workflow
    import gap_connector as GC
    wf = load_workflow(Path(wf_dir) / "workflow.json")
    issues = validate_workflow(wf, tool_registry=GC.IsaacConnector().tool_registry)
    return ([str(i) for i in issues if i.severity == "error"], [str(i) for i in issues if i.severity != "error"])


def validate_all(wf, facts, catalog, tmp_root):
    errs, warns, groups = check(wf, facts, catalog)
    if not errs:
        for k in groups:
            d = Path(tmp_root) / f"g{k}"
            d.mkdir(parents=True, exist_ok=True)
            (d / "workflow.json").write_text(json.dumps(extract(wf, k), indent=1))
            try:
                e2, w2 = gap_validate(d)
            except Exception as exc:  # noqa: BLE001
                e2, w2 = [f"gap load: {type(exc).__name__}: {exc}"], []
            errs += [f"[g{k}] {e}" for e in e2]
            warns += [f"[g{k}] {w}" for w in w2]
    return errs, warns, groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("graph_dir")
    ap.add_argument("facts")
    ap.add_argument("--extract", nargs=2, metavar=("K", "OUT_DIR"))
    a = ap.parse_args()
    import gap_connector as GC
    wf = json.loads((Path(a.graph_dir) / "workflow.json").read_text())
    facts = json.loads(Path(a.facts).read_text())
    if a.extract:
        k, out = int(a.extract[0]), Path(a.extract[1])
        out.mkdir(parents=True, exist_ok=True)
        (out / "workflow.json").write_text(json.dumps(extract(wf, k), indent=1))
        print(json.dumps({"extracted": str(out / "workflow.json")}))
        return
    errs, warns, groups = validate_all(wf, facts, GC.catalog(), Path(a.graph_dir) / "_check")
    print(json.dumps({"ok": not errs, "errors": errs, "warnings": warns[:20], "groups": groups}, indent=1))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
