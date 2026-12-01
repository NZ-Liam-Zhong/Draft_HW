"""Hand-map the GX011216 graph (authored for 27 groups) onto the current 24-group numbering.

    <isaac python.real> remap.py OLD_WORKFLOW NEW_FACTS OUT_DIR LEVEL2GAP_TOOLS_DIR

Authored subgraphs are kept verbatim (task check indices did not change; only group numbers did). The template tail
(g<K>_tmpl*) is dropped and re-appended from the new facts (author.append_template). Merged groups get verify.check
indices = the new group's checks, plus one authored alternative on the merged-in object. Writes OUT_DIR/workflow.json
and OUT_DIR/remap.json."""
import copy
import json
import sys
from pathlib import Path

old_p, facts_p, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, sys.argv[4])
import author as AU  # noqa: E402

OLD2NEW = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 9: 8, 10: 9, 11: 10, 12: 11, 13: 12, 14: 13, 15: 14, 16: 15,
           17: 16, 18: 17, 19: 18, 20: 19, 25: 22, 26: 23}
# merged groups: one extra authored try on the object / mechanism the merge brought in (same pattern as try1)
EXTRA = {
    5: [("mech.run_check", {"check_index": 7, "g": 0})],                      # band_1_left (old g6, not a target)
    18: [("place.pick_place", {"object": "puller_band_1", "check_indices": [25], "grip_mode": "hold"})],  # old g21
    19: [("place.pick_place", {"object": "puller_band_1", "check_indices": [25], "grip_mode": "hold"})],  # old g22
}
EXTRA_SETTLE = {19: 1.5}

old = json.loads(old_p.read_text())
facts = json.loads(facts_p.read_text())
new_groups = {t["group"]: t["checks"] for t in facts["targets"]}
assert sorted(OLD2NEW.values()) == sorted(new_groups), (sorted(OLD2NEW.values()), sorted(new_groups))

wf = {"version": old["version"], "meta": copy.deepcopy(old["meta"]), "nodes": {}, "edges": [],
      "conditional_edges": {}, "subgraphs": {}}
wf["meta"].pop("template_appended", None)
log = {"map": {}, "verify_changed": {}, "extra_try": {}}
for ko, kn in OLD2NEW.items():
    n = 1
    while f"g{ko}_try{n}" in old["nodes"] and "_tmpl" not in old["nodes"][f"g{ko}_try{n}"]["ref"]:
        n += 1
    n -= 1                                                         # authored tries g<ko>_try1..n
    assert n >= 1, ko
    for i in range(1, n + 1):
        ref = old["nodes"][f"g{ko}_try{i}"]["ref"]
        sg = copy.deepcopy(old["subgraphs"][ref])
        new_ref = f"g{kn}_t{i}"
        for nn, nd in sg["nodes"].items():
            if nd.get("tool") == "verify.check":
                was = nd["inputs"].get("indices")
                if sorted(was or []) != sorted(new_groups[kn]):
                    nd["inputs"]["indices"] = list(new_groups[kn])
                    log["verify_changed"][new_ref] = {"was": was, "now": new_groups[kn]}
        wf["subgraphs"][new_ref] = sg
        wf["nodes"][f"g{kn}_try{i}"] = {"type": "subgraph", "ref": new_ref}
    last = n
    if kn in EXTRA:
        last = n + 1
        sn = f"g{kn}_t{last}"
        sg = AU._chain(sn, EXTRA[kn], list(new_groups[kn]))
        if kn in EXTRA_SETTLE:
            for nd in sg["nodes"].values():
                if nd.get("tool") == "verify.check":
                    nd["inputs"]["settle_s"] = EXTRA_SETTLE[kn]
        wf["subgraphs"][sn] = sg
        wf["nodes"][f"g{kn}_try{last}"] = {"type": "subgraph", "ref": sn}
        log["extra_try"][sn] = EXTRA[kn]
    for i in range(1, last + 1):
        wf["conditional_edges"][f"g{kn}_try{i}"] = {
            "router_field": "exit",
            "mapping": {"ok": f"g{kn}_done", "failed": f"g{kn}_try{i + 1}" if i < last else f"g{kn}_fail"}}
    wf["nodes"][f"g{kn}_done"] = {"type": "end", "status": "success"}
    wf["nodes"][f"g{kn}_fail"] = {"type": "end", "status": "failure"}
    log["map"][f"g{ko}"] = {"new": f"g{kn}", "authored_tries": n, "checks_now": new_groups[kn]}
wf["edges"] = [["START", f"g{facts['targets'][0]['group']}_try1"]]
wf = AU.append_template(wf, facts)
wf["meta"]["remap_l2h"] = ("2026-11-14 L2h: authored chains of the 27-group graph (2026-11-13, claude-opus-5-5) "
                           "renumbered to the current 24 groups (task 41dcfe10, film bundle); template tail "
                           "re-generated; merged groups 5/18/19 verify all their checks + one try on the merged-in object")
out.mkdir(parents=True, exist_ok=True)
(out / "workflow.json").write_text(json.dumps(wf, indent=1))
(out / "remap.json").write_text(json.dumps(log, indent=1))
print(json.dumps(log["map"]))
print(json.dumps(log["verify_changed"]))
