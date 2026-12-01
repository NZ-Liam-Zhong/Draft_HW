"""Graph author: ONE Claude call per scene turns its task checks + manifest + start state (scene_facts.py) into a
graph-as-policy workflow.json for the Isaac Level 2 operator (one retry chain per missing operation group).

    <isaac python.real> author.py FACTS_JSON OUT_DIR [--key ~/.claude-rss/k1.env] [--model claude-opus-5-5]
                                  [--effort medium] [--template-only]

The reply is validated (graph_check.py: gap's validate_workflow with the Isaac tool registry + the operator rules);
on errors ONE repair turn is sent with the error list (same conversation, so the cached prefix is reused). If it
still fails, the deterministic template graph is written instead and author.json says so (authored_by=template).
Writes OUT_DIR/workflow.json, OUT_DIR/author.json (model, usage, cost_usd, attempts, errors). Never prints the key."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "_pylib"))
sys.path.insert(0, str(HERE))
import gap_connector as GC  # noqa: E402
import graph_check as GCK  # noqa: E402

# $ per million tokens (claude-opus-5-5): input, output, cache write (5 min), cache read
PRICE = {"claude-opus-5-5": (4.0, 20.0, 5.0, 0.20), "claude-sonnet-5-5": (2.0, 10.0, 2.5, 0.20)}

RULES = """You write robot policies as graph-as-policy (gap) v3 workflow.json graphs for a privileged Level 2
operator in Isaac Sim. Floating parallel-jaw grippers (Robotiq 2F-85 size: 85 mm stroke, 22x12x56 mm pads,
70x140x50 mm palm) manipulate the scene ONLY through contact; the operator knows the full state (sim.* tools).
Harness guards are always on: the palm must not touch the scene, finger force <= max(60 N, 5x body weight) over
0.1 s, closing speed <= 0.3 m/s. A guard violation ends the run (no retry possible), so prefer the planner tools,
which collision-check their gripper motions, over hand-placed robot.move_to targets.

