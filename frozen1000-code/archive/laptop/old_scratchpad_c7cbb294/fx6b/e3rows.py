# e3rows.py (fixer6b 2026-11-14): history/event clauses Release K refuses at L1 -> Level 2 UNCHANGED (precedent fixer6
# Video_8256 / GX011187 / 019fd53f t0201: level2_checks_fixer2 + native_coverage_fixer2); L1 keeps the static parts.
import json, shutil, os, copy, sys
B = os.path.expanduser("~/rss/fixes6")
WHO = "fixer6b 2026-11-14"

def load(S):
    d = f"{B}/{S}"
    if os.path.exists(f"{d}/staged_twin"):
        shutil.rmtree(f"{d}/staged_twin")
    shutil.copytree(f"{d}/src/twin", f"{d}/staged_twin", ignore=shutil.ignore_patterns("*.npz", "_twin_info*"))
    return d, json.load(open(f"{d}/src/twin/task.json"))

def l2(t, pred, clause, checks, note):
    t.setdefault("level2_checks_fixer2", []).append({"predicate": pred, "clause": clause, "checks": checks,
        "note": note + f"; certified at Level 2, never dropped or weakened; {WHO}"})
    t.setdefault("native_coverage_fixer2", {})[clause] = f"Level 2: level2_checks_fixer2[{pred}]"

def strip(c, keys, why):
    c = copy.deepcopy(c)
    for k in keys:
        c["args"].pop(k, None)
    c["l1_static_fixer6b"] = why
    return c

which = sys.argv[1:]

if "Video_206a" in which:
    S = "egoinfinity__Video_206a839b8614"; d, t = load(S); ch = t["success"]["checks"]; o = copy.deepcopy(ch)
    assert ch[4]["args"] == {"a": "paper_tray", "joint": "slide", "visited_range": [-0.43, -0.25]}
    ch[4] = strip(o[4], ["visited_range"], "drawer closed at the end (q >= -0.008) stays at L1; visited_range (the drawer was "
                  "opened over the run: history) moved unchanged to level2_checks_fixer2[tray_opened_then_closed]")
    ch[4]["holds_at_start"] = True
    ch[4]["l1_static_fixer6b"] += "; holds_at_start true: the drawer starts closed (q 0.0 at start)"
    l2(t, "tray_opened_then_closed", t["final_state"][1], [o[4]],
       "joint_position.visited_range [-0.43,-0.25] is a history over the run (Release K refuses it at L1; ADVICE LEVEL 2)")
    json.dump(t, open(f"{d}/staged_twin/task.json", "w"), indent=2); print(S, "ok")

if "EM1-0770" in which:
    S = "caryx__EM1-0770"; d, t = load(S); ch = t["success"]["checks"]; o = copy.deepcopy(ch)
    assert ch[3]["args"].get("after") == "lid_seat_region" and ch[4]["args"].get("after") == "lid_seat_region"
    ch[3] = strip(o[3], ["after"], "lid in lid_return_region at the end stays at L1; 'after lid_seat_region' (event order) moved "
                  "unchanged to level2_checks_fixer2[lid_returned_after_seating]")
    ch[4] = strip(o[4], ["after"], "jar upright at the end stays at L1; 'after lid_seat_region' (event order) moved unchanged "
                  "to level2_checks_fixer2[jar_upright_after_seating]")
    ch[3]["holds_at_start"] = True; ch[4]["holds_at_start"] = True
    ch[3]["l1_static_fixer6b"] += "; holds_at_start true: the lid starts in lid_return_region (measured 1.0 at start)"
    ch[4]["l1_static_fixer6b"] += "; holds_at_start true: the jar starts upright (measured 1.0 at start)"
    # c0 / c2 carry history 'ever_held' (clause 0: seated and held at some time). K defers c2 but scores c0 as the
    # CURRENT snap state, which contradicts c1 (separate at the end): both go to Level 2 unchanged.
    assert o[0]["args"].get("history") == "ever_held" and o[2]["args"].get("history") == "ever_held"
    t["success"]["checks"] = [c for i, c in enumerate(ch) if i not in (0, 2)]
    l2(t, "lid_seated_and_held", t["final_state"][0], [o[0], o[2]],
       "history ever_held (the lid seated on the jar / snap snapped at some time; at the end it is separate, c1): a "
       "history clause; Release K scored c0 as the current state and could not judge c2 at L1")
    l2(t, "lid_returned_after_seating", t["final_state"][2], [o[3]],
       "containment.after (event ordering; Release K refuses it at L1; ADVICE LEVEL 2)")
    l2(t, "jar_upright_after_seating", t["final_state"][1], [o[4]],
       "upright.after (event ordering; Release K refuses it at L1; ADVICE LEVEL 2)")
    json.dump(t, open(f"{d}/staged_twin/task.json", "w"), indent=2); print(S, "ok")

