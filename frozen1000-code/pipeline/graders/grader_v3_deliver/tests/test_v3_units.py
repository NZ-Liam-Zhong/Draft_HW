"""grader v3 unit tests (pure python, no Isaac): a stub Scene of axis-aligned / rotated boxes and one deformable.

    python3 test_v3_units.py <dev doab_eval.py> <dev level1.py> [<live doab_eval.py>]

With the live file given, also checks that the live grader REFUSES the new measures (unmeasurable, never a guess),
i.e. a v3 task can never be scored silently by an old grader.
"""
import importlib.util
import json
import math
import sys
import types

import numpy as np


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def quat_z(deg):
    h = math.radians(deg) / 2
    return np.array([0.0, 0.0, math.sin(h), math.cos(h)])


def corners(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def make_scene(de, boxes, cloth=None, bodies_extra=None):
    """boxes: {name: (p, q, half)} rigid boxes; cloth: (name, points) a deformable"""
    S = de.Scene.__new__(de.Scene)
    S.manifest = {"particle_sets": {}}
    bodies = {n: {"kind": "ObjectSpec", "static": False} for n in boxes}
    bodies.update(bodies_extra or {})
    if cloth:
        bodies[cloth[0]] = {"kind": "ClothSpec"}
    S.info = {"regions": {"bin_zone": {"xy_ranges": [0.0, 0.0, 0.2, 0.2], "z_range": [0.0, 0.15], "frame": ""}},
              "bodies": bodies}
    S.robot = "robot"
    S.surface = np.zeros(3)
    S._cur_value = None
    S._units = None
    S.last = ({}, {})
    S.granular = set()
    S.index = {n: "/W/" + n for n in boxes}
    if cloth:
        S.index[cloth[0]] = "/W/" + cloth[0]
    S.rigid = {"/W/" + n for n in boxes}
    S.colliders = ["/W/" + n + "/col" for n in boxes]
    S._kind = {}
    S._local_pts = {}
    S._open_rim = {}
    S.deform_ref, S.deform_ref_pose = {}, {}
    S.mech = {}
    S.broken_joints = set()
    poses = {"/W/" + n: (np.asarray(p, float), np.asarray(q, float)) for n, (p, q, h) in boxes.items()}
    halves = {"/W/" + n: np.asarray(h, float) for n, (p, q, h) in boxes.items()}
    cl = {"/W/" + cloth[0]: np.asarray(cloth[1], float)} if cloth else {}

    def body_of_path(path):
        while path and path not in S.rigid:
            path = path.rsplit("/", 1)[0]
        return path or None
    S._body_of_path = body_of_path
    S.pose = lambda path: poses.get(path, (np.zeros(3), np.array([0, 0, 0, 1.0])))
    S.usd_pose = S.pose
    S.parts_of = lambda n: [S.index[n]] if n in S.index else (_ for _ in ()).throw(de.Unmeasurable(f"no {n}"))
    S.prim_of = lambda n: S.index[n]
    S.body_of = lambda n: S.index[n] if S.index.get(n) in S.rigid else None
    S.is_family = lambda n: False
    S._virtual_static = lambda n: None
    S.deformable_of = lambda n: S.index.get(n) if S.index.get(n) in cl else None
    S._deformable_or_none = S.deformable_of
    S.deform_points = lambda p: cl[p]
    S._links = lambda p: [p]
    S._check_name_collapse = lambda a: None

    def cpl(path):
        frame = body_of_path(path)
        h = halves[frame]
        full = corners(-h, h)
        return [frame, full, full]
    S._collider_points_local = cpl

    def obbs(name):
        path = S.index[name]
        h = halves[path]
        p, q = poses[path]
        return [(-h, h, p, q)]
    S._collider_obbs = obbs
    return S


FAILS = []


def check(tag, got, want=None, pred=None):
    ok = pred(got) if pred else got == want
    print(("ok   " if ok else "FAIL ") + tag + f"  -> {got!r}" + ("" if ok or pred else f" (want {want!r})"))
    if not ok:
        FAILS.append(tag)


def val(S, c):
    r = S.measure(json.loads(json.dumps(c)))
    return r


def main():
    de = load(sys.argv[1], "de_dev")
    l1 = None
    if len(sys.argv) > 2:
        sys.modules.setdefault("doab_eval", de)
        l1 = load(sys.argv[2], "l1_dev")
    I = [0, 0, 0, 1.0]
    boxes = {
        # a 0.2 m bin region at x,y in [0, 0.2]; cartons: 3 inside, 1 outside, 1 straddling
        "carton_1": ([0.05, 0.05, 0.02], I, [0.02, 0.02, 0.02]),
        "carton_2": ([0.10, 0.10, 0.02], I, [0.02, 0.02, 0.02]),
        "carton_3": ([0.15, 0.15, 0.02], I, [0.02, 0.02, 0.02]),
        "carton_4": ([0.50, 0.10, 0.02], I, [0.02, 0.02, 0.02]),
        "carton_5": ([0.195, 0.10, 0.02], I, [0.02, 0.02, 0.02]),  # origin in, half its volume out (x 0.175..0.215)
        "box": ([0.0, 0.0, 0.05], I, [0.05, 0.05, 0.05]),
        "box_yawed": ([1.0, 0.0, 0.05], quat_z(90), [0.05, 0.02, 0.05]),
        "near": ([0.0, 0.105, 0.05], I, [0.05, 0.05 - 0.0, 0.05]),  # gap: box y max 0.05, near y min 0.055 -> 5 mm
        "touch": ([0.0, -0.099, 0.05], I, [0.05, 0.05, 0.05]),  # overlaps box by 1 mm
        "plate": ([0.6, 0.6, 0.005], I, [0.1, 0.1, 0.005]),
    }
    cloth_pts = np.random.default_rng(0).uniform([0.02, 0.02, 0.0], [0.18, 0.18, 0.01], (200, 3))
    S = make_scene(de, boxes, cloth=("towel", cloth_pts), bodies_extra={"table": {"kind": "StaticSpec", "static": True}})
    region = {"xy_ranges": [0.0, 0.0, 0.2, 0.2], "z_range": [0.0, 0.15]}

    # ---- count / fraction
    sub = {"measure": "containment", "args": {"b": region}, "op": ">=", "value": 1.0}
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": sub}, "op": ">=", "value": 4})
    check("count prefix origin-containment = 4 (carton_5 origin in)", r["value"], 4.0)
    check("count >= 4 passes", r["pass"], True)
    subw = {"measure": "containment", "args": {"b": region, "mode": "whole"}, "op": ">=", "value": 1.0}
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": subw}, "op": ">=", "value": 4})
    check("count prefix WHOLE containment = 3", r["value"], 3.0)
    check("count >= 4 fails with whole", r["pass"], False)
    r = val(S, {"measure": "fraction", "args": {"prefix": "carton_", "check": subw}, "op": ">=", "value": 0.9})
    check("fraction whole = 0.6", r["value"], 0.6)
    r = val(S, {"measure": "count", "args": {"items": ["carton_1", "carton_4"], "check": sub, "statistic": "fraction"},
                "op": ">=", "value": 0.5})
    check("count items statistic fraction = 0.5", (r["value"], r["pass"]), (0.5, True))
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "n_items": 4, "check": sub}, "op": ">=", "value": 4})
    check("count n_items mismatch -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "zz_", "check": sub}, "op": ">=", "value": 1})
    check("count empty prefix -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "items": ["carton_1"], "check": sub}, "op": ">=", "value": 1})
    check("count items+prefix -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": {**sub, "args": {"b": region, "a": "x"}}},
                "op": ">=", "value": 1})
    check("count sub-check with a -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": {**sub, "args": {"b": region, "actor": "r"}}},
                "op": ">=", "value": 1})
    check("count sub-check history arg -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": {"measure": "count", "args": {}, "op": ">=", "value": 1}},
                "op": ">=", "value": 1})
    check("count nested -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": {**sub, "hold_s": 1}}, "op": ">=", "value": 1})
    check("count sub-check hold_s -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": {**sub, "args": {"b": region, "bogus": 1}}},
                "op": ">=", "value": 1})
    check("count sub-check unknown arg -> unmeasurable (sub guard)", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "check": sub, "zzz": 1}, "op": ">=", "value": 1})
    check("count unknown arg -> unmeasurable (guard)", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "ta", "check": sub}, "op": ">=", "value": 1})
    check("count prefix skips static bodies", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "exclude": ["carton_4"], "check": sub, "n_items": 4},
                "op": ">=", "value": 4})
    check("count prefix + exclude (n_items 4) = 4", (r["value"], r["pass"]), (4.0, True))
    r = val(S, {"measure": "count", "args": {"match": "carton_[13]", "check": sub}, "op": ">=", "value": 2})
    check("count match glob = 2", (r["value"], r["detail"]["n_items"]), (2.0, 2))
    r = val(S, {"measure": "count", "args": {"prefix": "carton_", "exclude": ["carton_9"], "check": sub}, "op": ">=", "value": 1})
    check("count exclude typo -> unmeasurable", r["pass"], None)
    r = val(S, {"measure": "count", "args": {"items": ["carton_1"], "exclude": ["carton_1"], "check": sub}, "op": ">=", "value": 1})
    check("count items + exclude -> unmeasurable", r["pass"], None)
    perm = [val(S, {"measure": "count", "args": {"items": it, "check": sub}, "op": ">=", "value": 3})["value"]
            for it in (["carton_1", "carton_2", "carton_3", "carton_4"], ["carton_4", "carton_3", "carton_2", "carton_1"])]
    check("count permutation invariant", perm[0] == perm[1] == 3.0, True)
    names = de.v3_check_names({"measure": "count", "args": {"prefix": "carton_", "check": {"measure": "containment",
                               "args": {"b": "box"}}}}, S.info)
    check("v3_check_names prefix + sub b", sorted(names), ["box", "carton_1", "carton_2", "carton_3", "carton_4", "carton_5"])

    # ---- containment whole
    r = val(S, {"measure": "containment", "args": {"a": "carton_5", "b": region, "mode": "whole"}, "op": ">=", "value": 0.4})
    check("whole straddling carton ~ half volume", r["value"], pred=lambda v: 0.4 <= v <= 0.65)
    r0 = val(S, {"measure": "containment", "args": {"a": "carton_5", "b": region}, "op": ">=", "value": 0.95})
    check("default origin test of the same carton = 1.0 (why whole exists)", r0["value"], 1.0)
    r = val(S, {"measure": "containment", "args": {"a": "carton_1", "b": region, "mode": "whole"}, "op": ">=", "value": 1.0})
    check("whole fully inside = 1.0", (r["value"], r["pass"]), (1.0, True))
    r = val(S, {"measure": "containment", "args": {"a": "towel", "b": region, "mode": "whole"}, "op": ">=", "value": 1.0})
    check("whole on a deformable -> unmeasurable", r["pass"], None)
    S2 = make_scene(de, {"c": ([0.1, 0.1, 0.0195], I, [0.02, 0.02, 0.02])})
    r = val(S2, {"measure": "containment", "args": {"a": "c", "b": region, "mode": "whole"}, "op": ">=", "value": 1.0})
    check("whole: 0.5 mm under the floor within the 1 mm slack", r["value"], 1.0)

    # ---- side_of
    def so(args, **kw):
        return val(S, {"measure": "side_of", "args": args, "op": ">", "value": 0.0, **kw})
    r = so({"a": "carton_4", "b": "carton_1", "side": "right"})
    check("side_of right (world +x) of carton_1", r["value"], pred=lambda v: abs(v - 0.45) < 1e-6)
    r = so({"a": "carton_4", "b": "carton_1", "side": "left"})
    check("side_of left fails", r["pass"], False)
    r = so({"a": "carton_3", "b": "carton_1", "side": "behind"})
    check("side_of behind = +y world (0.10)", r["value"], pred=lambda v: abs(v - 0.10) < 1e-6)
    r = so({"a": "carton_1", "b": "carton_3", "side": "front"})
    check("side_of front", r["pass"], True)
    r = so({"a": "carton_4", "b": "carton_1", "side": "right", "view_right_world": [0, 1, 0]})
    check("side_of view_right +y: carton_4 (dy 0.05) right", r["value"], pred=lambda v: abs(v - 0.05) < 1e-6)
    # box_yawed is turned 90 deg: its +x is world +y; a thing at world +y of it is on its 'right' in its frame
    S.index["probe"] = "/W/probe"
    S3 = make_scene(de, {"ref": ([0, 0, 0.05], quat_z(90), [0.05, 0.02, 0.05]), "p": ([0, 0.3, 0.05], I, [0.01] * 3)})
    r = val(S3, {"measure": "side_of", "args": {"a": "p", "b": "ref", "side": "right", "frame": "reference"}, "op": ">", "value": 0})
    check("side_of reference frame (yawed 90: right = world +y)", r["value"], pred=lambda v: abs(v - 0.3) < 1e-6)
    r = val(S3, {"measure": "side_of", "args": {"a": "p", "b": "ref", "side": "right"}, "op": ">", "value": 0})
    check("side_of world frame same scene: not right (dx 0)", r["pass"], False)
    r = so({"a": "carton_5", "b": "carton_2", "side": "right", "mode": "whole", "from": "edge"})
    check("side_of whole+edge: carton_5 x 0.175 vs carton_2 edge 0.12 -> 0.055", r["value"],
          pred=lambda v: abs(v - 0.055) < 1e-6)
    r = so({"a": "carton_4", "b": "bin_zone", "side": "right", "from": "edge"})
    check("side_of region from edge: 0.5 - 0.2 = 0.3", r["value"], pred=lambda v: abs(v - 0.30) < 1e-6)
    r = so({"a": "carton_4", "b": "carton_1", "side": "up"})
    check("side_of bad side -> unmeasurable", r["pass"], None)
    r = so({"a": "carton_4", "b": "carton_1", "side": "right", "axis": [1, 0, 0]})
    check("side_of side+axis -> unmeasurable", r["pass"], None)
    r = so({"a": "carton_4", "b": "carton_1", "axis": [1, 0, 0]})
    check("side_of axis", r["value"], pred=lambda v: abs(v - 0.45) < 1e-6)
    r = so({"a": "carton_4", "b": "carton_1", "side": "right", "point_a": [0, 0, 0]})
    check("side_of unknown arg -> unmeasurable", r["pass"], None)

    # ---- apart
    r = val(S, {"measure": "apart", "args": {"a": "box", "b": "near"}, "op": ">", "value": 0.002})
    check("apart 5 mm gap", r["value"], pred=lambda v: abs(v - 0.005) < 1e-6)
    r = val(S, {"measure": "apart", "args": {"a": "box", "b": "touch"}, "op": ">", "value": 0.002})
    check("apart overlapping 1 mm -> <= 0, fails", (r["value"] <= 0, r["pass"]), (True, False))
    S5 = make_scene(de, {"stick_x": ([0, 0, 0.05], I, [0.2, 0.005, 0.005]), "stick_y": ([0, 0, 0.05], I, [0.005, 0.2, 0.005]),
                         "stick_far": ([0, 0, 0.0601], I, [0.005, 0.2, 0.005])})
    r = val(S5, {"measure": "apart", "args": {"a": "stick_x", "b": "stick_y"}, "op": ">", "value": 0.002})
    check("apart crossed sticks (no vertex inside the other) -> overlap", (r["value"] < 0, r["pass"]), (True, False))
    r = val(S5, {"measure": "apart", "args": {"a": "stick_x", "b": "stick_far"}, "op": ">", "value": 0.0})
    check("apart crossed sticks 0.1 mm above each other -> small positive", r["value"], pred=lambda v: 0 < v <= 0.0002)
    r = val(S, {"measure": "apart", "args": {"a": "towel", "b": "carton_4"}, "op": ">", "value": 0.002})
    check("apart deformable vs box", r["value"], pred=lambda v: v > 0.2)
    r = val(S, {"measure": "apart", "args": {"a": "box", "b": "box"}, "op": ">", "value": 0.0})
    check("apart same thing -> unmeasurable", r["pass"], None)

    # ---- on
    S6 = make_scene(de, {"plate": ([0, 0, 0.005], I, [0.1, 0.1, 0.005]), "table": ([0, 0, -0.5], I, [1.0, 1.0, 0.5]),
                         "cup": ([0, 0, 0.03], I, [0.02, 0.02, 0.02]), "half": ([0.1, 0.05, 0.03], I, [0.02, 0.02, 0.02]),
                         "fly": ([0, -0.05, 0.05], I, [0.02, 0.02, 0.02]), "yawcup": ([0.05, -0.05, 0.03], quat_z(45), [0.02, 0.02, 0.02])})
    r = val(S6, {"measure": "on", "args": {"a": "cup", "b": "plate"}, "op": ">=", "value": 0.5})
    check("on: cup resting on plate -> 1.0", (r["value"], r["pass"]), (1.0, True))
    r = val(S6, {"measure": "on", "args": {"a": "half", "b": "plate"}, "op": ">=", "value": 0.5})
    check("on: half overhanging plate -> 0.5", r["value"], pred=lambda v: abs(v - 0.5) < 1e-6)
    r = val(S6, {"measure": "on", "args": {"a": "fly", "b": "plate"}, "op": ">=", "value": 0.5})
    check("on: 20 mm above plate -> 0 (not supported)", r["value"], 0.0)
    r = val(S6, {"measure": "on", "args": {"a": "plate", "b": "table"}, "op": ">=", "value": 0.5})
    check("on: plate on big table (corners outside footprint)", r["value"], 1.0)
    r = val(S6, {"measure": "on", "args": {"a": "cup", "b": "table"}, "op": ">=", "value": 0.5})
    check("on: cup is on the plate, not directly on the table -> 0", r["value"], 0.0)
    r = val(S6, {"measure": "on", "args": {"a": "yawcup", "b": "plate"}, "op": ">=", "value": 0.5})
    check("on: yawed cup fully on plate -> 1.0", r["value"], pred=lambda v: abs(v - 1.0) < 1e-6)
    r = val(S6, {"measure": "count", "args": {"items": ["cup", "half", "fly"], "check": {"measure": "on", "args": {"b": "plate"},
                "op": ">=", "value": 0.5}}, "op": ">=", "value": 2})
    check("count of on >= 0.5 -> 2", (r["value"], r["pass"]), (2.0, True))

    # ---- outside
    r = val(S, {"measure": "outside", "args": {"a": "carton_4", "b": region}, "op": ">=", "value": 1.0})
    check("outside: carton_4 outside the bin region", (r["value"], r["pass"]), (1.0, True))
    r = val(S, {"measure": "outside", "args": {"a": "carton_1", "b": region}, "op": ">=", "value": 1.0})
    check("outside: carton_1 inside -> 0", r["value"], 0.0)
    r = val(S, {"measure": "outside", "args": {"a": "towel", "b": "bin_zone"}, "op": ">=", "value": 1.0})
    check("outside: deformable centroid inside named region -> 0", r["value"], 0.0)
    S4 = make_scene(de, {"c": ([0.21, 0.1, 0.02], I, [0.005] * 3)})
    r = val(S4, {"measure": "outside", "args": {"a": "c", "b": region}, "op": ">=", "value": 1.0})
    check("outside: 10 mm out", r["value"], 1.0)
    r = val(S4, {"measure": "outside", "args": {"a": "c", "b": region, "margin_m": 0.02}, "op": ">=", "value": 1.0})
    check("outside: 10 mm out but margin 20 mm -> 0", r["value"], 0.0)
    r = val(S, {"measure": "outside", "args": {"a": "carton_4", "b": region, "_probe": [[0, 0, 0]]}, "op": ">=", "value": 1})
    check("internal _probe refused in a task", r["pass"], None)

    # ---- level1 helpers
    if l1 is not None:
        check("v3_options {} for a plain task", l1.v3_options({"success": {"checks": []}, "instruction": "x"}), {})
        for bad in ({"settle_s": "4"}, {"settle_s": 0}, {"settle_s": True}, {"detail_checks": {}}):
            try:
                l1.v3_options(bad)
                check(f"v3_options refuses {bad}", False, True)
            except ValueError:
                check(f"v3_options refuses {bad}", True, True)
        check("v3_options keeps v3 keys", sorted(l1.v3_options({"settle_s": 4.0, "detail_checks": [], "level2_checks_v3": [{}]})),
              ["detail_checks", "level2_checks_v3", "settle_s"])
        rec = [{"check": {"measure": "containment", "args": {"a": "x", "b": "y"}, "op": ">=", "value": 1.0}, "value": 0.0, "pass": False},
               {"check": {"measure": "distance", "args": {"a": "x", "b": "y"}, "op": "<=", "value": 0.05}, "value": 0.06, "pass": False},
               {"check": {"measure": "upright", "args": {"a": "x"}, "op": ">=", "value": 0.9}, "value": 0.99, "pass": True}]
        rep = l1.negative_control_report(rec)
        check("negctl: upright already passes", rep["core_already_passing"], [2])
        check("negctl: distance 1 cm off is not a clear margin", rep["core_failing_without_clear_margin"], [1])
        check("negctl: ok False (a check passes)", rep["ok"], False)
        rep = l1.negative_control_report(rec[:1])
        check("negctl: single clear failing check -> ok", (rep["ok"], rep["checks"][0]["clear_margin"]), (True, True))

    # ---- live grader refuses every new measure (never scored silently)
    if len(sys.argv) > 3:
        live = load(sys.argv[3], "de_live")
        L = make_scene(live, boxes, cloth=("towel", cloth_pts))
        for c in ({"measure": "count", "args": {"prefix": "carton_", "check": sub}, "op": ">=", "value": 4},
                  {"measure": "side_of", "args": {"a": "carton_4", "b": "carton_1", "side": "right"}, "op": ">", "value": 0},
                  {"measure": "apart", "args": {"a": "box", "b": "near"}, "op": ">", "value": 0.002},
                  {"measure": "outside", "args": {"a": "carton_4", "b": region}, "op": ">=", "value": 1.0},
                  {"measure": "on", "args": {"a": "carton_4", "b": "box"}, "op": ">=", "value": 0.5}):
            r = L.measure(c)
            check(f"live refuses {c['measure']}", r["pass"], None)
        r = L.measure({"measure": "containment", "args": {"a": "carton_5", "b": region, "mode": "whole"}, "op": ">=", "value": 1.0})
        check("live reads mode 'whole' as the ORIGIN test (deploy order matters)", r["value"], 1.0)

    print(f"\n{'ALL PASS' if not FAILS else 'FAILURES: ' + str(len(FAILS))}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