Goal: for each TARGET operation group K, a retry chain that makes at least ONE check of group K pass (in a
single-operation run the group's other objects can stay; one demonstration per group is enough).

FORMAT (strict JSON, no comments). Top level:
{"version": 3,
 "meta": {"name": "<sid>_level2", "description": "...", "grippers": <1|2|3>},
 "nodes": {"g<K>_try1": {"type": "subgraph", "ref": "<subgraph name>"}, ..., "g<K>_done": {"type": "end",
           "status": "success"}, "g<K>_fail": {"type": "end", "status": "failure"}},
 "edges": [["START", "g<K0>_try1"]],
 "conditional_edges": {"g<K>_try1": {"router_field": "exit", "mapping": {"ok": "g<K>_done", "failed": "g<K>_try2"}},
                       ..., "g<K>_tryN": {"router_field": "exit", "mapping": {"ok": "g<K>_done", "failed": "g<K>_fail"}}},
 "subgraphs": {"<name>": {"skill": "generic", "inputs": {}, "outputs": {},
     "nodes": {"<node>": {"type": "tool", "tool": "<tool name>", "inputs": {<param>: <literal or {"$ref": "<earlier node>.<field>"}>}},
               ..., "ok": {"type": "noop"}},
     "edges": [["START", "<first>"], ["<first>", "<second>"], ..., ["<last tool>", "ok"], ["ok", "END"]],
     "conditional_edges": {}, "exit": {"router_field": null, "success_values": ["ok"]}, "on_error": "failed"}}}
Rules:
- Exactly these names: top-level g<K>_try1..g<K>_tryN (N = 2..4), g<K>_done, g<K>_fail for EVERY target K.
  The runner cuts out one group's chain (START is rewired to g<K>_try1), so chains must not depend on each other.
  Put START -> the first target's try1 in "edges".
- A subgraph is ONE straight chain of "tool" nodes (no script/router nodes, no branching, no fan-out) that ends
  with a "verify.check" node (indices = the group's checks) and then the noop "ok". Any tool failure inside routes
  to on_error "failed" -> the next try. Top level must be acyclic.
- $ref only to an EARLIER node of the same subgraph, e.g. {"$ref": "grasp.position"}.
- Use only the tools and parameters listed below, exact names, literal JSON values of the listed types.
- Object / mechanism / region names must be exactly those in the scene facts. Check indices are task check indices.
- Gripper indices start at 0 and must be < meta.grippers. Use 1 gripper unless the operation needs more
  (bag insert: 2, or 3 with a pin; long/heavy parts: place.pick_place uses 2 by itself when meta.grippers >= 2).
- Every try must ACT (at least one motion / grasp / place / mech tool). A check that already holds at the start
  state does not count for the operation (the runtime ignores it); demonstrate the operation on an object whose
  check does not hold yet.
- Pick-and-place for a relation check (distance / containment / height of a relative to b): move the check's
  object a, not the reference b, unless a is fixed/attached; b is usually the fixture.
- Make each retry a REAL alternative: different grasp (skip_grasps / rank), grip mode (squeeze <-> hold),
  tighter collision margins (margin_level 1, 2), another gripper, another primitive or parameters. Do not repeat
  an identical try.

HOW TO DO EACH OPERATION (privileged state; tools do the geometry):
- pick and place (containment / distance / height / upright on a rigid object a): place.pick_place(object=a,
  check_indices=[the group's checks]) derives a goal from the check (containment in b or a region, distance from b,
  height) unless the object has a Level 1 goal pose (then omit check_indices to use it, or pass goal explicitly).
  For upright checks (tipping a part over) pass an explicit goal pose with the wanted orientation. Retries:
  grip_mode "hold" or "grip" (no pad creep: stops at contact; for light parts whose pads sink in); skip_grasps 1..3; margin_level 1..2; attempts 4; slow true (after a slip: half-speed carry,
  slow wrist turns, hold grip); clear_blockers 1..2 (when all grasps collide with loose neighbours: moves them
  >= 12 cm aside first). Oblique 45 deg grasps are sampled automatically besides top-down and side grasps.
- screws / nuts (mechanism_state of a screw mechanism): seated -> mech.screw_in(screw); loose / threaded ->
  mech.screw_out(screw[, until "threaded"]). Alternatives: another gripper, or mech.run_check(check_index).
  A LOOSE screw that is far from its hole (containment of a screw body in a hole region, or seated from loose):
  place.to_thread_start(screw=<screw mechanism>) puts it on the hole axis at the thread start (works when the
  hole is closed in the collision geometry, where place.pick_place finds no free spot), then mech.screw_in(screw)
  seats it. For a containment-in-hole check, to_thread_start alone may already satisfy it; add screw_in when the
  thread start sits above the hole region.
- plugs (a plug mechanism: wall adapter, charger, USB plug; mechanism_state plugged): mech.plug_in(mechanism) (picks the
  part, lines it up on the socket's insert axis, pushes it home until plugged, releases); also for a height / distance
  check on the plug's part when the task wants it plugged. Unplugged: mech.plug_out(mechanism) (pulls it out along the
  axis and keeps holding it) then place.carry_held(object) for a distance / height check. Alternatives: plug_in with
  skip_grasps 1, margin_level 2.
- snaps / latches (mechanism_state snapped): mech.snap(mechanism). Lids, doors, flaps (joint_position):
  mech.hinge(body, target_angle in rad, PhysX joint coordinates; satisfy the check's op/value with ~0.05 margin);
  drawers / sliders: mech.slide(body, target in m). When the joint_position check names args.joint, ALWAYS pass
  joint=<args.joint> (body=args.a): the joint's child (the flap/lid/drawer) is what moves; one joint of the group
  is enough. If a joint already satisfies the check at the start, pick another joint of the group. Buttons: mech.press(mechanism).
- putting a rigid item into a film bag (containment of item in a deformable bag):
  mech.bag_open_insert(bag, item[, seal]) with meta.grippers 2 (g_lip 1, g_item 0); alternatives: tilt_deg 5..10
  (leading edge down), slower speed 0.01, deeper/shallower depth, and with meta.grippers 3 a pin of the bag's
  closed end (g_pin 2, pin_force 2..5 N). The free-lying light bag tends to be dragged along; the pin and tilt are
  the known fixes. A bag seal closing (mechanism_state closed on a seal): mech.seal_press(seal) (presses the top-lip strips
  onto the bottom ones, force-limited); alternative force 5, or mech.run_check(check_index).
- hold a part still while another gripper works: not a tool; prefer screw_out (it stops when the part moves).
- Low-level fallback (last try only): grasp.select -> robot.approach(position/quat/open_width from the grasp)
  -> robot.close -> robot.move_to -> robot.open -> robot.retreat. Hand-planned, so riskier for the guards.
Read state when a parameter depends on it (sim.get_object_geometry, sim.region, sim.mechanism_state), but most
tools need only names.

MOVED LEVEL 2 GROUPS (a target with "kind": "moved"; its checks are in "moved_checks", not task indices):
- The predicate is a clause moved out of Level 1 (held / history / event-order keys). It passes only if EVERY one of
  its moved_checks passes, scored by Level 2 over the WHOLE run from the scene's released start state:
  history "ever_held" / time_scope "any_past_interval": the state must be reached and HELD hold_s at some time (it may
  be undone later); "after": <name>: the check counts only after the ever_held check on that name in the SAME
  level2_checks list latched, so do that event first (seat, hold, then return); "terminal"/no scope: holds at the end.
  A state that already holds at the start does not count (latches need a change during the run).
- Chain: act in the clause's order, hold each latched state with sim.wait(seconds >= hold_s + 0.3), and end with
  verify.check WITHOUT indices (it judges the moved predicate: all rows must pass). Do not pass task indices to it.
- Task check indices may still be used as tool parameters (e.g. place.pick_place check_indices of a Level 1 check
  with the same object/region) to derive goals.

Answer with ONE ```json fenced block holding the complete workflow.json, then one line per target group saying
what each try does. No other code."""


def tool_catalog_text():
    lines = []
    for t in GC.catalog():
        ps = ", ".join(f"{k}: {v['type']}" + ("" if v["required"] else f" = {json.dumps(v.get('default'))}")
                       for k, v in t["inputs"].items())
        lines.append(f"- {t['tool']}({ps}) -> {{{', '.join(t['outputs'])}}}\n    {t['summary']}")
    return "TOOLS (failures raise and route to on_error; labels grasp/path/primitive/physics/guard):\n" + "\n".join(lines)


# ----------------------------------------------------------------------------------------------- deterministic template
def _chain(name, steps, checks):
    nodes, edges, prev = {}, [], "START"
    for i, (tool, ins) in enumerate(steps + [("verify.check", {"indices": checks} if checks else {})]):
        nn = f"s{i}_{tool.split('.')[-1]}"
        nodes[nn] = {"type": "tool", "tool": tool, "inputs": ins}
        edges.append([prev, nn])
        prev = nn
    nodes["ok"] = {"type": "noop"}
    edges += [[prev, "ok"], ["ok", "END"]]
    return {"skill": "generic", "inputs": {}, "outputs": {}, "nodes": nodes, "edges": edges,
            "conditional_edges": {}, "exit": {"router_field": None, "success_values": ["ok"]}, "on_error": "failed"}


_EVENT_KEYS = ("history", "after", "time_scope", "require_open_then_place", "require_event", "require_events")


def moved_tries(t, facts):
    """Template for a moved group: the moved checks in written order (an 'after X' check after the latched check on X),
    each by the Level 1 template step for its base form, held hold_s + 0.3 s; verify.check judges the predicate."""
    chk = facts["checks"]
    cs = list(t.get("moved_checks") or [])

    def latched(c):
        return (c.get("args") or {}).get("history") == "ever_held" or \
            (c.get("args") or {}).get("time_scope") in ("any_past_interval",)
    # 'after X' needs the latched check on X of the same level2_checks list first (it may be another predicate)
    for c in list(cs):
        x = (c.get("args") or {}).get("after")
        for mg in facts.get("moved_groups") or []:
            mcs = mg.get("checks") or [] if mg.get("key") == t.get("key") else []
            if x and any(latched(c2) and x in ((c2.get("args") or {}).get("a"), (c2.get("args") or {}).get("b"))
                         for c2 in mcs):
                cs = [c2 for c2 in mcs if c2 not in cs] + cs     # the whole event predicate (e.g. seat AND snap)
    lat = [c for c in cs if latched(c)]
    cs = lat + [c for c in cs if c not in lat]
    steps, grip = [], 1
    for c in cs:
        ar = {k: v for k, v in (c.get("args") or {}).items() if k not in _EVENT_KEYS}
        a, b, m = ar.get("a"), ar.get("b"), c.get("measure")
        # a Level 1 check on the same object (and target) gives a derivable goal / mechanism step
        same = [i for i, x in enumerate(chk) if x.get("measure") == m and (x.get("args") or {}).get("a") == a
                and (x.get("args") or {}).get("b") == b and (m != "mechanism_state" or x.get("value") == c.get("value"))]
        if m == "mechanism_state":
            mech = facts["mechanisms"].get(a) or {}
            v = c.get("value")
            if mech.get("type") == "plug" and v == "plugged":
                st = ("mech.plug_in", {"mechanism": a, "g": 0})
            elif v == "snapped" or mech.get("type") in ("snap", "latch"):
                st = ("mech.snap", {"mechanism": a, "g": 0}) if v == "snapped" else (
                    ("mech.run_check", {"check_index": same[0], "g": 0}) if same else None)
            elif v == "seated":
                st = ("mech.screw_in", {"screw": a, "g": 0})
            elif mech.get("type") == "stick" and v == "stuck":
                st = ("mech.stick_lay", {"mechanism": a, "g": 0})
            elif v in ("loose", "threaded"):
                st = ("mech.screw_out", {"screw": a, "g": 0, **({"until": "threaded"} if v == "threaded" else {})})
            elif same:
                st = ("mech.run_check", {"check_index": same[0], "g": 0})
            else:
                st = None
        elif m == "joint_position":
            val = float(c.get("value") or 0.0)
            tgt = val + (0.05 if c.get("op") in (">", ">=") else -0.05 if c.get("op") in ("<", "<=") else 0.0)
            st = ("mech.hinge", {"body": a, "target_angle": tgt, "g": 0, **({"joint": ar["joint"]} if ar.get("joint") else {})})
        elif isinstance(a, str) and m in ("containment", "distance", "height") and same:
            st = ("place.pick_place", {"object": a, "check_indices": same[:1]})
            grip = 2
        else:
            st = None   # e.g. upright after an event: nothing to do beyond not tipping it; judged at the end
        if st and st not in steps:
            steps.append(st)
            steps.append(("sim.wait", {"seconds": float(c.get("hold_s") or 0.0) + 0.3}))
    if not steps:
        steps = [("sim.wait", {"seconds": 0.5})]
    alt = [(tl, dict(ins, grip_mode="grip", skip_grasps=1, attempts=4, slow=True)) if tl == "place.pick_place"
           else (tl, ins) for tl, ins in steps]
    return [steps, alt] if alt != steps else [steps], grip


def _plug_route(a, m, g, facts):
    """A height / distance / containment check on a plug mechanism's part (2026-11-15 l2a): when the task wants that
    plug plugged (a mechanism_state plugged check on it) -> mech.plug_in first; unplugged -> mech.plug_out then
    place.carry_held. The pick-and-place tries follow as alternatives. None when no plug applies."""
    if m not in ("height", "distance", "containment"):
        return None
    for mn, md in (facts.get("mechanisms") or {}).items():
        bs = md.get("bodies") or []
        if md.get("type") != "plug" or len(bs) < 2 or str(bs[-1]).split("/")[-1] != a:
            continue
        want = {c.get("value") for c in facts.get("checks") or [] if c.get("measure") == "mechanism_state"
                and (c.get("args") or {}).get("a") == mn}
        pp = [[("place.pick_place", {"object": a, "check_indices": g})],
              [("place.pick_place", {"object": a, "check_indices": g, "grip_mode": "grip", "skip_grasps": 1,
                                     "attempts": 4, "slow": True})]]
        if "plugged" in want and md.get("initial_state") != "plugged":
            return [[("mech.plug_in", {"mechanism": mn, "g": 0})],
                    [("mech.plug_in", {"mechanism": mn, "g": 0, "skip_grasps": 1, "margin_level": 2})]] + pp
        if "unplugged" in want and md.get("initial_state") != "unplugged" and m in ("height", "distance"):
            return [[("mech.plug_out", {"mechanism": mn, "g": 0}), ("place.carry_held", {"object": a, "g": 0, "check_indices": g})]] + pp
    return None


def template_tries(t, facts):
    if t.get("kind") == "moved":
        return moved_tries(t, facts)
    chk = facts["checks"]
    g = t["checks"]
    c = chk[g[0]]
    args = c.get("args") or {}
    a, b = args.get("a"), args.get("b")
    m = c["measure"]
    mech = facts["mechanisms"].get(a) if isinstance(a, str) else None
    objs = facts["objects"]
    grip = 1
    if m == "mechanism_state":
        typ = (mech or {}).get("type")
        v = c.get("value")
        if typ == "screw" or v in ("seated", "loose", "threaded"):
            if v == "seated":
                tries = [[("mech.screw_in", {"screw": a, "g": 0})], [("mech.run_check", {"check_index": g[0], "g": 0})]]
            else:
                kw = {"until": "threaded"} if v == "threaded" else {}
                tries = [[("mech.screw_out", {"screw": a, "g": 0, **kw})],
                         [("mech.run_check", {"check_index": g[0], "g": 0})]]
        elif typ == "seal":
            tries = [[("mech.seal_press", {"seal": a, "g": 0})], [("mech.seal_press", {"seal": a, "g": 0, "force": 5.0})],
                     [("mech.run_check", {"check_index": g[0], "g": 0})]]
        elif typ == "plug" and v == "plugged":
            tries = [[("mech.plug_in", {"mechanism": a, "g": 0})],
                     [("mech.plug_in", {"mechanism": a, "g": 0, "skip_grasps": 1, "margin_level": 2})],
                     [("mech.run_check", {"check_index": g[0], "g": 0})]]
        elif typ == "plug" and v == "unplugged" and str(((mech or {}).get("bodies") or [""])[-1]).split("/")[-1] in \
                (facts.get("deformables") or []):   # soft part (film strip): strip pinch + pull (2026-11-16 l2a)
            tries = [[("mech.plug_out", {"mechanism": a, "g": 0})], [("mech.plug_out", {"mechanism": a, "g": 1})],
                     [("mech.run_check", {"check_index": g[0], "g": 0})]]
        elif typ == "stick" and v == "stuck":
            tries = [[("mech.stick_lay", {"mechanism": a, "g": 0})], [("mech.stick_lay", {"mechanism": a, "g": 0, "force": 10.0})],
                     [("mech.run_check", {"check_index": g[0], "g": 0})]]
        elif v in ("snapped",) or typ in ("snap", "latch"):
            tries = [[("mech.snap", {"mechanism": a, "g": 0})], [("mech.run_check", {"check_index": g[0], "g": 0})]]
        else:
            tries = [[("mech.run_check", {"check_index": g[0], "g": 0})]]
        return tries, grip
    if m == "joint_position":
        val = float(c.get("value") or 0.0)
        tgt = val + (0.05 if c.get("op") in (">", ">=") else -0.05 if c.get("op") in ("<", "<=") else 0.0)
        jn = {"joint": args["joint"]} if args.get("joint") else {}
        tries = [[("mech.hinge", {"body": a, "target_angle": tgt, "g": 0, **jn})],
                 [("mech.slide", {"body": a, "target": tgt, "g": 0, **jn})]]
        return tries, grip
    if m == "containment" and isinstance(b, str) and (objs.get(b) or {}).get("kind") not in (None, "rigid"):
        tries = [[("mech.bag_open_insert", {"bag": b, "item": a, "g_lip": 1, "g_item": 0})],
                 [("mech.bag_open_insert", {"bag": b, "item": a, "g_lip": 1, "g_item": 0, "tilt_deg": 8.0,
                                            "speed": 0.01})],
                 [("mech.bag_open_insert", {"bag": b, "item": a, "g_lip": 1, "g_item": 0, "g_pin": 2,
                                            "pin_force": 3.0, "tilt_deg": 8.0, "speed": 0.01})]]
        return tries, 3
    pl = _plug_route(a, m, g, facts) if isinstance(a, str) else None
    if pl is not None:
        return pl, 1
    if isinstance(a, str) and a in objs:
        base = {"object": a, "check_indices": g}
        tries = [[("place.pick_place", dict(base))],
                 [("place.pick_place", dict(base, grip_mode="grip", skip_grasps=1, attempts=4, slow=True))],
                 [("place.pick_place", dict(base, grip_mode="hold", margin_level=2, skip_grasps=2, attempts=4,
                                            slow=True, clear_blockers=2))]]
        return tries, 2
    if isinstance(a, str) and m in ("containment", "distance", "height", "upright"):
        base = {"object": a, "check_indices": g}
        return [[("place.pick_place", dict(base))],
                [("place.pick_place", dict(base, grip_mode="grip", skip_grasps=1, attempts=4, slow=True,
                                           clear_blockers=2))]], 2
    return [[("mech.run_check", {"check_index": g[0], "g": 0})]], 1


def template_graph(facts):
    wf = {"version": 3, "meta": {"name": f"{facts.get('sid', 'scene')}_level2", "authored_by": "template",
                                 "description": "deterministic template graph"},
          "nodes": {}, "edges": [], "conditional_edges": {}, "subgraphs": {}}
    grip = 1
    for t in facts["targets"]:
        k = t["group"]
        tries, gr = template_tries(t, facts)
        grip = max(grip, gr)
        for i, steps in enumerate(tries, 1):
            sn = f"g{k}_t{i}"
            wf["subgraphs"][sn] = _chain(sn, steps, t["checks"])
            wf["nodes"][f"g{k}_try{i}"] = {"type": "subgraph", "ref": sn}
            nxt = f"g{k}_try{i + 1}" if i < len(tries) else f"g{k}_fail"
            wf["conditional_edges"][f"g{k}_try{i}"] = {"router_field": "exit",
                                                       "mapping": {"ok": f"g{k}_done", "failed": nxt}}
        wf["nodes"][f"g{k}_done"] = {"type": "end", "status": "success"}
        wf["nodes"][f"g{k}_fail"] = {"type": "end", "status": "failure"}
    if facts["targets"]:
        wf["edges"] = [["START", f"g{facts['targets'][0]['group']}_try1"]]
    wf["meta"]["grippers"] = grip
    return wf


def append_template(wf, facts):
    """Append the deterministic template tries after the authored ones for every target group (the last authored
    try's `failed` exit goes to the first template try), so an authored graph is never weaker than the template.
    Measured need (2026-11-12): two authorings of GX011288 picked different bolts; one set was blocked by a cover."""
    tg = template_graph(facts)
    for t in facts["targets"]:
        k = t["group"]
        n = 1
        while f"g{k}_try{n + 1}" in wf["nodes"]:
            n += 1
        tn = 1
        while f"g{k}_try{tn}" in tg["nodes"]:
            ref = tg["nodes"][f"g{k}_try{tn}"]["ref"]
            new_sg = f"g{k}_tmpl{tn}"
            wf["subgraphs"][new_sg] = tg["subgraphs"][ref]
            wf["nodes"][f"g{k}_try{n + tn}"] = {"type": "subgraph", "ref": new_sg}
            tn += 1
        last = n + tn - 1
        for i in range(n, last + 1):
            nxt = f"g{k}_try{i + 1}" if i < last else f"g{k}_fail"
            ce = wf["conditional_edges"].setdefault(f"g{k}_try{i}", {"router_field": "exit", "mapping": {}})
            ce["mapping"]["failed"] = nxt
            ce["mapping"].setdefault("ok", f"g{k}_done")
    wf.setdefault("meta", {})["grippers"] = max(int(wf["meta"].get("grippers") or 1),
                                                 int(tg["meta"].get("grippers") or 1))
    wf["meta"]["template_appended"] = True
    return wf


# ----------------------------------------------------------------------------------------------- LLM
def facts_for_prompt(facts):
    f = dict(facts)
    f.pop("object_names", None)
    keep = set()
    for t in facts["targets"]:
        for c in [facts["checks"][i] for i in t["by_action_group"]] + list(t.get("moved_checks") or []):
            for k in ("a", "b", "after"):
                v = (c.get("args") or {}).get(k)
                if isinstance(v, str):
                    keep.add(v)
    f["objects"] = {n: o for n, o in facts["objects"].items() if o["dynamic"] or n in keep}
    return f


def read_key(path):
    for ln in Path(os.path.expanduser(path)).read_text().splitlines():
        if ln.strip().startswith("ANTHROPIC_API_KEY="):
            return ln.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"no ANTHROPIC_API_KEY in {path}")


def extract_json(text):
    i = text.find("```json")
    if i < 0:
        i = text.find("```")
    if i < 0:
        raise ValueError("no fenced JSON block")
    j = text.find("\n", i) + 1
    k = text.find("```", j)
    return json.loads(text[j:k])


def call(client, model, effort, system, messages):
    kw = dict(model=model, max_tokens=32000, system=system, messages=messages,
              output_config={"effort": effort}, betas=["server-side-fallback-2026-07-01"])
    try:
        with client.beta.messages.stream(fallbacks="default", **kw) as s:
            msg = s.get_final_message()
    except TypeError:
        with client.beta.messages.stream(extra_body={"fallbacks": "default"}, **kw) as s:
            msg = s.get_final_message()
    return msg


def cost(model, usage):
    pi, po, pw, pr = PRICE.get(model, PRICE["claude-opus-5-5"])
    u = {k: int(getattr(usage, k, 0) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                      "cache_read_input_tokens")}
    usd = (u["input_tokens"] * pi + u["output_tokens"] * po + u["cache_creation_input_tokens"] * pw
           + u["cache_read_input_tokens"] * pr) / 1e6
    return u, usd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("facts"); ap.add_argument("out")
    ap.add_argument("--key", default="~/.claude-rss/k1.env")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--template-only", action="store_true")
    ap.add_argument("--no-template-tail", action="store_true", help="do not append the template tries")
    a = ap.parse_args()
    facts = json.loads(Path(a.facts).read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"sid": facts.get("sid"), "targets": facts.get("target_groups"), "model": a.model, "effort": a.effort,
           "attempts": [], "usage": {}, "cost_usd": 0.0, "started": time.strftime("%FT%T")}
    catalog = GC.catalog()
    wf, errs = None, ["not authored"]
    if not a.template_only and facts.get("targets"):
        import anthropic
        client = anthropic.Anthropic(api_key=read_key(a.key), max_retries=4)
        system = [{"type": "text", "text": RULES + "\n\n" + tool_catalog_text(),
                   "cache_control": {"type": "ephemeral"}}]
        tmpl = template_graph(facts)
        user = ("SCENE FACTS (task checks, groups, objects at the start, mechanisms, regions):\n"
                + json.dumps(facts_for_prompt(facts), default=str)
                + "\n\nTARGET groups to write chains for: " + json.dumps(facts["target_groups"])
                + "\n\nA deterministic baseline graph for these targets (improve it: scene-specific parameters, better "
                  "alternatives, the right number of grippers; keep the format):\n```json\n"
                + json.dumps(tmpl) + "\n```")
        messages = [{"role": "user", "content": user}]
        for attempt in range(2):
            t0 = time.time()
            try:
                msg = call(client, a.model, a.effort, system, messages)
            except Exception as exc:  # noqa: BLE001
                rec["attempts"].append({"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
                break
            u, usd = cost(a.model, msg.usage)
            for k, v in u.items():
                rec["usage"][k] = rec["usage"].get(k, 0) + v
            rec["cost_usd"] = round(rec["cost_usd"] + usd, 4)
            text = "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text")
            att = {"stop_reason": msg.stop_reason, "served_by": msg.model, "wall_s": round(time.time() - t0, 1),
                   "usage": u, "cost_usd": round(usd, 4)}
            rec["attempts"].append(att)
            (out / f"reply_{attempt}.md").write_text(text)
            if msg.stop_reason == "refusal":
                att["error"] = "refusal"
                break
            try:
                cand = extract_json(text)
                cand.setdefault("meta", {})["authored_by"] = a.model
                errs, warns, _ = GCK.validate_all(cand, facts, catalog, out / "_check")
            except Exception as exc:  # noqa: BLE001
                cand, errs = None, [f"reply not parseable: {type(exc).__name__}: {exc}"]
            att["errors"] = errs[:30]
            if not errs and not a.no_template_tail:
                try:
                    cand2 = append_template(json.loads(json.dumps(cand)), facts)
                    e2, _, _ = GCK.validate_all(cand2, facts, catalog, out / "_check")
                    if not e2:
                        cand = cand2
                    else:
                        att["template_tail_errors"] = e2[:5]
                except Exception as exc:  # noqa: BLE001
                    att["template_tail_errors"] = [f"{type(exc).__name__}: {exc}"]
            if not errs:
                wf = cand
                break
            messages += [{"role": "assistant", "content": msg.content},
                         {"role": "user", "content": "The graph failed validation:\n- " + "\n- ".join(errs[:40])
                          + "\nReturn the corrected complete workflow.json in one ```json block."}]
    if wf is None:
        wf = template_graph(facts)
        errs, _, _ = GCK.validate_all(wf, facts, catalog, out / "_check")
        rec["authored_by"] = "template"
        rec["template_errors"] = errs
    else:
        rec["authored_by"] = a.model
    (out / "workflow.json").write_text(json.dumps(wf, indent=1))
    rec["finished"] = time.strftime("%FT%T")
    (out / "author.json").write_text(json.dumps(rec, indent=1, default=str))
    print(json.dumps({k: rec.get(k) for k in ("sid", "authored_by", "cost_usd", "usage", "template_errors")},
                     default=str))


if __name__ == "__main__":
    main()