if "EM1-0796" in which:
    S = "caryx__EM1-0796"; d, t = load(S); ch = t["success"]["checks"]; o = copy.deepcopy(ch)
    assert [c["args"].get("time_scope") for c in ch[:6]] == ["any_past_interval", "any_past_interval_after_open", "terminal",
                                                           "terminal", "terminal", "any_past_interval"]
    new = []
    # c2 terminal: lid centred on the rim -> static at L1
    new.append(strip(o[2], ["time_scope", "require_open_then_place"], "terminal state stays at L1; "
               "require_open_then_place (event order) moved unchanged to level2_checks_fixer2[lid_reseated_after_open_and_place]"))
    # c3 terminal: mug on the tabletop -> static at L1; surface_offset_b 0.01 converted exactly
    c3 = strip(o[3], ["time_scope", "require_open_then_place", "surface_offset_b"], "terminal state stays at L1; "
               "require_open_then_place moved unchanged to Level 2. CONVERT (evaluator ADVICE): surface_offset_b 0.01 = "
               "wood_tabletop's top (slab half z 0.010, origin at its centre) -> point_b [0,0,0.01] in the tabletop frame, "
               "absolute kept: the same |z(mug point_a) - z(tabletop top)| <= 0.005")
    c3["args"]["point_b"] = [0.0, 0.0, 0.01]
    new.append(c3)
    new.append(strip(o[4], ["time_scope", "require_open_then_place"], "terminal state stays at L1; "
               "require_open_then_place moved unchanged to Level 2"))
    new.append(o[6])
    for c in new[:3]:
        c["holds_at_start"] = True
        c["l1_static_fixer6b"] += "; holds_at_start true: the lid starts seated on the upright mug on the tabletop (measured at start)"
    t["success"]["checks"] = new
    # the L2 copies get the same EXACT conversion (L2 operator 2026-11-14: doab_eval refuses surface_offset_b in M too)
    def conv(c):
        c = copy.deepcopy(c); assert c["args"].pop("surface_offset_b") == 0.01
        c["args"]["point_b"] = [0.0, 0.0, 0.01]
        c["converted_fixer6b"] = "surface_offset_b 0.01 -> point_b [0,0,0.01] in wood_tabletop's frame (its top; slab half z 0.010), absolute kept"
        return c
    o[1], o[3] = conv(o[1]), conv(o[3])
    l2(t, "lid_removed_and_placed_on_table", t["final_state"][0], [o[0], o[1], o[5]],
       "c0/c1/c5 time_scope any_past_interval(_after_open): the lid off the rim, on the tabletop, the snap separate at some "
       "past interval (history; Release K refuses at L1; ADVICE LEVEL 2). c1's surface_offset_b converted exactly to "
       "point_b [0,0,0.01] as at L1")
    l2(t, "lid_reseated_after_open_and_place", t["final_state"][1], [o[2], o[3], o[4]],
       "c2-c4 require_open_then_place / time_scope terminal (event order); their terminal states also stay at L1")
    json.dump(t, open(f"{d}/staged_twin/task.json", "w"), indent=2); print(S, "ok", len(o), "->", len(new))
