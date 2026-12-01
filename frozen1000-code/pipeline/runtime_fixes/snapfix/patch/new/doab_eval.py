"""Measure a RoboSimStudio task.json's success checks on an exported Isaac bundle (PhysX attached).

Import inside Isaac Sim's python after the bundle's stage is open (and, for a live run, attached to PhysX with
``get_physx_simulation_interface().attach_stage``)::

    scene = Scene(bundle_dir, twin_dir, stage)
    scene.on_step(t)            # every physics step: buttons / latches count presses (cheap)
    scene.sample(t)             # every sample: caches origins for speed
    scene.measure(check) -> {"value", "pass", "detail"};  scene.measure_all(checks)
    HoldTracker(checks)         # hold_s windows over many samples

Names: an object name is the shallowest prim with that name under the stage (``/root/Objects``, ``/root/Static``
first); the embodiment name (twin_info ``robot``) is ``/root/Robots``; regions and cavities come from the twin's
scene.py via ``twin_info.json`` (written by twin_info.py with RoboSimStudio's venv); mechanisms come from the
manifest's rss-mechanism/1 descriptors.

A thing's *origin* is its rigid body's frame (PhysX pose); for an object prim that is not itself a rigid body, its
shallowest rigid-body descendant, else its USD world transform (static). Its *points* are its world collision
geometry (mesh vertices subsampled to <= 400; a Cube/other gprim collider gives its 8 bound corners), or, for a
deformable, its current simulated points.

MEASURE DEFINITIONS -- RoboSimStudio's own where it defines the measure
(robosimstudio/assetlib/vocabulary/regions.py, motion.py; domains/rigid/measures/regions.py, jaws.py):

* containment(a, b) [fraction]  -- RSS regions.py ``containment``; a FRAME-ATTACHED region's box is placed with the
  frame's full current pose (rotation included): identical to RSS ``region_bounds`` (translation only) while the
  frame has no rotation, physically right when it has (019fdeed's flipped keyboard). An object's cavity is such a
  box in the object's frame. A region without a frame (work surface) stays a world-axis box; an object without a
  cavity is the world AABB of its current collision points (fcf71's yawed boxes). b is a region
  (scene.py RegionSpec: xy_ranges / z_range relative to its frame object's origin; empty frame = the work-surface
  frame), an object (its cavity, else its local collision AABB, both offset from its origin the same way), or an
  inline ``{"ranges"|"xy_ranges", "z_range", "frame"?}``. A RIGID a tests its ORIGIN POINT only (0.0 or 1.0, as
  domains/rigid/measures/regions.py does); a deformable a gives the fraction of its points inside.
  ``detail.vertex_fraction`` also reports the fraction of a's collision points inside (extra, not judged).
* height(a[, b]) [m]  -- RSS motion.py ``body_height`` (z of a's origin; mean z of a deformable's points), stated
  in the WORK-SURFACE frame like every RSS ``at=`` / region: world z minus the cell's surface_frame z (0 on cell
  'void', 0.75 on bench cells). Calibrated: GX011176 (cell exercise_desk) heights "<= 0.07" hold at start only so.
  With b (not in RSS; the builders' stated readings): z of a's origin minus b's ORIGIN z when b is an object
  (rss.body / articulated, static or free: caryx EM1-0586 "signed world z(a)-z(b)" between origins, a bottle in a
  dish's recessed well), minus b's TOP when b is a support (rss.slab / StaticSpec: EM1-0721 "above the tabletop")
  or a deformable.
* height(a, statistic="z_extent") [m] -- its vertical extent, max z - min z over its points (deformable vertices).
* containment(a, b=[region, ...] | {"any_of": [...]}) -- inside ANY of several regions: the max over them.
* containment(a, b={"frame", "compartments": [{xy_ranges, z_range}...], "ordinal": n | "middle", "view_right_world" |
  "view_frame"}) -- the n-th compartment left to right as the viewer sees the container NOW (centres projected on
  the viewer's right; neighbours within 5 mm: unmeasurable).
* fill_fraction(a, b) [fraction] -- the share of a's particles (a granular / particle body's points, e.g. Newton MPM
  pins, or a deformable's points) inside b (region / inline box / container), by containment's point test.
* joint_cycles(a, joint, high, low, history="count_over_episode") [count] -- full cycles of a joint coordinate (>= high,
  down to <= low, back to >= high) since the start; Level 1 defers it to Level 2 (history).
* wiped_with(a=cloth, b=device) [fraction] -- contact-sweep coverage: the share of b's top-surface cells (cell_m grid)
  touched by a's points within contact_m of that surface since the start. History: Level 1 defers it to Level 2.
* speed(a) [m/s]  -- RSS motion.py ``linear_speed``: |linear velocity| of a (mean over a deformable's points);
  here the NET displacement of a's origin (or point mean) over the last SPEED_WINDOW_S (0.2 s) of samples / that
  span (2026-11-13: a one-sample finite difference failed resting things on one-frame jitter, 8752272's pile tags at
  0.021-0.027 m/s with no net motion; a sustained slide still reads its speed). Angular excluded.
* distance(a, b) [m]  -- not in RSS's vocabulary; the twin builders measured ``holds_at_start`` as the distance
  between the two things' positions (``sim[a].position``: body origin, a deformable's point mean -- e.g. the stool
  twin's run/initial_checks.json "frame_to_seat_origin_distance_m"), so: ORIGIN-TO-ORIGIN distance. With a_points /
  b_points (indices into a's / b's full point arrays) and reduction centroid_distance: those points' centroids;
  a_set / b_set / feature_a / feature_b name a deformable's particle set in the bundle's manifest particle_sets
  (else UNMEASURABLE), and landmark "<set>_centroid" is that set's centroid.
  b a region (scene.py RegionSpec name or inline ranges): distance from a's origin to the region's CENTRE, the box
  taken in its frame's FULL pose (RegionSpec: "in the frame of whatever it is attached to"; containment keeps RSS's
  translation-only region_bounds, which the builders ran); ``detail.distance_to_box`` is 0 inside it.
  ``detail`` also reports the AABB-centre distance and the closest collision-point gap. b a support SLAB
  (StaticSpec): the gap between a's collision points and the slab's box (0 resting on it; 3f3b9721's "closest
  surface gap" for "tool resting on the table"); a static box-declared body without cavity counts as a slab. Only
  for contact-scale thresholds (<= 1 cm): larger ones (a screw within 0.12 m of a drop zone) stay origin-to-origin,
  the builders' convention.
* upright(a) [cos]  -- not in RSS: dot(a's local +z axis in world, world +z). Variants: ``axis`` / ``local_axis``
  (which local axis), ``world_axis`` (against which world axis), ``unsigned`` (absolute value), ``horizontal_project`` (a's axis projected on world xy first: yaw only). With units
  "rad"/"deg" (or a b): the ANGLE between a's local +z and b's local +z (world +z without b), in those units.
  ``axis: "sewn_bottom_to_mouth"`` (a bag): cos between world up and (mouth-end centroid - sewn-end centroid) of
  its particles (rss.bag's local +x runs sewn end -> mouth; the builders' stated definition). A bag with no axis
  given uses it too (a bag's film normal says nothing about standing up: 39fc7ea2, 81aae).
* containment in a THIN object (< 3 cm tall: a floor slab, tray, plate) with no cavity/region: its footprint with
  RSS's default region window: from its bottom to 0.15 m above its top (RegionSpec.z_range default, BDDL
  "resting on it is in it").
* containment extras: ``region`` {ranges, z_range} with b an object (``frame: "b"``): that box offset from b's
  origin; ``mode: "full_object"``: the share of a's collision points inside instead of its origin.
* history args (``actor``, ``arm``, ``after_contact_sequence``, ``minimum_contact_s``, ``requires_prior_lift_m``,
  ``prior_lift_hold_s``): Level 1 is a goal-state test, so the FINAL-STATE part is measured, the args are listed
  in ``detail.history_deferred``, and the run is flagged ``needs_level2_history``.
* landmarks (distance / height): ``point_a`` / ``point_b`` are points in a's / b's BODY frame through their live
  poses (the twins' stated definition, caryx EM1-0616); height then is (pa - pb) along ``axis`` (x/y/z or a
  vector, default z), ``absolute`` for |.|. containment ``geometry: "collision_vertices"`` = ``mode: full_object``.
* encircles(a = a band / closed rod, b = object or region[, axis = x|y|z|[vector]|"auto" (the band's plane normal);
  default z, RSS's vertical peg]) -- robosimstudio_materials.rod.band
  ``loop_winding`` + ``encircles``: |turns| of the band's segment chain round b's axis line (through b's box centre),
  counted only if at least half a turn lies within b's extent along the axis; 0 otherwise. With value true/false:
  the encircles boolean. Use e.g. {"measure": "encircles", "args": {"a": "band", "b": "stack"}, "op": ">=", "value": 0.9}.
* ``history``: "minimum_over_episode" (least value sampled so far) or "minimum_while_near" (joint_position: least
  value while ``part`` is within ``near_m`` of ``region``; +inf before).
* joint_position(a, joint) [rad | m]  -- not in RSS's vocabulary as such: the joint's coordinate, frame 1 in frame 0
  about (revolute, radians) or along (prismatic, metres) its axis, from the two bodies' current poses.
* hands_clear(a[, b]) [m]  -- RSS jaws.py ``hands_clear``: distance from a's origin to the NEAREST tool-centre point
  of any arm. TCP here = midpoint of the arm's two finger bodies (else its last link's origin): RSS's ee_offset is
  not in the bundle, so this is an approximation. If a is the embodiment itself (no part named): the minimum over
  every dynamic object under /root/Objects.
* mechanism_state(a) [state]  -- from the manifest descriptor of mechanism a:
  - snap / join (states[0] joined, states[-1] free): joined iff the joined state's joints are enabled, no break
    event was seen for them, and b's pose in a's frame is within 5 mm and 5 deg of ``params.rel_pose``; else free.
  - screw (seated / threaded / loose): seated iff seated joints enabled, within 5 mm of rel_pose and its axis tilted
    <= 5 deg (rotation ABOUT the screw axis is free: a seated screw stops at any angle);
    threaded iff threaded joints enabled, lateral offset <= 5 mm, tilt <= 5 deg, axial offset <= thread_len + 5 mm;
    else loose.
  - button / switch: from its key joint (rss_isaac_export/latch_runtime.py ``_Key``): momentary -> pressed while
    the key is past trigger_m, else released; ``params.latch`` true -> toggles through its states per press,
    counted every physics step from the run's start.
  - latch (awake / asleep): latch_runtime.py ``LatchController`` stepped every physics step; with args.sequence /
    min_presses its ``reading`` (``pending`` until met).
  - seal / stick (hold a deformable: no rigid mated pose) or any descriptor without rel_pose: the state whose
    joints are all enabled and unbroken, else the joint-free state (soft attachment flag reported in detail).
  - band (bound / loose; exporter _band_descriptor, measured): port of the twin's band_metrics -- the closed loop of
    params.nodes encircles every leaf (connected component) of b's deformable mesh along its principal axis
    (fraction >= params.bound.enclosed_fraction_min, 0.999) and its strain vs natural_length_m >= strain_min (0.003).
  No exporter controller implements snap/seal/screw ``triggers`` in Isaac (only latch_runtime.py exists), so
  those states change only by joint enables / PhysX breaks, never by parts coming within pos_tol_m.
  Anything else -> ``pass: null`` with the reason (never guessed).
* hold_s: a check passes only if it passes at every sample in its last hold_s window (``HoldTracker``).

GRADER v3 MEASURES (rubric v3, 2026-11-21; OPT-IN: a check that does not name them is measured exactly as before)
* count(items | prefix | match, check[, exclude, statistic, n_items, include_static]) [count | fraction] -- how many
  things of a group satisfy a sub-check. ``items``: a list of names; ``prefix``: every twin body (twin_info bodies)
  whose name starts with it; ``match``: an fnmatch glob ("pink_*_wallet_*"); dynamic bodies only unless
  ``include_static``; ``exclude``: exact names taken out of a prefix / match group (a name not in it: unmeasurable,
  a typo); ``n_items``: the group size the author expects (another size is unmeasurable, never a silently wider /
  narrower group). A prefix can catch a container of the items (53b75's "pink_" catches pink_stock_bag): exclude it. ``check``: {"measure", "args" (no ``a``: filled per
  item), "op", "value"[, "units"]}, any of containment / outside / side_of / apart / upright / height / distance /
  joint_position / mechanism_state, measured per item exactly as a check of its own (same guards); no history args,
  no nesting. Value: the number passing, or with ``statistic: "fraction"`` (or measure ``fraction``) that number
  over the group size. An item that cannot be judged makes the count unmeasurable (never counted as a miss).
  Interchangeable items are counted, never named: "any 4 cartons in mailer_1" = count(prefix carton_, containment
  b mailer_1) >= 4.
* side_of(a, b, side[, frame, axis, mode, from, view_right_world, view_frame]) [m] -- signed distance of a past the
  half-plane through b on ``side`` (left / right / front / behind): > 0 on that side. b is a thing (its centre) or a
  region (its box centre). ``frame: "world"`` (default): the viewer's right is ``view_right_world`` (default world
  +x, the compartments' convention) or a ``view_frame`` prim's +x; "behind" = away from the viewer = up x right
  (world +y by default), "front" its opposite. ``frame: "reference"``: b's own axes (+x right, +y behind; a region:
  its frame's axes). Directions are projected on the horizontal. ``axis``: an explicit [x, y, z] direction (world or
  b's frame) instead of ``side``. ``mode: "centroid"`` (default: a's centre) or ``"whole"`` (a's LEAST advanced
  collision point / vertex: all of a on that side); ``from: "centre"`` (default) or ``"edge"`` (the plane through
  b's furthest point on that side: beyond b entirely).
* apart(a, b) [m] -- the least surface gap between a and b (<= 0: touching / overlapping), never generous: a LOWER
  bound of the true gap. Rigid vs rigid: per pair of convex collider pieces (box / convex hull) an exact LP (the
  largest ball inside both: overlap; else twice the plane-distance midpoint gap: exact for facing faces, down to
  1/sqrt(3) of the gap corner to corner), pieces > 5 cm apart by their box gap. A deformable: its points against
  the other's pieces; two deformables: the closest point pair. "Separately / not touching" = apart > a contact
  tolerance (e.g. 0.002); a concave collider approximated by its box reads its box.
* outside(a, b[, margin_m, region args as containment]) [1 / 0] -- 1.0 when a's CENTRE (deformable: point mean;
  chain: link-origin mean; rigid: its collision box centre) is outside containment's box / cavity / bag pocket for b
  (grown by margin_m on every side), else 0.0. ``{"measure": "outside", "args": {"a": .., "b": ..}, "op": ">=",
  "value": 1.0}``.
* on(a, b[, support_gap_m 0.005]) [fraction] -- "a on b / stacked on b": a is SUPPORTED by b (a's lowest point within
  [-3 mm, support_gap_m] of b's top under a's footprint, b's own collision vertices / points only) and the value is
  the share of a's xy footprint (convex hull) over b's footprint (b's part at or below a's bottom); 0.0 when not
  supported. Rubric "on X" = on >= 0.5.
* containment ``mode: "whole"`` (rigid a): the share of a's VOLUME inside (a grid of samples inside each convex
  collider), and 1.0 exactly when every collision vertex / box corner is inside (1 mm slack, as the origin test):
  a 1.0 threshold means the whole object, a fractional one that share of its volume (the origin test's 0.95 is
  really 0 or 1). A deformable a is refused (its points' share already means what it says).
"""

from __future__ import annotations

import json
import re
import re as _re_mod  # parts_of has function-local `import re`: module alias for its early lines
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

POS_TOL_M = 5e-3
THIN_M = 0.03
ENCIRCLE_MARGIN_M = 0.005
BAG_RAY_R_M = 0.012
SPEED_WINDOW_S = 0.2  # speed = net displacement over this window of samples (not one-frame jitter)
FILM_SUPPORT_TOL_M = 1e-3  # an item resting on film sits restOffset (0.4-0.5 mm) above it (film agent's rule)
FILM_FOOTPRINT_SHRINK = 0.8  # film counted as under an item: its xy footprint shrunk to this share...
FILM_FOOTPRINT_MIN_HALF_M = 0.015  # ...but at least this half-width (sim meshes have 1-2 cm edges)
FILM_PEN_M = 0.001  # film points deeper than this inside an item's collision box = the film runs through it  # xy radius for "film above and below" (a bag's particle spacing is ~7-9 mm)
SLAB_GAP_MAX_M = 0.01  # a distance-to-slab threshold this small is a contact test: measured as the surface gap
FILM_CONTACT_GAP_M = 0.003  # the film-plane fallback also needs the film within this of the item's bottom (contact)
FILM_PLANE_RMS_M = 0.002  # the film under an item counts as a plane (for its own normal) at this rms or less
HULL_SLACK_M = 0.012  # extra support gap over a convex-decomposed collider's authored vertices (its hulls sit higher)
ORIGIN_TOL_M = 1e-3  # a rigid origin test's slack on every bound: PhysX rests bodies ~um below a support (contact offset)
# every args key each measure READS (2026-11-13, coordinator: a silently ignored key makes a check pass with another
# meaning than written -- refused, never ignored). Keys outside these (plus COMMON_ARGS, HISTORY_ARGS and the point
# aliases / frame keys normalised in _value) make the check UNMEASURABLE. Measures not listed are not guarded.
COMMON_ARGS = {"a", "b", "history", "temporal", "_world_z"}
POINT_ALIASES = {"a_local", "b_local", "a_point", "b_point", "offset_a", "offset_b", "local_point_a", "local_point_b",
                 "a_point_local", "b_point_local", "a_frame", "b_frame", "frame_a", "frame_b"}
MEASURE_ARGS = {
    "containment": {"region", "mode", "geometry", "points", "particle_set", "support", "support_gap_m", "frame", "ranges", "xy_ranges", "z_range", "radius", "z_min", "z_max", "samples",
                    "radius_b", "z_range_b", "point_a", "b_set"},
    "distance": {"point_a", "point_b", "a_offset", "b_offset", "a_points", "b_points", "axes", "reduction", "metric", "frame", "surface_offset_a", "surface_offset_b", "feature_a", "feature_b",
                 "a_feature", "b_feature", "a_set", "b_set", "particle_set_a", "particle_set_b"},
    "height": {"point", "point_a", "point_b", "relative_to", "statistic", "absolute", "axis", "feature", "method",
               "reference", "a_set", "b_set"},
    "upright": {"axis", "local_axis", "axis_a", "axis_b", "world_axis", "unsigned", "horizontal_project"},
    "speed": {"definition"},
    "joint_position": {"joint", "near_m", "part", "region"},
    "joint_cycles": {"joint", "low", "high"},
    "mechanism_state": {"stamped"},
    "hands_clear": {"definition"},
    "wiped_with": {"cell_m", "contact_m", "top_band_m"},
    # grader v3 (opt-in measures, 2026-11-21)
    "count": {"items", "prefix", "match", "exclude", "check", "statistic", "n_items", "include_static"},
    "fraction": {"items", "prefix", "match", "exclude", "check", "statistic", "n_items", "include_static"},
    "side_of": {"side", "frame", "axis", "mode", "from", "view_right_world", "view_frame"},
    "apart": set(),
    "outside": {"margin_m", "region", "frame", "ranges", "xy_ranges", "z_range", "b_set"},
    "on": {"support_gap_m"},
}
V3_MEASURES = {"count", "fraction", "side_of", "apart", "outside", "on"}
COUNT_SUB_MEASURES = {"containment", "outside", "side_of", "apart", "on", "upright", "height", "distance",
                      "joint_position", "mechanism_state"}
ON_PEN_M = 0.003  # on: a's lowest point may sit this far below b's top (contact offsets / soft contact)
WHOLE_PER_AXIS = 10  # containment mode "whole": volume grid per collider box axis...
WHOLE_MAX_SAMPLES = 1500  # ...thinned to at most this many samples per thing (the bag pocket test is per point)
APART_NEAR_M = 0.05  # apart: convex piece pairs whose world boxes are nearer than this get the exact LP bound


REGION_KEYS = {"ranges", "xy_ranges", "z_range", "frame", "compartments", "any_of", "ordinal", "view_frame",
               "view_right_world", "point"}
REGION_ANNOTATION = re.compile(r"^(note|notes|comment|source|convention)$|^(note|comment)_|_source$|_fixer\w*$|^_")


def unknown_region_keys(args):
    """keys of a region dict (args b / region, their compartments / any_of members) that the box does not read and
    that are not annotations (note*, comment*, *_source, *_fixer<N>, convention, leading _): a bound, shape or frame
    the box would silently drop (Release L, coordinator 2026-11-13)"""
    out = []
    for k in ("b", "region"):
        v = args.get(k)
        ds = [v] if isinstance(v, dict) else [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
        for d in list(ds):
            ds += [x for x in (d.get("compartments") or []) + (d.get("any_of") or []) if isinstance(x, dict)]
        for d in ds:
            out += [f"{k}.{x}" for x in d if x not in REGION_KEYS and not REGION_ANNOTATION.search(x)]
    return sorted(set(out))


def unknown_args(m, args):
    """args keys measure m does not read (empty for an unguarded measure)."""
    if m not in MEASURE_ARGS:
        return []
    ok = COMMON_ARGS | HISTORY_ARGS | POINT_ALIASES | MEASURE_ARGS[m]
    return sorted(k for k in args if k not in ok)


def v3_group(args, info):
    """grader v3 count group: ``items`` as given, or the twin bodies (twin_info bodies) named ``prefix``* or matching
    the glob ``match``, dynamic ones only unless ``include_static``, minus the names in ``exclude``. ValueError when
    it is not exactly one of items / prefix / match, or an exclude name is not in the group (a typo)."""
    import fnmatch

    given = [k for k in ("items", "prefix", "match") if k in args]
    if len(given) != 1:
        raise ValueError("count: give exactly one of items (a list of names), prefix or match")
    if "items" in args:
        names = args["items"]
        if not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names):
            raise ValueError(f"count items {names!r}: a non-empty list of names")
        if len(set(names)) != len(names):
            raise ValueError("count items: a name is listed twice")
        if "exclude" in args:
            raise ValueError("count: exclude is for prefix / match groups")
        return list(names)
    key = given[0]
    pat = args[key]
    if not isinstance(pat, str) or not pat:
        raise ValueError(f"count {key} {pat!r}: a non-empty string")
    bodies = (info or {}).get("bodies") or {}
    hit = (lambda n: n.startswith(pat)) if key == "prefix" else (lambda n: fnmatch.fnmatchcase(n, pat))
    names = sorted(n for n, s in bodies.items() if hit(n) and (
        args.get("include_static") or not ((s or {}).get("static") or "Static" in str((s or {}).get("kind", "")))))
    ex = args.get("exclude") or []
    if not isinstance(ex, list) or not all(isinstance(n, str) for n in ex):
        raise ValueError(f"count exclude {ex!r}: a list of names")
    missing = sorted(set(ex) - set(names))
    if missing:
        raise ValueError(f"count exclude {missing}: not in the {key} {pat!r} group")
    names = [n for n in names if n not in set(ex)]
    if not names:
        raise ValueError(f"count {key} {pat!r}: no twin body in the group")
    return names


def v3_check_names(check, info=None):
    """grader v3: the names a count check measures (its items, or the twin bodies its prefix picks; static ones
    only with include_static, as Scene.count_items) plus the names in its sub-check's b -- for Level 1's name-map
    guards, which read only args a / b. Empty for any other check."""
    if check.get("measure") not in ("count", "fraction"):
        return set()
    args = check.get("args") or {}
    out = set()
    try:
        out |= set(v3_group(args, info))
    except ValueError:
        pass  # the check itself reports it unmeasurable
    sb = ((args.get("check") or {}).get("args") or {}).get("b") if isinstance(args.get("check"), dict) else None
    if isinstance(sb, str):
        out.add(sb)
    return out


TEMPORAL_HISTORY_ARGS = {"after_contact_sequence", "minimum_contact_s", "requires_prior_lift_m", "prior_lift_hold_s",
                         "sequence", "min_presses"}
HISTORY_ARGS = {"actor", "arm", "after_contact_sequence", "minimum_contact_s", "requires_prior_lift_m",
                "prior_lift_hold_s", "sequence", "min_presses"}  # a container thinner than this is a floor/tray: its footprint + RSS's 0.15 m region window
ROT_TOL_RAD = math.radians(5.0)
MAX_POINTS = 400
EXPORT_DIR_CANDIDATES = [os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export"),
                         str(Path(__file__).resolve().parent)]
RSS_PYTHON = os.path.expanduser("~/rss/robosimstudio/.venv/bin/python")


# ----------------------------------------------------------------------------------------------- small math
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qconj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def _min_dist_to_tris(x, A, B, C):
    """Unsigned distance from point x to the nearest of triangles (A[i], B[i], C[i]) (Ericson's closest point)."""
    ab, ac, ap = B - A, C - A, x - A
    d1, d2 = np.einsum("ij,ij->i", ab, ap), np.einsum("ij,ij->i", ac, ap)
    bp = x - B
    d3, d4 = np.einsum("ij,ij->i", ab, bp), np.einsum("ij,ij->i", ac, bp)
    cp = x - C
    d5, d6 = np.einsum("ij,ij->i", ab, cp), np.einsum("ij,ij->i", ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]  # interior projection
    # regions (vertex / edge) fall back to the exact closest point on the boundary
    def seg(P0, P1):
        d = P1 - P0
        t = np.clip(np.einsum("ij,ij->i", x - P0, d) / np.maximum(np.einsum("ij,ij->i", d, d), 1e-30), 0, 1)
        return P0 + d * t[:, None]
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    E = np.stack([seg(A, B), seg(B, C), seg(C, A)])  # (3, n, 3)
    de = np.linalg.norm(E - x, axis=2).min(axis=0)
    di = np.linalg.norm(Q - x, axis=1)
    return float(np.where(inside, np.minimum(di, de), de).min())


def film_support(full, film, bag_normal):
    """Does the bag's film hold item points `full` up? (film agent's rule, 2026-11-12: 019fdcba's badge went through
    the film and lay on the table beside it.) Along the bag normal: some film point under the item's shrunk
    footprint at or below the item's lowest point (+FILM_SUPPORT_TOL_M). Fallback (Release M, c06c7816), only when
    that fails: the BOTTOM film under the footprint (its points below the item's centre) is near-planar (rms <=
    FILM_PLANE_RMS_M), and along THAT plane's own normal the film's lowest point is at or below the item's lowest
    point (+tol) AND within FILM_CONTACT_GAP_M of it (in contact -- the fallback is never looser than resting on
    the film). Returns (supported, detail)."""
    det = {}
    nrm = np.asarray(bag_normal, float) / (np.linalg.norm(bag_normal) or 1.0)
    if nrm[2] < 0:
        nrm = -nrm  # "under" is against gravity's side of the film plane
    e1 = np.cross(nrm, [1.0, 0, 0] if abs(nrm[0]) < 0.9 else [0, 1.0, 0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    B = np.stack([e1, e2, nrm], axis=1)  # world -> (u, v, along normal)
    fl, it = np.asarray(film, float) @ B, np.asarray(full, float) @ B
    cc = 0.5 * (it.min(axis=0) + it.max(axis=0))
    half = np.maximum(0.5 * FILM_FOOTPRINT_SHRINK * (it.max(axis=0) - it.min(axis=0)), FILM_FOOTPRINT_MIN_HALF_M)
    under = fl[(np.abs(fl[:, 0] - cc[0]) <= half[0]) & (np.abs(fl[:, 1] - cc[1]) <= half[1])]
    bottom = float(it[:, 2].min())
    lowest = float(under[:, 2].min()) if len(under) else None
    supported = lowest is not None and lowest <= bottom + FILM_SUPPORT_TOL_M
    below = under[under[:, 2] < cc[2]]  # the BOTTOM film's points under it (not the top film over it)
    if not supported and len(below) >= 8:
        U = below @ B.T  # back to world (B is orthonormal)
        _, sv, vt = np.linalg.svd(U - U.mean(axis=0), full_matrices=False)
        n2 = vt[2] if vt[2][2] >= 0 else -vt[2]
        rms = float(sv[2] / max(np.sqrt(len(U)), 1))
        det["film_plane_rms_m"] = round(rms, 5)
        if rms <= FILM_PLANE_RMS_M:
            b2, f2 = float((np.asarray(full, float) @ n2).min()), float((U @ n2).min())
            det["film_support_plane"] = {"normal": [round(float(v), 3) for v in n2], "item_bottom": round(b2, 5),
                                         "film_under_min": round(f2, 5)}
            if f2 <= b2 + FILM_SUPPORT_TOL_M and b2 - f2 <= FILM_CONTACT_GAP_M:
                supported = True
                det["film_support_plane"]["supported"] = True
    det.update(support_frame="bag_normal", film_points_under=int(len(under)), item_bottom=round(bottom, 5),
               film_under_min=round(lowest, 5) if lowest is not None else None, film_supports_item=supported)
    return supported, det


def mat_to_q(M):
    """xyzw quaternion of a proper rotation matrix."""
    M = np.asarray(M, float)
    w = math.sqrt(max(1e-12, 1.0 + M[0, 0] + M[1, 1] + M[2, 2])) / 2.0
    x = (M[2, 1] - M[1, 2]) / (4 * w)
    y = (M[0, 2] - M[2, 0]) / (4 * w)
    z = (M[1, 0] - M[0, 1]) / (4 * w)
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


POINT_ARGS = {"point", "point_a", "point_b", "a_points", "b_points", "a_offset", "b_offset", "local_axis",
              "surface_offset_a", "surface_offset_b"}  # surface_offset_*: refused by distance with its own message
POINTISH_ARG = re.compile(r"(^|_)(pt|pts|point|points|offset|offsets|local|landmark|anchor)(_|$)|point|offset|landmark")


def qmat(q):
    x, y, z, w = np.asarray(q, float) / (np.linalg.norm(q) or 1.0)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def qangle(q0, q1):
    d = min(1.0, abs(float(np.dot(np.asarray(q0, float) / np.linalg.norm(q0), np.asarray(q1, float) / np.linalg.norm(q1)))))
    return 2.0 * math.acos(d)


def pose_inv(p, q):
    qi = qconj(q)
    return -qmat(qi) @ np.asarray(p, float), qi


def pose_mul(a, b):
    (pa, qa), (pb, qb) = a, b
    return np.asarray(pa, float) + qmat(qa) @ np.asarray(pb, float), qmul(qa, qb)


def gf_to_np(m):
    """A Gf.Matrix4d (row-vector convention) as a 4x4 column-vector numpy matrix."""
    return np.array([[m[i][j] for j in range(4)] for i in range(4)], float).T


def rope_patch(stage, d):
    """A join / snap / plug holding a ROD's patch (exporter _soft_join, params.soft.kind == "rope"): the held
    centerline nodes in the patch capsule's frame and their anchors in the rigid body's frame.

    -> {"capsule", "rigid", "local" (n,3), "anchors" (n,3), "nodes" [global node indices]} or None.
    The rod's centerline nodes are the end points of the capsule's ``element_###`` visual capsules (one per
    centerline element, global numbering, node k..k+1 for element k). params.soft gives only how many nodes are held
    (``nodes``) and their mated places (``anchors_in_body_m``, in pin order = ascending node index): the held window
    is the run of that many consecutive nodes on the capsule whose spacing matches the anchors' (a cord end: its
    last / first element; b1c4600e's two cord plugs, tri1 2026-11-14)."""
    from pxr import UsdGeom

    s = (d.get("params") or {}).get("soft") or {}
    if s.get("kind") != "rope" or not s.get("capsule") or not s.get("anchors_in_body_m"):
        return None
    A = np.asarray(s["anchors_in_body_m"], float).reshape(-1, 3)
    cap = stage.GetPrimAtPath(s["capsule"])
    if not cap or len(A) < 2 or s.get("anchors_truncated"):
        return None
    els = []
    for c in cap.GetChildren():
        nm = c.GetName()
        if nm.startswith("element_") and nm[8:].isdigit() and c.IsA(UsdGeom.Capsule):
            M = gf_to_np(UsdGeom.Xformable(c).GetLocalTransformation())
            h = float(UsdGeom.Capsule(c).GetHeightAttr().Get() or 0.0) / 2
            ax = {"X": 0, "Y": 1, "Z": 2}[str(UsdGeom.Capsule(c).GetAxisAttr().Get() or "Z")]
            o, z = M[:3, 3], M[:3, ax]  # gf_to_np: column-vector matrix (translation in column 3)
            els.append((int(nm[8:]), o - z * h, o + z * h))
    els.sort(key=lambda e: e[0])
    if not els or any(b[0] != a[0] + 1 for a, b in zip(els, els[1:])):
        return None
    # node chain in element order: each element's end that meets the next element is its node k+1
    if len(els) == 1:
        nodes = [els[0][1], els[0][2]]
    else:
        nodes = []
        for i, (_, e0, e1) in enumerate(els):
            nxt = els[i + 1] if i + 1 < len(els) else None
            prv = els[i - 1] if i else None
            if nxt is not None:
                far = min(np.linalg.norm(e1 - nxt[1]), np.linalg.norm(e1 - nxt[2])) < min(np.linalg.norm(e0 - nxt[1]), np.linalg.norm(e0 - nxt[2]))
            else:
                far = min(np.linalg.norm(e0 - prv[1]), np.linalg.norm(e0 - prv[2])) < min(np.linalg.norm(e1 - prv[1]), np.linalg.norm(e1 - prv[2]))
            a_, b_ = (e0, e1) if far else (e1, e0)
            if i == 0:
                nodes.append(a_)
            nodes.append(b_)
    nodes = np.asarray(nodes, float)
    n = len(A)
    if len(nodes) < n:
        return None
    dA = np.linalg.norm(A[:, None] - A[None], axis=2)
    best = min(range(len(nodes) - n + 1),
               key=lambda k: float(np.abs(np.linalg.norm(nodes[k:k + n, None] - nodes[None, k:k + n], axis=2) - dA).sum()))
    a_path, b_path = (d.get("bodies") or [None, None])[:2]
    rigid = b_path if s.get("side") == "a" else a_path
    return {"capsule": s["capsule"], "rigid": rigid, "local": nodes[best:best + n], "anchors": A,
            "nodes": [els[0][0] + best + i for i in range(n)], "joint": s.get("joint")}


def patch_fit(Xb, A):
    """(centre error m, best-fit turn rad) of held nodes Xb against their anchors A (both in the rigid body's frame).
    Two nodes: the turn is the angle between the two node-to-node directions (a turn about that line is
    unobservable); three or more: the Kabsch rotation's angle."""
    ce = float(np.linalg.norm(Xb.mean(axis=0) - A.mean(axis=0)))
    if len(A) == 2:
        u, v = A[1] - A[0], Xb[1] - Xb[0]
        c = float(u @ v) / ((np.linalg.norm(u) * np.linalg.norm(v)) or 1.0)
        return ce, math.acos(max(-1.0, min(1.0, c)))
    H = (A - A.mean(axis=0)).T @ (Xb - Xb.mean(axis=0))
    U, _, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return ce, math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))


def subsample(pts, n=MAX_POINTS):
    pts = np.asarray(pts, float).reshape(-1, 3)
    if len(pts) <= n:
        return pts
    return pts[np.linspace(0, len(pts) - 1, n).astype(int)]


OPS = {">=": lambda x, y: x >= y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y, "<": lambda x, y: x < y,
       "==": lambda x, y: x == y, "!=": lambda x, y: x != y}



def _band_encircles(P, root, d, length):
    """robosimstudio_materials.rod.band ``loop_winding`` + ``encircles`` (port, closed loop): (signed turns of the
    loop P round the axis line root + s*d, whether |turns| >= 0.5 and at least half a turn is made between root and
    root + length*d, each segment placed by its mid height along the axis)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    rel = np.asarray(P, float) - np.asarray(root, float)
    ang = np.arctan2(rel @ v, rel @ u)
    delta = np.diff(np.concatenate([ang, ang[:1]]))
    sub = np.arctan2(np.sin(delta), np.cos(delta))
    turns = float(sub.sum() / (2 * math.pi))
    if abs(turns) < 0.5:
        return turns, False
    along = rel @ d
    middle = 0.5 * (along + np.roll(along, -1))
    on = (middle >= 0.0) & (middle <= float(length))
    return turns, bool(abs(float(sub[on].sum())) >= math.pi)

def compare(value, op, target):
    if value is None:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return False
    try:
        return bool(OPS[op](value, target))
    except Exception:  # noqa: BLE001
        return None


class _HistoryDeferred(Exception):
    """A history mode Level 1 cannot evaluate from a goal state (ever_held, ...): deferred to Level 2."""


class Unmeasurable(Exception):
    pass


# ----------------------------------------------------------------------------------------------- twin info
def _scene_sha(twin_dir: Path) -> str:
    import hashlib

    return hashlib.sha1((Path(twin_dir) / "scene.py").read_bytes()).hexdigest()


def _twin_asset(asset, twin) -> Path | None:
    """A twin_info asset path as a file HERE, else None. Cached twin_info.json files carry the ABSOLUTE paths of the
    host / folder that wrote them (cavity_7ea35b0d: l4i's regress/cases/...): a path that does not exist is looked up
    in THIS twin -- its part after twins/<name>/, else assets/<basename> (as twin_info._remap_foreign_assets).
    twin None (no Scene, e.g. unit tests calling the method unbound): the path as written only."""
    c = Path(str(asset)).expanduser()
    if c.exists():
        return c
    if twin is None:
        return None
    alts = [] if c.is_absolute() else [Path(twin) / c]
    if "twins" in c.parts:
        i = len(c.parts) - 1 - c.parts[::-1].index("twins")
        if i + 2 < len(c.parts):
            alts.append(Path(twin).joinpath(*c.parts[i + 2:]))
    alts.append(Path(twin) / "assets" / c.name)
    return next((a for a in alts if a.exists()), None)


TWIN_INFO_VERSION = 6
# the first build gets 600 s (2026-11-13: 240 s left single-pass Level 1 runs -- film replays, fixer verifies, fresh
# feeder runs -- with a skipped map on loaded VMs); a cached timeout is retried once at 900 s
POSE_MAP_TIMEOUT_S = int(os.environ.get("DOAB_POSE_MAP_TIMEOUT_S", "2400"))  # 600 until Release N: 1800 s re-score
# 2026-11-13 built 67 of 76 timed-out maps within 1800 s, three more in 1867-3266 s
POSE_MAP_RETRY_TIMEOUT_S = int(os.environ.get("DOAB_POSE_MAP_RETRY_TIMEOUT_S", "900"))  # one retry of a timed-out map


def load_twin_info(twin_dir: Path, cache: Path | None = None, bundle: Path | None = None) -> dict:
    info = _load_twin_info(twin_dir, cache, bundle)
    # twin-side overrides (twin_info_overrides.json {"bodies": {name: {field: value}}}): declarations a spec cannot
    # carry, e.g. a soft open phone case's cavity (7ea35b0d, user decision 2026-11-13); merged over every load
    ov = Path(twin_dir) / "twin_info_overrides.json"
    if ov.exists():
        try:
            o = json.loads(ov.read_text())
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"twin_info_overrides.json unreadable: {exc}")
        for name, fields in (o.get("bodies") or {}).items():
            info.setdefault("bodies", {}).setdefault(name, {}).update(fields)
        info["overrides"] = sorted((o.get("bodies") or {}).keys())
    return info


def _reap_group_on_exit(proc):
    """While the pose-map build (its own process group) runs: a SIGTERM / SIGHUP / SIGINT to THIS process (a job
    timeout, a killed caller) or an interpreter exit first SIGKILLs the build's group, then proceeds as it would have
    (2026-11-14, 019fe12e: a 25-min caller timeout left the build running for its full limit). Returns restore()."""
    import atexit
    import signal

    def reap():
        try:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
        except Exception:  # noqa: BLE001
            pass

    old = {}

    def handler(signum, frame):
        reap()
        prev = old.get(signum)
        if callable(prev):
            prev(signum, frame)
        elif prev == signal.SIG_IGN:
            return
        else:
            signal.signal(signum, signal.SIG_DFL)
            os.kill(os.getpid(), signum)

    for sg in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        try:
            old[sg] = signal.signal(sg, handler)
        except (ValueError, OSError):  # not the main thread (a warm worker thread): atexit only
            pass
    atexit.register(reap)

    def restore():
        for sg, h in old.items():
            try:
                signal.signal(sg, h)
            except (ValueError, OSError):
                pass
        try:
            atexit.unregister(reap)
        except Exception:  # noqa: BLE001
            pass
    return restore


def _twin_info_env():
    return {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "CARB", "EXP_PATH", "ISAAC", "LD_PRELOAD"))}


def _top_up_layer_axes(info: dict, twin_dir: Path, cache_file: Path) -> None:
    """A cache written before Release O has no bag layer axes: add them from twin_info's pass 1 (seconds, no build)
    and write the cache back -- the pose map is kept (no version bump, so no rebuild). A failure is recorded as
    layer_axes_errors["*"], which refuses every bag pocket test of the twin rather than assume +z."""
    import tempfile

    tool = Path(__file__).resolve().parent / "twin_info.py"
    fd, tmp = tempfile.mkstemp(suffix=".layer_axes.json")
    os.close(fd)
    try:
        r = subprocess.run([RSS_PYTHON, str(tool), str(twin_dir), tmp], capture_output=True, text=True,
                           env=_twin_info_env(), timeout=300, cwd=str(twin_dir))
        new = json.loads(Path(tmp).read_text()) if r.returncode == 0 else {}
        if "layer_axes" not in new:
            raise RuntimeError(f"twin_info.py pass 1 gave no layer_axes (rc {r.returncode}): {r.stderr[-300:]}")
        info["layer_axes"], info["layer_axes_errors"] = new["layer_axes"], new.get("layer_axes_errors") or {}
        info["layer_axes_detail"] = new.get("layer_axes_detail") or {}
    except Exception as exc:  # noqa: BLE001
        info["layer_axes"], info["layer_axes_errors"] = {}, {"*": f"layer-axis top-up failed: {exc}"[:400]}
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    try:
        t2 = Path(str(cache_file) + f".{os.getpid()}.la.tmp")
        t2.write_text(json.dumps(info, indent=1))
        os.replace(t2, cache_file)
    except Exception:  # noqa: BLE001
        pass


def _load_twin_info(twin_dir: Path, cache: Path | None = None, bundle: Path | None = None) -> dict:
    """The twin's regions / cavities / aliases (twin_info.py under RoboSimStudio's venv), cached PER TWIN.

    The cache is ``<twin>/twin_info.json`` (else /tmp/doab_twin_info/<sha>.json when the twin is read-only) and is
    used only when its ``scene_py_sha1`` matches this twin's scene.py -- never a file from a parent folder (twins
    under one ``twins/`` folder used to share, and so mix up, one twin_info.json).
    """
    twin_dir = Path(twin_dir).resolve()
    sha = _scene_sha(twin_dir)
    if bundle is not None:
        import hashlib

        sha = hashlib.sha1((sha + hashlib.sha1((Path(bundle) / "manifest.json").read_bytes()).hexdigest()).encode()).hexdigest()
    cands = [Path(cache)] if cache else [twin_dir / "twin_info.json", Path("/tmp/doab_twin_info") / f"{sha}.json"]
    retry_pm = False
    for p in cands:
        try:
            if p.exists():
                info = json.loads(p.read_text())
                if info.get("key_sha1") == sha and info.get("version") == TWIN_INFO_VERSION:
                    # a pose map that timed out (a loaded VM) is retried ONCE with a longer limit, not trusted forever
                    # (2026-11-13: ~60 twins' caches had none; names fell back and collapsed: GX011109's blue_latch
                    # read as the carton)
                    if bundle is not None and info.get("pose_map_error") and not info.get("pose_map_retried") \
                            and " over " in str(info.get("pose_map_error")):
                        retry_pm = True
                        break
                    if "layer_axes" not in info:
                        _top_up_layer_axes(info, twin_dir, p)
                    return info
        except Exception:  # noqa: BLE001
            pass
    out = cands[0]
    if not cache and not os.access(twin_dir, os.W_OK):
        out = cands[1]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + f".{os.getpid()}.tmp")
    tool = Path(__file__).resolve().parent / "twin_info.py"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "CARB", "EXP_PATH", "ISAAC", "LD_PRELOAD"))}
    # pass 1 (seconds): regions, cavities, surface frame, aliases -- no build
    r = subprocess.run([RSS_PYTHON, str(tool), str(twin_dir), str(tmp)], capture_output=True, text=True, env=env,
                       timeout=300, cwd=str(twin_dir))
    if r.returncode != 0 or not tmp.exists():
        raise RuntimeError(f"twin_info.py failed: {r.stderr[-2000:]}")
    info = json.loads(tmp.read_text())
    if bundle:
        # pass 2 (builds the scene): the pose-matched name map, time-limited -- some scenes build for many minutes
        tmp2 = out.with_name(out.name + f".{os.getpid()}.pm.tmp")
        log = out.with_name(out.name + f".{os.getpid()}.pm.log")
        # its own process group, output to a file: on timeout the whole group is killed (a build's worker processes
        # keep inherited pipes open, so subprocess.run(timeout=) waited on them forever -- 8435c)
        limit = POSE_MAP_RETRY_TIMEOUT_S if retry_pm else POSE_MAP_TIMEOUT_S
        import time as _time

        t_build = _time.time()
        with open(log, "w") as fh:
            proc = subprocess.Popen([RSS_PYTHON, str(tool), str(twin_dir), str(tmp2), str(Path(bundle).resolve())],
                                    stdout=fh, stderr=subprocess.STDOUT, cwd=str(twin_dir),
                                    env={**env, "DOAB_TWIN_INFO_ALARM_S": str(limit + 20)},
                                    start_new_session=True)
            restore = _reap_group_on_exit(proc)  # the build is its own group: a killed caller must not orphan it (019fe12e)
            try:
                rc = proc.wait(timeout=limit)
                if rc == 0 and tmp2.exists():
                    info = json.loads(tmp2.read_text())
                else:
                    info["pose_map_error"] = f"twin_info.py (pose map) failed: {log.read_text()[-800:]}"
            except subprocess.TimeoutExpired:
                import signal

                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except Exception:  # noqa: BLE001
                    proc.kill()
                proc.wait(timeout=30)
                info["pose_map_error"] = (f"pose map: scene build over {limit} s, skipped "
                                          "(exact / _N / alias / family names only)")
        restore()
        info["pose_map_build_s"] = round(_time.time() - t_build, 1)  # per scene (Release N): long builds visible
        info["pose_map_limit_s"] = limit
        if info.get("pose_map_error") and log.exists():
            # keep the failed build's full log next to the cache (EM1-1444: only its last 800 chars, Mochi warnings,
            # survived -- the cause was lost)
            try:
                os.replace(log, out.with_name(out.name + ".pm_fail.log"))
            except Exception:  # noqa: BLE001
                pass
        for f in (tmp2, log):
            if f.exists():
                f.unlink()
        if retry_pm:
            info["pose_map_retried"] = True
    info["key_sha1"] = sha
    tmp.write_text(json.dumps(info, indent=1))
    os.replace(tmp, out)
    return info


def eval_package(bundle: Path, task_file: Path, info_file: Path):
    """An Isaac-native eval package (no RoboSimStudio twin): (manifest, checks, twin_info) for Scene / level1.

    task_rss.json: our check format, objects named by prim path, regions {frame: <prim path>, xy_ranges, z_range}
    (RSS region_bounds convention). doab_info.json: stage file and objects {name: {body_prim, asset_root}}, which
    become the name map. Physics at 120 Hz (the eval pipeline's step); work surface = world (heights are world z).
    """
    task = json.loads(Path(task_file).read_text())
    info_in = json.loads(Path(info_file).read_text())
    stage = str(info_in.get("stage_file") or "scene.usda").split()[0]
    manifest = {"stage": stage, "physics_hz": 120, "mechanisms": [], "articulations": [], "joints": {},
                "body_poses_xyz_xyzw": {}, "cameras": [c for c in info_in.get("cameras") or [] if isinstance(c, str)]}
    pm = {n: [o["body_prim"]] for n, o in (info_in.get("objects") or {}).items() if o.get("body_prim")}
    info = {"cell": "", "surface_frame": [0, 0, 0, 0, 0, 0, 1], "regions": {}, "bodies": {}, "mechanisms": {},
            "robot": None, "pose_map": pm, "aliases": {}, "eval_package": True}
    return manifest, (task.get("success") or {}).get("checks") or [], info


# ----------------------------------------------------------------------------------------------- the scene
def _step_out_of_union(x, convex, dirs, limit):
    """x moved out of the union of convex pieces [(A, b, p, q)] (A x + b <= 0 local) along the direction that leaves it
    soonest, if that takes <= limit; else x unchanged. Directions: the outward normals of the faces of the pieces x is
    in, and dirs (world unit vectors)."""
    def inside(y):
        return [(A, b, p, q) for A, b, p, q in convex if np.max(A @ ((y - p) @ qmat(q)) + b) <= 0]
    cont = inside(x)
    if not cont:
        return x
    cand = [np.asarray(d, float) for d in dirs]
    for A, b, p, q in cont:
        cand.extend(qmat(q) @ A[k] for k in range(len(b)))
    best = None
    for d in cand:
        t, y = 0.0, x
        for _ in range(16):
            here = inside(y)
            if not here:
                break
            ex = []
            for A, b, p, q in here:  # exit distance of y along d from this piece
                Q = qmat(q)
                o, dl = (y - p) @ Q, d @ Q
                num, den = -(A @ o + b), A @ dl
                pos = den > 1e-12
                ex.append(float(np.min(num[pos] / den[pos])) if pos.any() else np.inf)
            t += max(ex) + 1e-5
            if not np.isfinite(t) or t > limit:
                break
            y = x + t * d
        else:
            continue
        if not inside(y) and t <= limit and (best is None or t < best[0]):
            best = (t, y)
    return x if best is None else best[1]


class Scene:
    def __init__(self, bundle_dir, twin_dir, stage, twin_info: dict | None = None, physx=None, manifest=None):
        from pxr import Usd, UsdGeom, UsdPhysics

        self.bundle, self.twin = Path(bundle_dir), Path(twin_dir or bundle_dir)
        self.stage = stage
        self.manifest = manifest if manifest is not None else json.loads((self.bundle / "manifest.json").read_text())
        self.info = twin_info if twin_info is not None else load_twin_info(self.twin, bundle=self.bundle)
        if physx is None:
            try:
                from omni.physx import get_physx_interface
                physx = get_physx_interface()
            except Exception:  # noqa: BLE001
                physx = None
        self.physx = physx
        self.t = 0.0
        self.prev, self.last = None, None  # (t, {name: origin}) samples for speed
        self.broken_joints: set[str] = set()
        # name index: shallowest prim per name, /root/Objects and /root/Static first
        self.index: dict[str, str] = {}
        rank = {}
        self.rigid: set[str] = set()
        self.deformables: dict[str, str] = {}  # body prim -> points prim
        self.granular: set[str] = set()  # particle / granular point bodies (MPM)
        self._open_rim: dict = {}  # open-top containers measured with the rim window: their rim z
        self.colliders: list[str] = []
        for p in stage.Traverse():
            path = str(p.GetPath())
            depth = path.count("/") - (0 if path.startswith(("/root/Objects/", "/root/Static/")) else 0.5)
            name = p.GetName()
            if name not in self.index or depth < rank[name]:
                self.index[name], rank[name] = path, depth
            if p.HasAPI(UsdPhysics.RigidBodyAPI):
                self.rigid.add(path)
            if p.HasAPI(UsdPhysics.CollisionAPI):
                self.colliders.append(path)
            if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas():
                if p.GetAttribute("points"):
                    self.deformables[path] = path
                else:
                    kids = [c for c in p.GetChildren() if any(a in c.GetAppliedSchemas() for a in (
                        "OmniPhysicsSurfaceDeformableSimAPI", "OmniPhysicsVolumeDeformableSimAPI"))]
                    self.deformables[path] = str((kids[:1] or [p])[0].GetPath())
            elif p.GetTypeName() == "Points" and p.GetAttribute("points") and any(
                    a == "PhysicsDeformableBodyAPI" or a.startswith("Newton") for a in p.GetAppliedSchemas()):
                # a particle / granular body (GX011574's metal_pins: Newton MPM points): its points are its state
                self.deformables[path] = path
                self.granular.add(path)
        self.robot = self.info.get("robot")
        self.mech = {d["name"]: d for d in (self.manifest.get("mechanisms") or [])}
        self.surface = np.asarray((self.info.get("surface_frame") or [0, 0, 0])[:3], float)
        self._local_pts: dict[str, list] = {}
        self._parts: dict[str, list] = {}
        self._kind: dict[str, str] = {}
        self._units = None
        self._cur_value = None
        self.all_paths = [str(p.GetPath()) for p in stage.Traverse()]
        self._devices = None
        self.deform_ref = {}
        self.deform_ref_pose = {}
        for pts_prim in self.deformables.values():
            try:
                self.deform_ref_pose[pts_prim] = self.usd_pose(pts_prim)  # its START frame (cavity of a soft body)
                self.deform_ref[pts_prim] = self.deform_points(pts_prim)
            except Exception:  # noqa: BLE001
                pass
        self._bbcache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])

    # -------------------------------------------------------------------------------- poses / points
    def usd_pose(self, path):
        from pxr import UsdGeom

        prim = self.stage.GetPrimAtPath(path) if path and path != "/" else None
        if not prim:
            return np.zeros(3), np.array([0.0, 0.0, 0.0, 1.0])
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.RemoveScaleShear().ExtractRotationQuat()
        return np.array([float(v) for v in t]), np.array([*map(float, q.GetImaginary()), float(q.GetReal())])

    def pose(self, path):
        """World (p, q xyzw): PhysX for a simulated rigid body / link, the USD xform otherwise."""
        if self.physx is not None and path in self.rigid:
            got = self.physx.get_rigidbody_transformation(path)
            if got and got.get("ret_val"):
                return np.array(got["position"], float), np.array(got["rotation"], float)
        return self.usd_pose(path)

    def parts_of(self, name: str) -> list:
        """Every prim that makes up a named thing, first = its frame.

        The prim named exactly so; else its asset's own body names (twin_info aliases); else the prims a flattened
        static compound became (``<name>_0 .. <name>_N``, numeric order); else manifest objects /
        body_poses_xyz_xyzw paths ending in the name. Several parts are treated as one object.
        """
        if not isinstance(name, str):
            raise Unmeasurable(f"name {name!r} is not a string")
        if name in self._parts:
            return self._parts[name]
        out = []
        if self.robot and name == self.robot:
            out = ["/root/Robots"]
        elif name.startswith("/"):
            out = [name] if self.stage.GetPrimAtPath(name) else []
        elif name in self.index and not self._claimed_by_other(name):
            out = [self.index[name]]
        if not out:
            # the scene name -> exported prims map, matched by start pose (twin_info.py pose_map)
            out = [p for p in (self.info.get("pose_map") or {}).get(name) or [] if self.stage.GetPrimAtPath(p)]
            fam = self._edge_family(name) if out else []
            if fam and all(_re_mod.search(r"edge_body_\d+$", p) for p in out):
                # a chain / rope the exporter wrote as <name>_edge_body_<i>: its links BY NAME, all of them. The pose
                # map (twin rebuilt + 100-step GPU settle, nearest start pose within 2 mm, duplicates dropped) gives a
                # run-dependent subset of tightly packed links (fxscene4 2026-11-18, raw_81aae chain_04: 16/14/13/16 of 19)
                out = fam
                self._kind[name] = "family"
            elif out:
                self._kind[name] = "pose_map"
                out = self._articulation_tie(name, out)
        if not out:
            # a static usd asset flattened into /root/Static: each child base name's prim (or _N variant) nearest the
            # spec's pose (2dc16d71's white_bin)
            spec = (self.info.get("bodies") or {}).get(name) or {}
            kids = spec.get("static_children") or []
            if kids and spec.get("pose"):
                import re

                want = self.surface + np.asarray(spec["pose"][:3], float)
                for k in kids:
                    pat = re.compile(r"^" + re.escape(k) + r"(_\d+)?$")
                    cands = [p for p in self.all_paths if p.startswith("/root/Static/") and p.count("/") == 3
                             and pat.match(p.rsplit("/", 1)[-1])]
                    if cands:
                        out.append(min(cands, key=lambda p: float(np.linalg.norm(self.usd_pose(p)[0] - want))))
                if out:
                    self._kind[name] = "static_children_by_place"
        if not out and not (self.info.get("pose_map") or {}) and (self.manifest.get("articulations") or []):
            # no pose map (the rebuild failed or timed out): an articulated thing is the exported articulation root
            # whose start pose is nearest its scene.py at= (work-surface frame), within 5 cm and unambiguous
            spec = (self.info.get("bodies") or {}).get(name) or {}
            if spec.get("pose") and not spec.get("static"):  # any spec kind (ArticulatedSpec, a twin's CaseSpec...)
                want = self.surface + np.asarray(spec["pose"][:3], float)
                start = self.manifest.get("body_poses_xyz_xyzw") or {}

                def _d(r):  # its first link's START pose (manifest: a goal may have moved it), or the root's xform
                    link = self._body_of_path(r)
                    cands = [np.asarray(start[link][:3], float)] if link in start else []
                    cands += [self.usd_pose(r)[0]] + ([self.usd_pose(link)[0]] if link and link not in start else [])
                    return min(float(np.linalg.norm(c - want)) for c in cands)

                ds = sorted((_d(r), r) for r in self.manifest["articulations"] if not r.rsplit("/", 1)[-1].endswith("_arm"))
                if ds and ds[0][0] <= 0.05 and (len(ds) == 1 or ds[1][0] > ds[0][0] + 0.02):
                    out = [ds[0][1]]
                    self._kind[name] = "articulation_by_at"
        if not out and not (self.info.get("pose_map") or {}):
            hit = self._articulation_order_map().get(name)
            if hit:
                out = [hit]
                self._kind[name] = "articulation_by_order"
        if not out and "/" in name and not name.startswith("/"):
            # "object/part" (f727486c's region frame 'printer/tray1'): the part's prim under the object's prims
            obj, part = name.split("/", 1)
            try:
                roots = self.parts_of(obj)
                cands = [p for p in self.all_paths if p.rsplit("/", 1)[-1] == part.rsplit("/", 1)[-1]
                         and any(p.startswith(r + "/") or p == r for r in roots)]
                if not cands:  # an articulated asset's root is often /root/Robots/<Asset>: search its siblings' trees
                    base = os.path.commonpath(roots)
                    cands = [p for p in self.all_paths if p.rsplit("/", 1)[-1] == part.rsplit("/", 1)[-1]
                             and p.startswith(base.rsplit("/", 1)[0] + "/")]
                if len(cands) >= 1:
                    out = [sorted(cands, key=lambda p: p.count("/"))[0]]
                    self._kind[name] = "object/part"
            except Unmeasurable:
                pass
        if not out:
            out = [self.index[a] for a in (self.info.get("aliases") or {}).get(name) or [] if a in self.index]
            # an articulated asset's links (base, lid) sit under one exported root (/root/Robots/<Asset>): use it
            roots = [r for r in (self.manifest.get("articulations") or []) if out and all(p.startswith(r + "/") for p in out)]
            if roots:
                out = [roots[0]]
            elif out:
                self._kind[name] = "alias"
        if not out:
            import re

            pat = re.compile(r"^" + re.escape(name) + r"_(\d+)$")
            hits = [(int(m.group(1)), p) for p in self.all_paths for m in [pat.match(p.rsplit("/", 1)[-1])] if m]
            # only the shallowest level that has them (a compound's own parts, not a namesake's children)
            if hits:
                depth = min(p.count("/") for _, p in hits)
                out = [p for _, p in sorted(h for h in hits if h[1].count("/") == depth)]
        if not out:
            keys = list((self.manifest.get("body_poses_xyz_xyzw") or {}).keys())
            out = [k for k in keys if k.rsplit("/", 1)[-1] == name and self.stage.GetPrimAtPath(k)]
        if not out:
            # a thing made of links joined by mechanisms named <name>_link_XX (019fe473's finished_strip exported as
            # /root/Objects/segment_00..08): the union of those mechanisms' bodies, in order
            pre = name + "_"
            bodies = []
            for mname in sorted(self.mech):
                if mname.startswith(pre):
                    for b in self.mech[mname].get("bodies") or []:
                        if b and b != "/root" and b not in bodies and self.stage.GetPrimAtPath(b):
                            bodies.append(b)
            if len(bodies) > 1:
                out = bodies
                self._kind[name] = "family"
        if not out:
            # a family of loose links (a rope / chain exported as <name>_edge_body_<i>): every prim at the shallowest
            # level whose name is <name>_<more>, excluding names that are another known thing's own family
            pre = name + "_"
            others = [n for n in ((self.info.get("bodies") or {}).keys()) if n != name and n.startswith(pre)]
            hits = [p for p in self.all_paths if p.rsplit("/", 1)[-1].startswith(pre)
                    and not any(p.rsplit("/", 1)[-1] == o or p.rsplit("/", 1)[-1].startswith(o + "_") for o in others)]
            if hits:
                depth = min(p.count("/") for p in hits)
                import re

                def _nat(p):
                    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p)]

                out = sorted((p for p in hits if p.count("/") == depth), key=_nat)
                self._kind[name] = "family"
        if not out:
            raise Unmeasurable(f"no prim named {name!r} in the stage (nor {name}_N parts, aliases or manifest paths)")
        self._parts[name] = out
        return out

    def _edge_family(self, name):
        """Prims named exactly <name>_edge_body_<i> (the exporter's loose-link family), shallowest level, natural order."""
        pat = re.compile(r"^" + re.escape(name) + r"_edge_body_(\d+)$")
        hits = [(int(m.group(1)), p) for p in self.all_paths for m in [pat.match(p.rsplit("/", 1)[-1])] if m]
        if not hits:
            return []
        depth = min(p.count("/") for _, p in hits)
        return [p for _, p in sorted(h for h in hits if h[1].count("/") == depth)]

    @staticmethod
    def _distance_refuse(args, keys, where):
        """distance keys a path does not read: refused, never ignored (psbug 2026-11-20)."""
        bad = [k for k in keys if args.get(k) is not None and not (k == "reduction" and args[k] == "centroid_distance")]
        if bad:
            raise Unmeasurable(f"distance args {bad} are not read {where}")

    @staticmethod
    def _axes_norm(vec, args):
        """|vec| over args["axes"] ("xy", ["x","y"], ...) as the origin path reads it; (value, axes or "")."""
        axes = args.get("axes")
        if isinstance(axes, (list, tuple)):
            axes = "".join(str(c) for c in axes)
        if axes in (None, ""):
            return float(np.linalg.norm(vec)), ""
        if not (isinstance(axes, str) and set(axes) <= set("xyz")):
            raise Unmeasurable(f"distance axes {args.get('axes')!r} not understood")
        return float(np.linalg.norm(np.asarray(vec, float)[["xyz".index(c) for c in axes]])), axes

    def _particle_set(self, obj, args, keys):
        """Vertex indices of a deformable's named set from manifest particle_sets, or None if none of keys is given."""
        for k in keys:
            if k in args:
                got = ((self.manifest.get("particle_sets") or {}).get(obj) or {}).get(args[k]) if isinstance(obj, str) else None
                if not got:
                    raise Unmeasurable(f"named particle set {k}={args[k]!r} of {obj!r} is not in the bundle's manifest "
                                       "particle_sets (twin-only geometry)")
                if self.deformable_of(obj) is None:
                    raise Unmeasurable(f"particle set {args[k]!r}: {obj!r} is not a deformable")
                n = len(self.deform_points(self.deformable_of(obj)))
                idx = [int(i) for i in got]
                if max(idx) >= n or min(idx) < 0:
                    raise Unmeasurable(f"particle set {args[k]!r} of {obj!r}: indices out of range ({n} points)")
                return idx
        return None

    def landmark(self, name, local):
        """A named thing's landmark: ``local`` [x,y,z] in its body frame, through its live pose (the twins' own
        definition, e.g. caryx EM1-0616: "point_a and point_b are local coordinates in the named bodies; transform
        both through their live xyz+xyzw poses"). A deformable has no body frame: refused."""
        if isinstance(local, str):
            if local in ("body_origin", "origin"):
                return self.origin(name)
            if local in ("particle_centroid", "points_centroid"):
                # a deformable's point mean (GX011116); a rigid thing has no particles
                if self.deformable_of(name) is None:
                    raise Unmeasurable(f"landmark {local!r}: {name!r} is not a deformable")
                return self.deform_points(self.deformable_of(name)).mean(axis=0)
            if local == "center":
                reg = (self.info.get("regions") or {}).get(name) if isinstance(name, str) else None
                if reg is not None or isinstance(name, dict):
                    lo, hi, _ = self.box(name)
                    rf = self.region_frame(reg if reg is not None else name)
                    if rf is not None:
                        llo, lhi, fp, fq = rf
                        return fp + qmat(fq) @ ((llo + lhi) / 2)
                    return (lo + hi) / 2
                lo, hi = self.aabb(name)
                return (lo + hi) / 2
            if local in ("start", "end") and self.is_family(name):
                # a rope / cable's own ends (019fd4de's "stripped start" / "free end" of a wire, tri1 2026-11-14): the
                # end node beyond its first / last link -- that link's origin plus half the link-to-link step,
                # continued outward (the links are its segments; a node sits half a segment past the end segment's
                # centre)
                P = self.link_origins(name)
                if len(P) < 2:
                    raise Unmeasurable(f"landmark {local!r}: {name!r} has fewer than 2 links")
                e, n = (P[0], P[1]) if local == "start" else (P[-1], P[-2])
                return e + 0.5 * (e - n)
            if local in ("lowest_collision_point", "lowest_point", "bottom"):
                # "bottom": the task's "lowest surface" (caryx EM1-0310: "bottom is the lowest surface")
                pts = self.points(name, full=True)
                return pts[int(np.argmin(pts[:, 2]))]
            if local == "top_center":
                # caryx EM1-0310: "top_center is the center of the cap top along the local bottle axis" -- in the
                # body frame (rss bodies stand along local +z): the top of its collision points along local z, at
                # the xy centre of the points within 2 mm of that top (the cap's top face), through its live pose.
                # A deformable has no body frame: refused.
                if self.deformable_of(name) is not None:
                    raise Unmeasurable(f"landmark {local!r} on deformable {name!r}: no body frame")
                fr = self.body_of(name) or self.prim_of(name)
                p, q = self.pose(fr)
                R = qmat(q)
                L = (self.points(name, full=True) - np.asarray(p, float)) @ R
                zt = float(L[:, 2].max())
                cap = L[L[:, 2] >= zt - 0.002]
                c = np.array([(cap[:, 0].min() + cap[:, 0].max()) / 2, (cap[:, 1].min() + cap[:, 1].max()) / 2, zt])
                return np.asarray(p, float) + R @ c
            if local in ("highest", "highest_point", "highest_collision_point", "top"):
                pts = self.points(name, full=True)
                return pts[int(np.argmax(pts[:, 2]))]
            if local.endswith(("_centroid", "_tip")) or (isinstance(name, str) and local in (
                    (self.manifest.get("particle_sets") or {}).get(name) or {})):
                # "<set>_centroid" / "<set>_tip" / "<set>": the centroid of a deformable's named particle set
                # (manifest particle_sets; a tip set is a small cluster at the flap's tip)
                st = local[: -len("_centroid")] if local.endswith("_centroid") else local
                if st not in ((self.manifest.get("particle_sets") or {}).get(name) or {}) and st.endswith("_tip"):
                    st = st[: -len("_tip")] + "_tip" if st in ((self.manifest.get("particle_sets") or {}).get(name) or {}) \
                        else st[: -len("_tip")]
                idx = self._particle_set(name, {"set": st}, ("set",))
                return self.deform_points(self.deformable_of(name))[idx].mean(axis=0)
            raise Unmeasurable(f"landmark {local!r} not defined")
        if self.deformable_of(name) is not None:
            raise Unmeasurable(f"landmark on deformable {name!r}: no body frame")
        try:
            fr = self.body_of(name) or self.prim_of(name)
            p, q = self.pose(fr)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            spec = (self.info.get("bodies") or {}).get(name) or {}
            p = vs[0]
            q = np.asarray(spec["pose"][3:7], float) if len(spec.get("pose", [])) >= 7 else np.array([0, 0, 0, 1.0])
        return np.asarray(p, float) + qmat(q) @ np.asarray(local, float)

    def _bag_axis(self, name, dpath, cur):
        """A bag's film normal now (its spec frame's +z through the best-fit rotation of its particles since the
        start) and the lateral radius for "film on both sides" (1.5 x the median particle spacing)."""
        ref = self.deform_ref.get(dpath)
        q0 = ((self.info.get("bodies") or {}).get(name) or {}).get("quat") or [0, 0, 0, 1]
        R = np.eye(3)
        if ref is not None and len(ref) == len(cur):
            A, B = ref - ref.mean(axis=0), cur - cur.mean(axis=0)
            U, _, Vt = np.linalg.svd(A.T @ B)
            D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
            R = Vt.T @ D @ U.T
        n = R @ qmat(q0) @ np.array([0.0, 0.0, 1.0])
        # the LAYER axis for "film on both sides" (Release O, fixer 1ak 2dc16d71): twin_info's per-bag axis from the
        # entity's own surface() -- +z for a stock bag (then identical to n), another axis for an entity that remaps
        # its layers (open_collection_bag: a standing sack, layers its +-y walls) -- carried the same way as n. A bag
        # whose axis twin_info could not read is refused; a twin_info without the field (an Isaac-native eval package)
        # keeps spec +z, the stock layout.
        errs = self.info.get("layer_axes_errors") or {}
        if name in errs or "*" in errs:
            raise Unmeasurable(f"bag {name!r}: its layer axis is unknown ({errs.get(name) or errs.get('*')})")
        la_spec = (self.info.get("layer_axes") or {}).get(name)
        if la_spec is not None:
            la = R @ qmat(q0) @ np.asarray(la_spec, float)
            self._bag_layer_axis = la / (np.linalg.norm(la) or 1.0)
        else:
            self._bag_layer_axis = None
        sub = subsample(cur, 300)
        dd = np.sqrt(((sub[:, None, :] - sub[None]) ** 2).sum(-1))
        np.fill_diagonal(dd, np.inf)
        spacing = float(np.median(dd.min(axis=1)))
        return n / (np.linalg.norm(n) or 1.0), max(BAG_RAY_R_M, 1.5 * spacing)

    def region_frame(self, reg):
        """(local lo, local hi, frame position, frame quat) of a frame-attached region, else None."""
        if not isinstance(reg, dict) or not reg.get("frame"):
            return None
        xy = reg.get("xy_ranges") or reg.get("ranges")
        if not xy:
            return None
        z = reg.get("z_range", (0.0, 0.15))
        frame = reg["frame"]
        llo = np.array([min(xy[0], xy[2]), min(xy[1], xy[3]), min(z)], float)
        lhi = np.array([max(xy[0], xy[2]), max(xy[1], xy[3]), max(z)], float)
        dpts = self._deformable_or_none(frame) if isinstance(frame, str) and reg.get("_follow_points") else None
        spec = ((self.info.get("bodies") or {}).get(frame) or {}) if isinstance(frame, str) else {}
        if dpts is not None and dpts in self.deform_ref and (dpts in self.deform_ref_pose or spec.get("pose")):
            # a SOFT body's frame (a declared cavity of an open phone case, 7ea35b0d): its START frame carried by the
            # best-fit rigid motion of its points since the start -- the box follows the case as it slides or bends
            # (never the goal's authored xform)
            ref, cur = self.deform_ref[dpts], self.deform_points(dpts)
            if len(ref) != len(cur):
                raise Unmeasurable(f"frame {frame!r}: point count changed, cannot carry its cavity")
            ca, cb = ref.mean(axis=0), cur.mean(axis=0)
            U, _, Vt = np.linalg.svd((ref - ca).T @ (cur - cb))
            D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
            R = Vt.T @ D @ U.T
            # its START frame: the spec's body pose (the cavity is declared in the twin body's frame; the points prim's
            # own USD xform can be identity with world-space points -- 7ea35b0d read 0.0 for every insert)
            fit = self._soft_start_frame(spec, ref)
            if fit is not None:
                p0, q0 = fit  # the asset's rest nodes fitted onto its SETTLED start points (fixer 1m, 7ea35b0d)
            elif spec.get("pose") is not None:
                p0, q0 = spec["pose"], spec.get("quat") or [0, 0, 0, 1]
            else:
                p0, q0 = self.deform_ref_pose[dpts]
            fp = R @ (np.asarray(p0, float) - ca) + cb
            fq = mat_to_q(R @ qmat(q0))
            return llo, lhi, np.asarray(fp, float), np.asarray(fq, float)
        fb = self.body_of(frame) if not self.is_family(frame) else None
        if fb:
            fp, fq = self.pose(fb)
        else:
            try:
                fp, fq = self.pose(self.prim_of(frame))
            except Unmeasurable:
                vs = self._virtual_static(frame)
                if vs is None:
                    raise
                spec = (self.info.get("bodies") or {}).get(frame) or {}
                q = spec.get("pose", [0] * 7)[3:7] if len(spec.get("pose", [])) >= 7 else [0, 0, 0, 1]
                fp, fq = vs[0], np.asarray(q, float)
            if self.is_family(frame):
                fp = self.origin(frame)
        return llo, lhi, np.asarray(fp, float), np.asarray(fq, float)

    def _articulation_order_map(self) -> dict:
        """Without a pose map: articulated scene things matched to exported articulation roots by ORDER of creation.

        The exporter names an articulated asset's root after the asset (``articulation``, ``articulation_2``, ...
        -- fcf71's plastic_box_0..2, built in a loop so no ``at=`` is readable). Unresolved articulated specs are
        grouped by asset path (scene.py order); unclaimed non-arm roots by family (name less its ``_N``, numeric
        order). A group and a family pair up only when theirs are the only sizes that match -- else nothing."""
        if getattr(self, "_order_map", None) is not None:
            return self._order_map
        import re

        self._order_map = {}
        bodies = self.info.get("bodies") or {}
        roots = [r for r in (self.manifest.get("articulations") or []) if not r.rsplit("/", 1)[-1].endswith("_arm")]
        claimed = {self.index[n] for n in bodies if n in self.index}
        groups: dict = {}
        for n, b in bodies.items():  # insertion order = scene.py order
            if "rticulat" in str(b.get("kind", "")) and n not in self.index:
                groups.setdefault(b.get("asset") or "?", []).append(n)
        fams: dict = {}
        for r in roots:
            if r in claimed:
                continue
            leaf = r.rsplit("/", 1)[-1]
            m = re.match(r"^(.*?)(?:_(\d+))?$", leaf)
            fams.setdefault(m.group(1), []).append((int(m.group(2) or 1), r))
        for g, names in groups.items():
            fit = [f for f, rs in fams.items() if len(rs) == len(names)]
            others = [gg for gg, nn in groups.items() if gg != g and len(nn) == len(names)]
            if len(fit) == 1 and not others:
                for n, (_, r) in zip(names, sorted(fams[fit[0]])):
                    self._order_map[n] = r
        return self._order_map

    def _claimed_by_other(self, name) -> bool:
        """The prim named exactly like this task name is ANOTHER scene thing's export (its asset's own body name):
        GX011109's task 'carton' vs the spare carton asset whose body prim is /root/Objects/carton."""
        if name not in (self.info.get("bodies") or {}):
            return False  # not a scene thing's name (a prim name used directly, e.g. 'cartridge'): exact match wins
        for other, al in (self.info.get("aliases") or {}).items():
            if other != name and name in (al or []):
                return True
        return False

    def prim_of(self, name: str) -> str:
        return self.parts_of(name)[0]

    def is_family(self, name) -> bool:
        """Several rigid links read as one thing: a chain of loose links (<name>_edge_body_<i>), or one Xform holding
        several rigid bodies (a rod / cable's segments: /root/Rods/<name>/seg_*). Its origin is their mean, its
        containment their share."""
        if not isinstance(name, str):
            return False
        try:
            parts = self.parts_of(name)
        except Unmeasurable:
            return False
        if self._kind.get(name) == "family" and len(parts) > 1:
            return True
        if self._kind.get(name) == "pose_map" and len(parts) > 1 and all(
                p in self.rigid and (re.search(r"edge_body_\d+$", p) or p.startswith("/root/Rods/")) for p in parts):
            # a rope / cable the pose map resolved to all its links (openaoe t0094's flower: 87 edge_body links):
            # one thing, origin = their mean -- not its first link (fixer 4c 2026-11-13)
            return True
        return len(parts) == 1 and parts[0] not in self.rigid and len(self._links(parts[0])) > 1 \
            and self.deformable_of(name) is None and parts[0].startswith("/root/Rods/")

    def _links(self, path):
        return sorted((b for b in self.rigid if b.startswith(path + "/")),
                      key=lambda b: [int(t) if t.isdigit() else t for t in __import__("re").split(r"(\d+)", b)])

    def link_origins(self, name):
        parts = self.parts_of(name)
        if len(parts) == 1 and parts[0] not in self.rigid:
            return np.array([self.pose(b)[0] for b in self._links(parts[0])])
        return np.array([self.pose(self._body_of_path(p) or p)[0] for p in parts])

    def body_of(self, name):
        """The rigid body that carries a named thing (itself, else its shallowest rigid descendant), or None."""
        path = self.prim_of(name)
        if path in self.rigid:
            return path
        kids = sorted((b for b in self.rigid if b.startswith(path + "/")), key=lambda b: (b.count("/"), b))
        return kids[0] if kids else None

    def _deformable_or_none(self, name):
        """deformable_of for a name that may be a region / frame, not a thing (91ab9c25's packaged_pile): None."""
        try:
            return self.deformable_of(name)
        except Unmeasurable:
            return None

    def deformable_of(self, name):
        for path in self.parts_of(name):
            for body, pts in self.deformables.items():
                if body == path or body.startswith(path + "/") or pts == path:
                    return pts
        return None

    def deform_points(self, pts_prim):
        prim = self.stage.GetPrimAtPath(pts_prim)
        pts = prim.GetAttribute("points").Get()
        if pts is None:
            raise Unmeasurable(f"{pts_prim}: points unreadable")
        from pxr import UsdGeom

        m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
        a = np.asarray(pts, float).reshape(-1, 3)
        return a @ m[:3, :3].T + m[:3, 3]

    def _virtual_static(self, name):
        """A static thing the export left out of the stage (a marker slab with no collision, e.g. GX011603's
        press_slot): its scene.py pose (work-surface frame) and half extents, from twin_info -- it never moves."""
        spec = (self.info.get("bodies") or {}).get(name) if isinstance(name, str) else None
        if not spec or not spec.get("pose") or not (spec.get("static") or "Static" in str(spec.get("kind", ""))
                                                    or spec.get("half")):
            return None
        if not any(abs(float(v)) > 1e-9 for v in spec["pose"][:3]):
            return None  # no pose given at all: not a place to measure from (019fe473 fell back to the world origin)
        return self.surface + np.asarray(spec["pose"][:3], float), np.asarray(spec.get("half") or [0, 0, 0], float)

    def origin(self, name):
        reg = (self.info.get("regions") or {}).get(name) if isinstance(name, str) else None
        if reg is not None and name not in self.index:
            # a RegionSpec used as a thing (019fd53b: distance(swab_cleaning_tip, ...)): its centre, in its frame's pose
            rf = self.region_frame(reg)
            if rf is not None:
                llo, lhi, fp, fq = rf
                return fp + qmat(fq) @ ((llo + lhi) / 2)
            lo, hi, _ = self.box(name)
            return (lo + hi) / 2
        try:
            self.parts_of(name)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            return vs[0]
        d = self.deformable_of(name)
        if d is not None:
            return self.deform_points(d).mean(axis=0)
        if self.is_family(name):
            return self.link_origins(name).mean(axis=0)
        b = self.body_of(name)
        parts = self.parts_of(name)
        if not b and len(parts) > 1:
            # a flattened static compound: its declared pose (twin_info), else its union box's bottom centre
            pose = ((self.info.get("bodies") or {}).get(name) or {}).get("pose")
            if pose:
                return np.asarray(pose[:3], float)
            lo, hi = self.aabb(name)
            return np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        return self.pose(b if b else parts[0])[0]

    def _body_of_path(self, path):
        if path in self.rigid:
            return path
        kids = sorted((b for b in self.rigid if b.startswith(path + "/")), key=lambda b: (b.count("/"), b))
        return kids[0] if kids else None

    def _open_top(self, b, lo, hi):
        """b is open-topped: a ray straight up from mid-height over its footprint centre meets none of its colliders
        (a dustpan, a tray, a cup; not a shut case or a lidded box)."""
        try:
            obbs = self._collider_obbs(b)
        except Unmeasurable:
            return False
        if not obbs:
            return False
        x = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2])
        d = np.array([0.0, 0.0, 1.0])
        for blo, bhi, p, q in obbs:
            Q = qmat(q)
            o, dl = (x - p) @ Q, d @ Q
            t0, t1, ok = 0.0, np.inf, True
            for k in range(3):
                if abs(dl[k]) < 1e-12:
                    if o[k] < blo[k] or o[k] > bhi[k]:
                        ok = False
                        break
                else:
                    ta, tb = (blo[k] - o[k]) / dl[k], (bhi[k] - o[k]) / dl[k]
                    t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
            if ok and t0 <= t1:
                return False
        return True

    def _collider_obbs(self, name):
        """Each collider of a thing as an oriented box: (lo, hi) in its own rigid carrier's frame, posed live --
        [(lo, hi, p, q)]. A lid on its hinge is its own body: its panel is placed by the lid's pose, not the base's."""
        from pxr import UsdGeom

        if not hasattr(self, "_obb_local"):
            self._obb_local = {}
        roots = self.parts_of(name)
        key = tuple(roots)
        if key not in self._obb_local:
            out = []
            for c in self.colliders:
                if not any(c == r or c.startswith(r + "/") for r in roots):
                    continue
                car = c
                while car and car not in self.rigid:
                    car = car.rsplit("/", 1)[0]
                car = car or c
                prim = self.stage.GetPrimAtPath(c)
                m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
                if prim.IsA(UsdGeom.Mesh) and prim.GetAttribute("points").Get() is not None:
                    local = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
                else:
                    ext = UsdGeom.Boundable(prim).ComputeExtent(0) if prim.IsA(UsdGeom.Boundable) else None
                    if not ext:
                        continue
                    lo, hi = np.asarray(ext[0], float), np.asarray(ext[1], float)
                    local = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
                cp, cq = self.usd_pose(car)
                L = (local @ m[:3, :3].T + m[:3, 3] - cp) @ qmat(cq)
                out.append((car, L.min(axis=0), L.max(axis=0)))
                # fx7c: a mesh PhysX collides as its convex hull (physics:approximation convexHull) is that hull, not
                # its box: a 20 mm ring's box corners reach 4 mm past it (0ebed0ea: every "film in ring" point of the
                # pack lay 0.1-0.5 mm OUTSIDE the ring's hull, inside its box)
                ap = prim.GetAttribute("physics:approximation")
                if prim.IsA(UsdGeom.Mesh) and ap and ap.Get() == "convexHull" and len(L) >= 4:
                    try:
                        from scipy.spatial import ConvexHull
                        eq = ConvexHull(L).equations
                        self.__dict__.setdefault("_hull_local", {})[(key, len(out) - 1)] = (eq[:, :3].copy(), eq[:, 3].copy())
                    except Exception:  # noqa: BLE001 - degenerate: keep the box
                        pass
            self._obb_local[key] = out
        res = []
        for car, lo, hi in self._obb_local[key]:
            p, q = self.pose(car)
            res.append((lo, hi, np.asarray(p, float), np.asarray(q, float)))
        return res

    def _collider_convex(self, name):
        """fx7c: each collider of a thing as a convex set of half-spaces A x + b <= 0 in its carrier's frame, posed live:
        [(A, b, p, q)]. A convexHull mesh is its hull (what PhysX collides with); anything else its box, as before."""
        obbs = self._collider_obbs(name)
        key = tuple(self.parts_of(name))
        hulls = getattr(self, "_hull_local", {})
        out = []
        for k, (lo, hi, p, q) in enumerate(obbs):
            h = hulls.get((key, k))
            if h is None:
                A = np.vstack([np.eye(3), -np.eye(3)])
                b = np.concatenate([-hi, lo])
            else:
                A, b = h
            out.append((A, b, p, q))
        return out

    def _film_inside_item(self, a, film):
        """Film points inside rigid thing a: inside one of its colliders (deeper than FILM_PEN_M), or in a hollow it
        ENCLOSES -- a ray along each of its frame's 6 axes hits one of its colliders (a closed case: 00be8c5b's film
        runs through the walls into the shut case). An open tray's hollow is not inside it (d6784057: the film sags
        into the tray, its lid open, and escapes upward). A DEFORMABLE item is tested against its own deformed
        mesh (_film_inside_deformable), never one box round it."""
        if self.deformable_of(a) is not None:
            return self._film_inside_deformable(a, film)
        fr = self.body_of(a) or self.prim_of(a)
        fp, fq = self.pose(fr)
        R = qmat(fq)
        obbs = self._collider_obbs(a)
        # candidates: inside the oriented hull of all its colliders, in its frame
        corners = []
        for lo, hi, p, q in obbs:
            cc = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            corners.append(((cc @ qmat(q).T + p) - fp) @ R)
        if not corners:
            return 0
        cc = np.concatenate(corners)
        hlo, hhi = cc.min(axis=0) + FILM_PEN_M, cc.max(axis=0) - FILM_PEN_M
        L = (np.asarray(film, float) - fp) @ R
        cand = np.where(np.all((L > hlo) & (L < hhi), axis=1))[0]
        n = 0
        dirs = np.vstack([R[:, i] for i in range(3)] + [-R[:, i] for i in range(3)])  # its frame's axes, world
        convex = self._collider_convex(a)  # fx7c: boxes as before; convexHull meshes as their hulls
        for i in cand:
            x = np.asarray(film[i], float)
            solid = False
            for A, b, p, q in convex:
                xl = (x - p) @ qmat(q)
                if np.max(A @ xl + b) < -FILM_PEN_M:
                    solid = True
                    break
            if not solid:
                # a point only SHALLOWLY inside the walls (<= FILM_PEN_M: film resting on a wall, PhysX contact depth) is
                # surface contact, not a point in a hollow: move it out of the solid the shortest way first (over the
                # union of its pieces; candidate directions = the faces of the pieces it is in + the frame axes), so the
                # piece it touches does not count as a hit in all 6 directions (tri1 2026-11-16, 91ab9c25: film wrapped
                # round a capsule bowl, nodes 0.01-0.65 mm into its 1.4 mm wall read as enclosed). Film touching the
                # INNER wall of a shut case exits into the hollow and is still enclosed.
                x = _step_out_of_union(x, convex, dirs, FILM_PEN_M)
                blocked = 0
                for d in dirs:
                    hit = False
                    for A, b, p, q in convex:
                        Q = qmat(q)
                        o, dl = (x - p) @ Q, d @ Q
                        t0, t1 = 0.0, np.inf
                        ok = True
                        num, den = -(A @ o + b), A @ dl  # A (o + t dl) + b <= 0  <=>  t den <= num
                        for k in range(len(b)):
                            if abs(den[k]) < 1e-12:
                                if num[k] < 0:
                                    ok = False
                                    break
                            elif den[k] > 0:
                                t1 = min(t1, num[k] / den[k])
                            else:
                                t0 = max(t0, num[k] / den[k])
                        if ok and t0 <= t1:
                            hit = True
                            break
                    if not hit:
                        break
                    blocked += 1
                solid = blocked == 6
            n += solid
        return n

    def _film_inside_deformable(self, a, film):
        """Film points inside DEFORMABLE item a, on its CURRENT deformed mesh (2026-11-13, GX011138: one box round a
        band rolled 3 turns counted the film wrapping the roll -- 86 / 43 / 211 points, nothing penetrating):
        a TetMesh (tetVertexIndices): inside a tet and deeper than FILM_PEN_M from every face of it; a closed
        triangle surface: winding number > 0.5 and farther than FILM_PEN_M from the surface; an open surface (a
        sheet, a band): it has no inside -- 0."""
        from scipy.spatial import cKDTree

        pts_prim = self.deformable_of(a)
        prim = self.stage.GetPrimAtPath(pts_prim)
        V = self.deform_points(pts_prim)
        X = np.asarray(film, float).reshape(-1, 3)
        if not len(X) or not len(V):
            return 0
        lo, hi = V.min(axis=0) + FILM_PEN_M, V.max(axis=0) - FILM_PEN_M
        X = X[np.all((X > lo) & (X < hi), axis=1)]
        if not len(X):
            return 0
        ta = prim.GetAttribute("tetVertexIndices")
        tets = ta.Get() if ta else None
        if tets is not None and len(tets):
            T = np.asarray(tets, int).reshape(-1, 4)
            P = V[T]  # (n, 4, 3)
            cen = P.mean(axis=1)
            rad = np.linalg.norm(P - cen[:, None, :], axis=2).max(axis=1)
            tree = cKDTree(cen)
            # the mesh's BOUNDARY faces (a face of one tet only): depth is measured to them, not to faces between tets
            fa = np.sort(np.concatenate([T[:, [1, 2, 3]], T[:, [0, 2, 3]], T[:, [0, 1, 3]], T[:, [0, 1, 2]]]), axis=1)
            uf, cnt = np.unique(fa, axis=0, return_counts=True)
            BF = uf[cnt == 1]
            BA, BB, BC = V[BF[:, 0]], V[BF[:, 1]], V[BF[:, 2]]
            n = 0
            for x in X:
                inside = False
                for j in tree.query_ball_point(x, float(rad.max()) + 1e-9):
                    if np.linalg.norm(x - cen[j]) > rad[j] + 1e-9:
                        continue
                    A = P[j]
                    M = np.column_stack([A[1] - A[0], A[2] - A[0], A[3] - A[0]])
                    if abs(np.linalg.det(M)) < 1e-18:
                        continue
                    l123 = np.linalg.solve(M, x - A[0])
                    if min(1.0 - l123.sum(), *l123) >= -1e-9:
                        inside = True
                        break
                if inside and _min_dist_to_tris(x, BA, BB, BC) > FILM_PEN_M:
                    n += 1
            return n
        fc, fi = prim.GetAttribute("faceVertexCounts"), prim.GetAttribute("faceVertexIndices")
        counts = np.asarray(fc.Get() if fc else [], int)
        idx = np.asarray(fi.Get() if fi else [], int)
        if not len(counts):
            raise Unmeasurable(f"film inside {a!r}: its deformable mesh has neither tets nor faces")
        tris, k = [], 0
        for c in counts:
            f = idx[k:k + c]
            tris += [(f[0], f[j], f[j + 1]) for j in range(1, c - 1)]
            k += c
        F = np.asarray(tris, int)
        edges = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        _, cnt = np.unique(edges, axis=0, return_counts=True)
        if (cnt == 1).any():
            return 0  # an open surface (a sheet / band) encloses nothing
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        n = 0
        for x in X:
            a_, b_, c_ = A - x, B - x, C - x
            la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a_, b_, c_))
            num = np.einsum("ij,ij->i", a_, np.cross(b_, c_))
            den = la * lb * lc + np.einsum("ij,ij->i", a_, b_) * lc + np.einsum("ij,ij->i", b_, c_) * la \
                + np.einsum("ij,ij->i", c_, a_) * lb
            w = np.arctan2(num, den).sum() / (2 * np.pi)
            if abs(w) <= 0.5:
                continue
            if _min_dist_to_tris(x, A, B, C) > FILM_PEN_M:
                n += 1
        return n

    def _collider_points_local(self, name):
        """Collision points of a single-part thing (``name``) or one prim path, in its carrying frame."""
        path = name if name.startswith("/") else self.prim_of(name)
        if path in self._local_pts:
            return self._local_pts[path]
        from pxr import UsdGeom

        frame = self._body_of_path(path) or path
        fp, fq = self.usd_pose(frame)
        inv = pose_inv(fp, fq)
        pts = []
        for c in self.colliders:
            if not (c == path or c.startswith(path + "/")):
                continue
            prim = self.stage.GetPrimAtPath(c)
            m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
            if prim.IsA(UsdGeom.Mesh) and prim.GetAttribute("points").Get() is not None:
                local = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
            else:
                ext = UsdGeom.Boundable(prim).ComputeExtent(0) if prim.IsA(UsdGeom.Boundable) else None
                if not ext:
                    continue
                lo, hi = np.asarray(ext[0], float), np.asarray(ext[1], float)
                local = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            world = local @ m[:3, :3].T + m[:3, 3]
            pts.append((world - fp) @ qmat(fq))  # world -> frame-local: R^T (x - p)
        if not pts:  # no collider: the prim's bound corners
            rng = self._bbcache.ComputeWorldBound(self.stage.GetPrimAtPath(path)).ComputeAlignedRange()
            if rng.IsEmpty():
                raise Unmeasurable(f"{name}: no collision geometry and an empty bound")
            lo, hi = np.asarray(rng.GetMin(), float), np.asarray(rng.GetMax(), float)
            world = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            pts.append((world - fp) @ qmat(fq))
        full = np.concatenate(pts)
        self._local_pts[path] = [frame, full, subsample(full)]
        return self._local_pts[path]

    def _soft_start_frame(self, spec, ref):
        """A SoftSpec body's START frame from its exported start points: the best-fit rigid motion of its asset's rest
        vertices (body-local, same node order) onto them. The spec pose is the pre-settle pose -- a settled stack of
        soft cases sits 0.4-2.9 mm lower (7ea35b0d, fixer 1m), enough to lift a 6.5 mm cavity off the inserts.
        None when the asset is not an npz with the same node count. An npz that is not found (also as this twin's
        assets/<basename>) or not readable: Unmeasurable, never the pre-settle pose (a cached twin_info.json with
        another host's paths read cavity_7ea35b0d inserts 3-8 as 0.0 on pool runners, cavfix 2026-11-18)."""
        asset = spec.get("asset")
        if "soft" not in str(spec.get("kind", "")).lower() or not asset or not str(asset).endswith(".npz"):
            return None
        twin = getattr(self, "twin", None)
        path = _twin_asset(asset, twin)
        if path is None:
            raise Unmeasurable(f"soft frame: rest asset {asset} not found (nor {Path(twin or '<no twin>') / 'assets'}/"
                               f"{Path(str(asset)).name}); stale twin_info.json from another host?")
        try:
            with np.load(path) as z:
                key = "vertices" if "vertices" in z.files else ("points" if "points" in z.files else None)
                L = np.asarray(z[key], float).reshape(-1, 3) if key else None
        except Exception as exc:  # noqa: BLE001
            raise Unmeasurable(f"soft frame: rest asset {path} unreadable ({type(exc).__name__}: {exc})"[:300])
        if L is None or len(L) != len(ref):
            return None
        cl, cr = L.mean(axis=0), ref.mean(axis=0)
        U, _, Vt = np.linalg.svd((L - cl).T @ (ref - cr))
        D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
        R0 = Vt.T @ D @ U.T
        t0 = cr - R0 @ cl
        return t0, mat_to_q(R0)

    def _cylinder_containment(self, a, b, args):
        """containment in a CYLINDER in b's body frame (2026-11-13; 019fdc6e's pens in a jar: radius, z_min, z_max,
        samples "eight collider bounding-box corners"; GX015699's brush tip: point_a, radius_b, z_range_b): the share of
        a's sample points with hypot(x, y) <= radius and z in the range, in b's local frame (full pose). Samples: a's
        point_a landmark if given; else "corner" samples = the 8 corners of a's collision points' box in a's body
        frame; else a deformable's points, a rigid a's origin."""
        r = float(args.get("radius", args.get("radius_b")))
        if "z_range_b" in args:
            z0, z1 = (float(x) for x in args["z_range_b"])
        elif "z_min" in args or "z_max" in args:
            if "z_min" not in args or "z_max" not in args:
                raise Unmeasurable("containment cylinder: z_min and z_max both needed")
            z0, z1 = float(args["z_min"]), float(args["z_max"])
        else:
            raise Unmeasurable("containment cylinder: no z range (z_min/z_max or z_range_b)")
        reg = args.get("region")
        if reg is not None and not (isinstance(reg, str) and "cylinder" in reg.lower()):
            raise Unmeasurable(f"containment cylinder with region {reg!r}: ambiguous")
        samp = str(args.get("samples") or "")
        if samp and "corner" not in samp.lower():
            raise Unmeasurable(f"containment samples {samp!r} not implemented (bounding-box corners)")
        if args.get("point_a") is not None:
            pts, how = self.landmark(a, args["point_a"])[None, :], "point_a"
        elif str(args.get("geometry", "")).startswith("collision") and not samp:
            pts, how = self.points(a, full=True), "collision points"
        elif samp:
            body = self.body_of(a) or self.prim_of(a)
            pa, qa = self.pose(body)
            Ra = qmat(qa)
            L = (self.points(a, full=True) - pa) @ Ra
            lo, hi = L.min(axis=0), L.max(axis=0)
            corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            pts, how = corners @ Ra.T + pa, "collision box corners (a's body frame)"
        elif self.deformable_of(a) is not None:
            pts, how = self.points(a, full=True), "deformable points"
        else:
            pts, how = self.origin(a)[None, :], "origin"
        fb = self.body_of(b) or self.prim_of(b)
        pb, qb = self.pose(fb)
        Lb = (np.asarray(pts, float) - pb) @ qmat(qb)
        ins = (np.hypot(Lb[:, 0], Lb[:, 1]) <= r + ORIGIN_TOL_M) & (Lb[:, 2] >= z0 - ORIGIN_TOL_M) & (Lb[:, 2] <= z1 + ORIGIN_TOL_M)
        return float(ins.mean()), {"mode": f"cylinder in {b}'s body frame (r {r}, z [{z0}, {z1}])", "samples": how,
                                   "n_samples": int(len(Lb)), "n_inside": int(ins.sum())}

    def points(self, name, full=False):
        """World points: a deformable's current points, else its collision points at its current pose."""
        d = self.deformable_of(name)
        if d is not None:
            pts = self.deform_points(d)
            return pts if full else subsample(pts)
        out = []
        parts = self.parts_of(name)
        if len(parts) == 1 and parts[0] not in self.rigid and len(self._links(parts[0])) > 1:
            parts = self._links(parts[0])  # a rod's segments move each on its own: their collision points each
        for path in parts:
            frame, allp, sub = self._collider_points_local(path)
            p, q = self.pose(frame)
            out.append((allp if full or len(parts) > 1 else sub) @ qmat(q).T + p)
        pts = np.concatenate(out)
        return pts if full or len(parts) == 1 else subsample(pts)

    def aabb(self, name):
        try:
            self.parts_of(name)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            return vs[0] - vs[1], vs[0] + vs[1]
        pts = self.points(name)
        return pts.min(axis=0), pts.max(axis=0)

    # -------------------------------------------------------------------------------- regions
    def box(self, b):
        """(lo, hi, how) world box of containment target b, RSS's region convention (world axes, origin offset)."""
        if isinstance(b, dict):
            xy = b.get("xy_ranges") or b.get("ranges")
            z = b.get("z_range", (0.0, 0.15))
            frame = b.get("frame", "")
            how = "inline"
        elif isinstance(b, str) and b in (self.info.get("regions") or {}):
            r = self.info["regions"][b]
            xy, z, frame, how = r["xy_ranges"], r.get("z_range", (0.0, 0.15)), r.get("frame", ""), "region"
        elif isinstance(b, str) and (self.deformable_of(b) is not None or self.is_family(b)):
            # a deformable (its points are world points) or a chain: the world AABB of its current points
            pts = self.points(b, full=True)
            return pts.min(axis=0), pts.max(axis=0), "deformable_points_aabb" if self.deformable_of(b) else "family_aabb"
        elif isinstance(b, str):
            cav = ((self.info.get("bodies") or {}).get(b) or {}).get("cavity")
            org = self.origin(b)
            if cav:
                lo, hi = np.asarray(cav[:3], float), np.asarray(cav[3:], float)
                return org + np.minimum(lo, hi), org + np.maximum(lo, hi), "cavity"
            # the world AABB of its CURRENT collision points: right for a yawed / turned container (fcf71's
            # boxes at 2.75 rad), where frame-local extents added to the origin are not
            pts = self.points(b, full=True)
            n = len(self.parts_of(b))
            lo, hi, how = pts.min(axis=0), pts.max(axis=0), (f"union_aabb_of_{n}_parts" if n > 1 else "world_aabb")
            if hi[2] - lo[2] < THIN_M:
                # a thin thing (a floor slab, a tray, a plate) as a container: its footprint with RSS's default
                # region window, 0 to 0.15 m above it (specs/asset.py RegionSpec.z_range / regions.py region_bounds:
                # BDDL's "resting on the bin floor is in it")
                # from its BOTTOM (floor): a dustpan's 20 mm walls must not lift the box over what lies on its floor
                # (58def560's crumpled tissues); up to 0.15 m above its top
                lo = np.array([lo[0], lo[1], lo[2]])
                hi = np.array([hi[0], hi[1], hi[2] + 0.15])
                how += f"+footprint_window_0.15(thin<{THIN_M})"
            elif self._open_top(b, lo, hi):
                # an OPEN container with no cavity (fe5f0e5e's dustpan, 2026-11-13): its footprint from its floor to
                # 0.15 m over its rim (RSS's tray window), for things it SUPPORTS -- their lowest point at or below
                # its rim (checked in containment); a crumpled pile may rise over the rim
                self._open_rim[b] = float(hi[2])
                hi = np.array([hi[0], hi[1], hi[2] + 0.15])
                how += "+open_top_window_0.15(supported)"
            return lo, hi, how
        else:
            raise Unmeasurable(f"containment target {b!r} not understood")
        origin = self.origin(frame) if frame else self.surface
        x0, y0, x1, y1 = (float(v) for v in xy)
        z0, z1 = (float(v) for v in z)
        lo = origin + np.array([min(x0, x1), min(y0, y1), min(z0, z1)])
        hi = origin + np.array([max(x0, x1), max(y0, y1), max(z0, z1)])
        return lo, hi, f"{how}:{frame or 'work_surface'}"

    # -------------------------------------------------------------------------------- devices (buttons, latches)
    def _export_mod(self, name):
        for d in [str(self.bundle)] + EXPORT_DIR_CANDIDATES:
            for fn in (f"{name}.py", f"rss_{name}.py"):
                if (Path(d) / fn).exists():
                    import importlib.util

                    spec = importlib.util.spec_from_file_location(f"_doab_{name}", Path(d) / fn)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    return mod
        raise Unmeasurable(f"{name}.py not found")

    def devices(self):
        if self._devices is not None:
            return self._devices
        dev = {"latches": None, "buttons": {}, "errors": {}}
        if not any(d.get("type") in ("latch", "button", "switch") for d in self.mech.values()):
            self._devices = dev
            return dev
        try:
            lr = self._export_mod("latch_runtime")
        except Unmeasurable as exc:
            dev["errors"]["*"] = str(exc)
            self._devices = dev
            return dev
        self._lr = lr
        self._pose_of = lambda path: tuple(map(lambda a: [float(v) for v in a], self.pose(path)))
        if any(d.get("type") == "latch" for d in self.mech.values()):
            try:
                dev["latches"] = lr.LatchController(self.stage)
            except Exception as exc:  # noqa: BLE001
                dev["errors"]["latch"] = f"{type(exc).__name__}: {exc}"
        for name, d in self.mech.items():
            if d.get("type") not in ("button", "switch"):
                continue
            joints = (d.get("params") or {}).get("joint") or []
            try:
                key = lr._button_key(self.stage, name, joints[0])
                dev["buttons"][name] = {"key": key, "state": d.get("initial_state"), "presses": 0,
                                        "toggle": bool((d.get("params") or {}).get("latch")),
                                        "states": list(d.get("states") or {})}
            except Exception as exc:  # noqa: BLE001
                dev["errors"][name] = f"{type(exc).__name__}: {exc}"
        self._devices = dev
        return dev

    def set_device_state(self, name, state):
        dev = self.devices()
        if dev["latches"] is not None and name in dev["latches"].items:
            latch = dev["latches"].items[name]
            latch.state = state
            latch.write()
            return True
        if name in dev["buttons"]:
            dev["buttons"][name]["state"] = state
            return True
        return False

    def on_step(self, t):
        """Call every physics step: buttons and latches count presses as the stage's own controller would."""
        self.t = t
        dev = self.devices()
        if dev["latches"] is not None:
            dev["latches"].step(self._pose_of, t)
        for name, b in dev["buttons"].items():
            if b["key"].pressed(self._pose_of):
                b["presses"] += 1
                if b["toggle"] and len(b["states"]) >= 2:
                    st = b["states"]
                    b["state"] = st[(st.index(b["state"]) + 1) % len(st)] if b["state"] in st else st[0]

    def _lift_seen(self, a, args):
        """Whether a has stayed >= requires_prior_lift_m above its first-sampled height for prior_lift_hold_s."""
        self._lift = getattr(self, "_lift", {})
        st = self._lift.setdefault(a, {"z0": None, "since": None, "seen": False})
        if st["seen"]:
            return True
        z = float(self.origin(a)[2])
        if st["z0"] is None:
            st["z0"] = z
        if z - st["z0"] >= float(args["requires_prior_lift_m"]):
            st["since"] = self.t if st["since"] is None else st["since"]
            if self.t - st["since"] >= float(args.get("prior_lift_hold_s") or 0.0):
                st["seen"] = True
        else:
            st["since"] = None
        return st["seen"]

    def sample(self, t):
        """Call at every sample time (before measure_all): keeps the two latest origins for speed."""
        self.t = t
        self.prev = self.last
        self.last = (t, {})

    def _windowed_speed(self, key, cur):
        """|net displacement| / span over the samples of the last SPEED_WINDOW_S (the oldest one in the window)."""
        if not hasattr(self, "_pos_hist"):
            self._pos_hist = {}
        h = self._pos_hist.setdefault(key, [])
        t = self.last[0] if self.last else 0.0
        if not h or t > h[-1][0]:
            h.append((t, np.asarray(cur, float)))
        else:
            h[-1] = (t, np.asarray(cur, float))
        while len(h) > 2 and h[1][0] <= t - SPEED_WINDOW_S + 1e-9:
            h.pop(0)
        if len(h) < 2 or h[-1][0] <= h[0][0]:
            return None, "needs two samples"
        return float(np.linalg.norm(h[-1][1] - h[0][1]) / (h[-1][0] - h[0][0])), None

    def _speed(self, name):
        cur = self.origin(name)
        self.last[1][name] = cur
        return self._windowed_speed(name, cur)

    # -------------------------------------------------------------------------------- mechanisms
    def _joint_enabled(self, path):
        from pxr import UsdPhysics

        prim = self.stage.GetPrimAtPath(path)
        if not prim or not prim.IsA(UsdPhysics.Joint):
            return None
        logical = prim.GetCustomDataByKey("rss:logical_enabled")
        if logical is not None:  # a joint the mechanism runtime stands in for (mech_runtime's thread servo: the gear)
            return bool(logical)
        attr = UsdPhysics.Joint(prim).GetJointEnabledAttr()
        return bool(attr.Get()) if attr and attr.HasAuthoredValue() else True

    def _rel(self, d):
        a, b = (d.get("bodies") or [None, None])[:2]
        pa, qa = self.pose(a) if a and a != "/root" else (np.zeros(3), np.array([0, 0, 0, 1.0]))
        pb, qb = self.pose(b)
        return pose_mul(pose_inv(pa, qa), (pb, qb))

    def mechanism_state(self, name, args):
        d = self.mech.get(name)
        if d is None:
            raise Unmeasurable(f"no mechanism {name!r} in the manifest")
        typ = d.get("type")
        states = list(d.get("states") or {})
        if typ == "band":
            return self._band_state(name, d, args)
        if typ == "latch":
            dev = self.devices()
            if dev["latches"] is None or name not in dev["latches"].items:
                raise Unmeasurable(f"latch {name}: controller unavailable ({dev['errors']})")
            latch = dev["latches"].items[name]
            if "stamped" in args:
                # a stamp latch (2026-11-13, fixer's GX011519 diff): was this part stamped -- any press with it under
                # the face (the controller records the body under the face per press: latch_runtime >= 1.1.0)
                paths = latch.stamped_paths() if hasattr(latch, "stamped_paths") else None
                if paths is None:
                    raise Unmeasurable(f"latch {name}: its controller records no stamped bodies (latch_runtime < 1.1.0)")
                parts = self.parts_of(args["stamped"])
                hit = any(p == q or p.startswith(q + "/") for p in paths for q in parts)
                return hit, {"type": typ, "stamped_paths": paths[-8:], "part": parts, "presses": latch.presses,
                             "stamp_events": getattr(latch, "stamp_events", [])[-8:]}
            extra = {k: args[k] for k in ("sequence", "min_presses", "history") if k in args}
            st = latch.reading(**extra) if extra else latch.state
            return st, {"type": typ, "state_now": latch.state, "presses": latch.presses, "events": latch.events[-6:]}
        prm = d.get("params") or {}
        if typ == "switch" and "on_rad" in prm and "off_rad" in prm and prm.get("rel_pose"):
            # a lever (toggle) switch (83e3e570's main_disconnect, 2026-11-13: read as a push key it was "on" either
            # way): the lever's signed angle about params.axis from the base->lever pose at rel_pose (on_rad), and
            # the side of the flip centre (triggers' centre_rad, else midway) it rests on
            p_, q_ = self._rel(d)
            q_ref = np.asarray(prm["rel_pose"]["q"], float)
            axis = np.asarray(prm.get("axis") or [0, 0, 1], float)
            axis /= np.linalg.norm(axis) or 1.0
            dq = qmul(q_, qconj(q_ref))
            ang = 2.0 * math.atan2(float(np.asarray(dq[:3]) @ axis), float(dq[3]))
            ang = (ang + math.pi) % (2 * math.pi) - math.pi
            on_r, off_r = float(prm["on_rad"]), float(prm["off_rad"])
            # rel_pose is the device->lever pose AS BUILT, i.e. at the INITIAL state's stop (robosimstudio
            # specs/mechanism.py switch(): the lever is built where it stands in its initial state): 83e3e570 is
            # built "on" (on_rad), GX011566's orbital lever "off" (off_rad) -- fixer6 2026-11-14
            ang += on_r if str(d.get("initial_state", "on")) == "on" else off_r
            centre = next((float(tr["centre_rad"]) for tr in (d.get("triggers") or {}).values() if "centre_rad" in tr),
                          (on_r + off_r) / 2)
            on_name = "on" if "on" in states else states[-1]
            off_name = "off" if "off" in states else states[0]
            st = off_name if (ang - centre) * (off_r - centre) > 0 else on_name
            return st, {"type": typ, "mode": "lever_angle", "angle_rad": round(ang, 4), "centre_rad": centre,
                        "on_rad": on_r, "off_rad": off_r}
        if typ in ("button", "switch"):
            dev = self.devices()
            if name not in dev["buttons"]:
                raise Unmeasurable(f"button {name}: key unavailable ({dev['errors'].get(name) or dev['errors']})")
            b = dev["buttons"][name]
            q = b["key"].coordinate(self._pose_of)
            if b["toggle"]:
                return b["state"], {"type": typ, "toggle": True, "presses": b["presses"], "key_m": q}
            pressed_state = next((tr["to_state"] for tr in (d.get("triggers") or {}).values()
                                  if tr.get("from_state") == d.get("initial_state")), states[-1])
            p = (d.get("params") or {}).get("trigger_m", 0.0)
            sign = 1.0 if p > 0 else -1.0
            st = pressed_state if sign * q >= sign * p else d.get("initial_state")
            return st, {"type": typ, "key_m": q, "trigger_m": p}
        params = d.get("params") or {}
        rp = params.get("rel_pose")
        sp = params.get("soft") or {}
        if sp.get("kind") == "rope" and sp.get("anchors_in_body_m") and not sp.get("attachment") \
                and not any((info or {}).get("joints") for info in (d.get("states") or {}).values()) and len(states) == 2:
            # a rope / ring snapped onto a rigid body by a node PATCH (exporter: trigger per "patch"), exported in its
            # free state, so no state has a joint (019ff5a6's O-rings: the snapped weld is formed only at runtime).
            # bodies[] names one capsule of the rope; its own pose is not the patch's (a ring's capsule sits on the
            # ring, tangent: 7.5 mm / 90 deg off rel_pose exactly when the ring is seated -- tri1 2026-11-14).
            # The patch is mated iff the rope runs through every anchor (params.soft.anchors_in_body_m, in the
            # rigid body's frame): max anchor -> rope centreline distance <= the snap's release tolerance (else 5 mm).
            rigid = next((b for b in (d.get("bodies") or []) if b != sp.get("capsule")
                          and not str(b).startswith(str(sp.get("path")) + "/")), None)
            segs = self._links(sp["path"]) if sp.get("path") else []
            C = np.array([self.pose(s_)[0] for s_ in segs]) if len(segs) >= 3 else None
            step = float(np.median(np.linalg.norm(np.diff(C, axis=0), axis=1))) if C is not None else 0.0
            # only a CLOSED rope (a ring / band: its first and last capsules adjacent): an open cord's end capsule
            # keeps the pose_only reading below (b1c4600e's cord plugs: rel_pose is that capsule's mated pose)
            if C is not None and rigid is not None and float(np.linalg.norm(C[0] - C[-1])) <= 1.5 * step:
                pa, qa = self.pose(rigid)
                A = np.asarray(sp["anchors_in_body_m"], float)
                Aw = A @ qmat(qa).T + pa
                P0, P1 = C, np.roll(C, -1, axis=0)
                seg = P1 - P0
                L2 = np.maximum((seg * seg).sum(axis=1), 1e-12)
                t = np.clip((((Aw[:, None, :] - P0[None]) * seg[None]).sum(axis=2)) / L2[None], 0.0, 1.0)
                near = P0[None] + t[..., None] * seg[None]
                dist = np.linalg.norm(Aw[:, None, :] - near, axis=2).min(axis=1)
                tol = float(((d.get("triggers") or {}).get(typ) or {}).get("release_pos_tol_m") or POS_TOL_M)
                mated = (d.get("break") or {}).get("from_state") or states[0]
                other = next(x for x in states if x != mated)
                det = {"type": typ, "mode": "rope_patch (ring: anchors on its centreline)", "rigid": rigid,
                       "anchors": len(A), "max_anchor_dist_m": round(float(dist.max()), 5),
                       "mean_anchor_dist_m": round(float(dist.mean()), 5), "tol_m": tol}
                return (mated if float(dist.max()) <= tol else other), det
        soft = (params.get("soft") or {}).get("attachment")
        if not soft and params.get("attachments") and typ == "stick":  # r3 2026-11-13: a seal's attachments hold its strips on the lips (always on); its state is its joints
            # a stick's bonds as an attachment prim (2cfc8bb3: /root/Mechanisms/tape_left_bond/bonds)
            att = params["attachments"]
            soft = att[0] if isinstance(att, list) and att and isinstance(att[0], str) else \
                (att[0].get("path") if isinstance(att, list) and att and isinstance(att[0], dict) else None)
        if soft or not rp or len(d.get("bodies") or []) < 2:
            # no rigid mated pose to test (a seal / stick holding a deformable, or no rel_pose): the state is the one
            # whose joints are all enabled and unbroken (a joined state also needs its soft attachment on); else
            # the state with no joints.
            joined = [s for s, info in (d.get("states") or {}).items() if info.get("joints")
                      and all(self._joint_enabled(j) is True and j not in self.broken_joints for j in info["joints"])]
            det = {"type": typ, "mode": "enabled_joints", "enabled_states": joined}
            if soft:
                att = self.stage.GetPrimAtPath(soft)
                on = att.GetAttribute("omniphysics:attachmentEnabled") if att else None
                det["soft_attachment_enabled"] = bool(on.Get()) if on else None
            if len(joined) > 1:
                raise Unmeasurable(f"mechanism {name}: several states enabled at once {joined}")
            if joined:
                return joined[0], det
            brk = d.get("break") or {}
            if soft:
                # the attachment IS the joint (019fea0b's membrane_seat: no state has joints): on -> the mated
                # state (break.from_state), off -> the state it breaks to
                if det.get("soft_attachment_enabled") is None:
                    raise Unmeasurable(f"mechanism {name}: soft attachment {soft} has no attachmentEnabled")
                mated = brk.get("from_state") or states[0]
                other = brk.get("to_state") or next((x for x in states if x != mated), None)
                det["mode"] = "soft_attachment_enabled"
                return (mated if det["soft_attachment_enabled"] else other), det
            free = [s for s, info in (d.get("states") or {}).items() if not info.get("joints")]
            if len(free) != 1:
                # several joint-free states: which one holds cannot be read from joints (no guessing)
                raise Unmeasurable(f"mechanism {name}: no state enabled and {len(free)} joint-free states {free}")
            return free[0], det
        p, q = self._rel(d)
        p_ref, q_ref = np.asarray(rp["p"], float), np.asarray(rp["q"], float)
        err_p, err_r = float(np.linalg.norm(p - p_ref)), qangle(q, q_ref)
        enabled = {s: [self._joint_enabled(j) for j in (info.get("joints") or [])] for s, info in (d.get("states") or {}).items()}
        on = {s: bool(v) and all(x is True for x in v) and not any(j in self.broken_joints for j in d["states"][s]["joints"])
              for s, v in enabled.items()}
        det = {"type": typ, "pos_err_m": round(err_p, 5), "rot_err_deg": round(math.degrees(err_r), 3),
               "joints_enabled": {s: v for s, v in enabled.items() if v}}
        if typ == "screw":
            axis = np.asarray(params.get("axis") or [0, 0, 1], float)
            axis /= np.linalg.norm(axis)
            off = p - p_ref
            ax = float(off @ axis)
            lateral = float(np.linalg.norm(off - ax * axis))
            tilt = math.acos(max(-1.0, min(1.0, float((qmat(qmul(q, qconj(q_ref))) @ axis) @ axis))))
            det.update(axial_m=round(ax, 5), lateral_m=round(lateral, 5), tilt_deg=round(math.degrees(tilt), 3))
            tl = float(params.get("thread_len_m") or 0.0)
            if on.get("seated") and err_p <= POS_TOL_M and tilt <= ROT_TOL_RAD:  # spin about the screw axis is free
                return "seated", det
            if on.get("seated"):
                # the weld PhysX holds: its own frames coincide (019fdb5a: rel_pose disagrees with the exported weld,
                # 0.11 m lateral, while the screw sits still in its seat)
                try:
                    jp, jr = self._joint_frame_error(d["states"]["seated"]["joints"][0])
                    det["joint_frame_err"] = [round(jp, 5), round(math.degrees(jr), 3)]
                    if jp <= POS_TOL_M:
                        return "seated", det
                except Exception:  # noqa: BLE001
                    pass
            if on.get("threaded") and lateral <= POS_TOL_M and tilt <= ROT_TOL_RAD and abs(ax) <= tl + POS_TOL_M:
                return "threaded", det
            return ("loose" if "loose" in states else states[-1]), det
        if len(states) != 2:
            raise Unmeasurable(f"mechanism {name}: type {typ!r} with states {states} not handled")
        joined, free = states[0], states[-1]
        if not any((d["states"][x].get("joints")) for x in states):
            # no joints in either state and no attachment (b1c4600e's cord plugs): the pose alone decides --
            # mated (break.from_state, else the first state) iff within 5 mm / 5 deg of rel_pose
            mated = (d.get("break") or {}).get("from_state") or states[0]
            other = next(x for x in states if x != mated)
            rp_ = rope_patch(self.stage, d)
            if rp_ is not None:
                # a rod's patch (params.soft kind rope): rel_pose is the held nodes' centroid with the WORLD's axes, not
                # the capsule's pose -- compare the held nodes with their anchors in the rigid body's frame (centre
                # within 5 mm, best-fit turn within 5 deg; the runtime's trigger is per patch the same way). A rod plug
                # joint formed for a plugged goal (level1, <scope>/<mated>_0) that PhysX broke reads unplugged.
                pr, qr = self.pose(rp_["rigid"]) if rp_["rigid"] and rp_["rigid"] != "/root" else (np.zeros(3), np.array([0, 0, 0, 1.0]))
                pc, qc = self.pose(rp_["capsule"])
                X = rp_["local"] @ qmat(qc).T + pc
                Xb = (X - pr) @ qmat(qr)
                ce, turn = patch_fit(Xb, rp_["anchors"])
                ins = np.asarray((d.get("params") or {}).get("insert_axis") or [0, 0, 0], float)
                off = Xb.mean(axis=0) - rp_["anchors"].mean(axis=0)
                det.update(mode="rope_patch (held nodes vs anchors)", nodes=rp_["nodes"], centre_err_m=round(ce, 5),
                           turn_deg=round(math.degrees(turn), 3))
                if np.linalg.norm(ins) > 0:
                    ins = ins / np.linalg.norm(ins)
                    det.update(axial_m=round(float(off @ ins), 5), lateral_m=round(float(np.linalg.norm(off - (off @ ins) * ins)), 5))
                jp = rp_.get("joint") or f"/root/Mechanisms/{name}/{mated}_0"
                if self._joint_enabled(jp) is not None:
                    det["plug_joint"] = {"path": jp, "enabled": self._joint_enabled(jp), "broken": jp in self.broken_joints}
                    if jp in self.broken_joints or self._joint_enabled(jp) is False:
                        return other, det
                return (mated if ce <= POS_TOL_M and turn <= ROT_TOL_RAD else other), det
            det["mode"] = "pose_only (no joints, no attachment)"
            return (mated if err_p <= POS_TOL_M and err_r <= ROT_TOL_RAD else other), det
        if not (d["states"][joined].get("joints")):
            joined, free = free, joined
        ok = on.get(joined) and err_p <= POS_TOL_M and err_r <= ROT_TOL_RAD
        if not ok and on.get(joined):
            # the weld PhysX actually holds: its own two frames coincide (019fd6d4: the exported localRot0 is ~6 deg
            # off params.rel_pose, so a held pin reads 5.7 deg from rel_pose)
            try:
                jerr = self._joint_frame_error(d["states"][joined]["joints"][0])
                det["joint_frame_err"] = [round(jerr[0], 5), round(math.degrees(jerr[1]), 3)]
                ok = jerr[0] <= POS_TOL_M and jerr[1] <= ROT_TOL_RAD
            except Exception:  # noqa: BLE001
                pass
        return (joined if ok else free), det

    def _band_state(self, name, d, args):
        """A ``band`` descriptor (exporter _band_descriptor, schema rss-mechanism/1, f7e 2026-11-14): a closed rod --
        rubber band / O-ring -- whose state is MEASURED, never driven. Port of the twin adapter
        ``twin/measurements.py band_metrics(sim, a, b)`` (8b05e381): the loop = params.nodes (rod nodes in their
        capsules' local frames, through the capsules' live poses, in loop order, closed last -> first);
        strain = loop length / params.natural_length_m - 1. b's leaves = connected components of its deformable
        mesh (faces sharing vertices; else b's collision points as one leaf); per leaf: axis = first principal
        direction, root = centre + axis * min projection, enclosed = robosimstudio_materials.rod.band
        ``encircles(P, root, axis, hi - lo)``, turns = |loop_winding|. bound iff mean(enclosed) >=
        params.bound.enclosed_fraction_min (0.999) and strain >= params.bound.strain_min (0.003); else loose."""
        prm = d.get("params") or {}
        nodes = prm.get("nodes") or []
        if len(nodes) < 3:
            raise Unmeasurable(f"band {name}: descriptor has {len(nodes)} nodes")
        b = args.get("b")
        if not b:
            raise Unmeasurable(f"band {name}: no b (the thing it must bind)")
        P = []
        for cap, loc in nodes:
            body = cap if cap in self.rigid else next((r for r in self.rigid if r.endswith("/" + str(cap).lstrip("/"))), None)
            if body is None:
                raise Unmeasurable(f"band {name}: node capsule {cap!r} is not a rigid body on the stage")
            pc, qc = self.pose(body)
            P.append(qmat(qc) @ np.asarray(loc, float) + pc)
        P = np.asarray(P)
        length = float(np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1).sum())
        natural = float(prm.get("natural_length_m") or 0.0)
        if natural <= 0:
            raise Unmeasurable(f"band {name}: no natural_length_m")
        strain = length / natural - 1.0
        leaves, how = [], "deformable_components"
        pts_prim = self._deformable_or_none(b)
        if pts_prim is not None:
            X = self.deform_points(pts_prim)
            prim = self.stage.GetPrimAtPath(pts_prim)
            fvi = prim.GetAttribute("faceVertexIndices").Get() if prim.HasAttribute("faceVertexIndices") else None
            fvc = prim.GetAttribute("faceVertexCounts").Get() if prim.HasAttribute("faceVertexCounts") else None
            parent = np.arange(len(X))

            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i
            if fvi is not None and fvc is not None:
                idx = np.asarray(fvi, int)
                k = 0
                for n in np.asarray(fvc, int):
                    f = idx[k:k + n]
                    k += n
                    r0 = find(int(f[0]))
                    for v in f[1:]:
                        rv = find(int(v))
                        if rv != r0:
                            parent[rv] = r0
            else:
                how = "deformable_points (no faces: one leaf)"
                parent[:] = 0
            roots = np.array([find(i) for i in range(len(X))])
            leaves = [X[roots == r] for r in np.unique(roots)]
        else:
            how = "collision_points (one leaf)"
            leaves = [np.asarray(self.points(b, full=True), float)]
        enclosed, turns = [], []
        for L in leaves:
            if len(L) < 2:
                continue
            c = L.mean(axis=0)
            _, _, vt = np.linalg.svd(L - c, full_matrices=False)
            ax = vt[0] / np.linalg.norm(vt[0])
            pr = (L - c) @ ax
            lo, hi = float(pr.min()), float(pr.max())
            root = c + ax * lo
            t, enc = _band_encircles(P, root, ax, hi - lo)
            enclosed.append(enc)
            turns.append(abs(t))
        frac = float(np.mean(enclosed)) if enclosed else 0.0
        bd = prm.get("bound") or {}
        fmin = float(bd.get("enclosed_fraction_min", 0.999))
        smin = float(bd.get("strain_min", 0.003))
        states = list(d.get("states") or {})
        bound_name = "bound" if "bound" in states or not states else states[0]
        loose_name = "loose" if "loose" in states or not states else next(x for x in states if x != bound_name)
        st = bound_name if (frac >= fmin and strain >= smin) else loose_name
        return st, {"type": "band", "mode": "measured (twin band_metrics port)", "leaves_from": how,
                    "enclosed_fraction": round(frac, 4), "leaf_count": len(enclosed),
                    "minimum_winding": round(min(turns, default=0.0), 4), "length_m": round(length, 5),
                    "natural_length_m": round(natural, 5), "strain": round(strain, 5),
                    "enclosed_fraction_min": fmin, "strain_min": smin}

    def _encircles(self, a, b, args):
        """robosimstudio_materials.rod.band ``loop_winding`` / ``encircles``: the closed band's segment chain (in
        order) winds round b's axis line -- turns = sum of the angles its segments subtend about the axis / 2 pi,
        the closing segment included -- and at least half a turn is made within b's extent along the axis (the
        band is ON b, not hanging past its end). b: an object (its current collision AABB) or a region (its box in its
        frame's pose); the axis runs through the box centre along ``axis`` (x / y / z or a vector; default z).
        Value: |turns|, or the encircles boolean when the check compares with true/false."""
        if not self.is_family(a):
            raise Unmeasurable(f"encircles: {a!r} is not a rod / chain of links (a band)")
        pts = self.link_origins(a)
        ax = args.get("axis", "z")
        if ax == "auto":
            # the band's own plane normal (its points' least-variance direction): a band round a stack lying on its
            # side wraps a horizontal axis (8b05e381's bundles)
            _, _, vt = np.linalg.svd(pts - pts.mean(axis=0), full_matrices=False)
            d = vt[-1]
        else:
            d = np.eye(3)["xyz".index(ax)] if isinstance(ax, str) and ax in ("x", "y", "z") else np.asarray(ax, float)
        d = d / np.linalg.norm(d)
        reg = (self.info.get("regions") or {}).get(b) if isinstance(b, str) else (b if isinstance(b, dict) else None)
        rf = self.region_frame(reg) if reg is not None else None
        if rf is not None:
            llo, lhi, fp, fq = rf
            R = qmat(fq)
            corners = np.array([[x, y, z] for x in (llo[0], lhi[0]) for y in (llo[1], lhi[1]) for z in (llo[2], lhi[2])])
            world = corners @ R.T + fp
            lo, hi = world.min(axis=0), world.max(axis=0)
        elif reg is not None:
            lo, hi, _ = self.box(b)
        else:
            lo, hi = self.aabb(b)
        c = (lo + hi) / 2
        extent = float(np.abs(hi - lo) @ np.abs(d))
        root = c - d * (extent / 2)
        u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        rel = pts - root
        ang = np.arctan2(rel @ v, rel @ u)
        delta = np.diff(np.concatenate([ang, ang[:1]]))
        sub = np.arctan2(np.sin(delta), np.cos(delta))
        turns = float(sub.sum() / (2 * math.pi))
        along = rel @ d
        middle = 0.5 * (along + np.roll(along, -1))
        if extent < 1e-3:
            # b has no extent along the axis here (a name resolved to a point: 8b05e381's bundles): RSS's length=None,
            # the turns round the whole line
            enc = abs(turns) >= 0.5
        else:
            # a band rests a few mm past the thing's own extent (on the table under a sheet stack: 8b05e381's bundle bands
            # sit 2 mm below the cards): ENCIRCLE_MARGIN_M of slack at each end
            # (bottom only: a band lying flat ON TOP of a stack sits just above it and must not count)
            lo_m = -ENCIRCLE_MARGIN_M if float(d[2]) >= 0 else 0.0
            hi_m = ENCIRCLE_MARGIN_M if float(d[2]) < 0 else 0.0
            on = (middle >= lo_m) & (middle <= extent + hi_m)
            enc = abs(turns) >= 0.5 and abs(float(sub[on].sum())) >= math.pi
        det = {"turns": round(turns, 4), "encircles": bool(enc), "n_links": len(pts),
               "axis_root": [round(x, 4) for x in root], "axis_length": round(extent, 4)}
        if isinstance(self._cur_value, bool):
            return enc, det
        return abs(turns) if enc else 0.0, det

    def _joint_frame_error(self, jpath):
        """(position m, rotation rad) between a joint's frame 0 (on body0) and frame 1 (on body1), as posed now."""
        from pxr import UsdPhysics

        j = UsdPhysics.Joint(self.stage.GetPrimAtPath(jpath))
        def frame(rel, pos, rot):
            t = rel.GetTargets()
            body = str(t[0]) if t else ""
            bp, bq = self.pose(body) if body else (np.zeros(3), np.array([0, 0, 0, 1.0]))
            p, r = pos.Get(), rot.Get()
            lp = np.array([float(v) for v in p]) if p is not None else np.zeros(3)
            lq = np.array([*map(float, r.GetImaginary()), float(r.GetReal())]) if r is not None else np.array([0, 0, 0, 1.0])
            return pose_mul((bp, bq), (lp, lq))
        p0, q0 = frame(j.GetBody0Rel(), j.GetLocalPos0Attr(), j.GetLocalRot0Attr())
        p1, q1 = frame(j.GetBody1Rel(), j.GetLocalPos1Attr(), j.GetLocalRot1Attr())
        return float(np.linalg.norm(p0 - p1)), qangle(q0, q1)

    # -------------------------------------------------------------------------------- joints / robot
    def joint_prim(self, a, joint):
        """A joint's prim path from a full prim path, a manifest ``joints`` key, or a short name.

        A short name must be unique -- within thing ``a`` when given (joints under a's prims / their common
        articulation root) -- else this refuses (Unmeasurable) rather than pick one: several articulations often
        share a joint name (base/hinge, base_2/hinge, base_3/hinge).
        """
        from pxr import UsdPhysics

        joints = self.manifest.get("joints") or {}
        self._joint_scope_root = None
        if isinstance(joint, str) and joint.startswith("/") and self.stage.GetPrimAtPath(joint):
            return joint
        if a and isinstance(joint, str):
            # first: a joint of that name (or the exporter's <name>_<N>) under a's own prims -- two copies of one
            # asset share joint names and the manifest maps the name to only one of them (GX011115)
            import re

            try:
                parts = self.parts_of(a)
                scope = os.path.commonpath(parts) if len(parts) > 1 else parts[0]
                pat = re.compile(r"^" + re.escape(joint) + r"(_\d+)?$")
                # within a's articulation only, the exporter's decorated names too (019fee26:
                # joint_active_carton_flap_hinge for joint 'flap' of active_carton)
                pat_root = re.compile(r"^(joint_)?(" + re.escape(str(a)) + r"_)?" + re.escape(joint) + r"(_hinge|_joint|_slide)?(_\d+)?$")
                # a's own prims, then the articulation root that holds them (019fd7c0: the carton's flap joints are
                # its SIBLINGS under /root/Robots/Asset, and the manifest maps the bare name to another carton's)
                roots = [r for r in (self.manifest.get("articulations") or []) if scope == r or scope.startswith(r + "/")]
                for sc_, pt in [(scope, pat)] + [(r, pat) for r in roots[:1]] + [(r, pat_root) for r in roots[:1]]:
                    mine = [str(p.GetPath()) for p in self.stage.Traverse() if p.IsA(UsdPhysics.Joint)
                            and str(p.GetPath()).startswith(sc_ + "/") and pt.match(p.GetName())]
                    if len(mine) == 1:
                        return mine[0]
                    if len(mine) > 1:
                        raise Unmeasurable(f"joint {joint!r} of {a!r}: several under {sc_} {mine[:4]}")
                if roots:
                    self._joint_scope_root = roots[0]
            except Unmeasurable as exc:
                if "several under" in str(exc):
                    raise
        if joint in joints:
            return joints[joint]
        cands = sorted({v for k, v in joints.items() if k.split("/")[-1] == joint})
        root = getattr(self, "_joint_scope_root", None) if a else None
        self._joint_scope_root = None
        if root and cands and not any(c.startswith(root + "/") for c in cands):
            # the only candidates belong to ANOTHER articulation than a's: never read a namesake's joint
            raise Unmeasurable(f"joint {joint!r} of {a!r}: none under its articulation {root} "
                               f"(manifest name maps to {cands[:2]})")
        cands += sorted({str(p.GetPath()) for p in self.stage.Traverse()
                         if p.GetName() == joint and p.IsA(UsdPhysics.Joint)} - set(cands))
        if a and len(cands) > 1:
            try:
                parts = self.parts_of(a)
                # the most specific scope that holds any of them: a's own prim(s), else their common parent
                for scope in ([os.path.commonpath(parts)] if len(parts) > 1 else [parts[0], parts[0].rsplit("/", 1)[0]]):
                    mine = [c for c in cands if c.startswith(scope + "/")]
                    if mine:
                        cands = mine
                        break
            except Unmeasurable:
                pass
        if not cands and a and isinstance(joint, str):
            # a scene-local joint name: the export prefixes it with its owner (Video_pitchshift: hinge ->
            # electrical_door_hinge / tool_lid_hinge). <a>_<joint> anywhere, else a joint ending in _<joint> under
            # a's prims / articulation, else a manifest joints key ending in <a>/<joint> or <a>_<joint>.
            alljoints = [str(p.GetPath()) for p in self.stage.Traverse() if p.IsA(UsdPhysics.Joint)]
            cands = [j for j in alljoints if j.rsplit("/", 1)[-1] == f"{a}_{joint}"]
            if not cands:
                try:
                    parts = self.parts_of(a)
                    scopes = [os.path.commonpath(parts)] if len(parts) > 1 else [parts[0], parts[0].rsplit("/", 1)[0]]
                except Unmeasurable:
                    scopes = []
                for scope in scopes:
                    cands = [j for j in alljoints if j.startswith(scope + "/") and j.rsplit("/", 1)[-1].endswith("_" + joint)]
                    if cands:
                        break
            if not cands:
                cands = sorted({v for k, v in joints.items() if k.endswith(f"{a}/{joint}") or k.endswith(f"{a}_{joint}")})
        if not cands and a and isinstance(joint, str):
            # an RSS handle key vs the asset's joint name (019fe16f: 'top_flap' -> joint_<box>_top_fold): a joint under
            # a's articulation whose name has every non-generic token of the key
            generic = {"flap", "hinge", "joint", "fold", "axis"}
            toks = [t for t in joint.lower().split("_") if t and t not in generic]
            try:
                parts = self.parts_of(a)
                scope = os.path.commonpath(parts) if len(parts) > 1 else parts[0]
                mine = [str(p.GetPath()) for p in self.stage.Traverse() if p.IsA(UsdPhysics.Joint)
                        and str(p.GetPath()).startswith(scope.rsplit("/", 1)[0] if scope.count("/") > 3 else scope)]
                tok_hits = [j for j in mine if toks and all(t in j.rsplit("/", 1)[-1].lower().split("_") for t in toks)
                            and (not a or a.lower() in j.lower() or j.startswith(scope + "/"))]
                if len(tok_hits) == 1:
                    cands = tok_hits
            except Unmeasurable:
                pass
        if not cands:
            raise Unmeasurable(f"joint {joint!r} not found")
        if len(cands) > 1:
            raise Unmeasurable(f"joint name {joint!r} is ambiguous ({cands}); give its full prim path")
        return cands[0]

    def joint_key(self, path):
        lr = self._export_mod("latch_runtime")
        return lr._Key(self.stage, path, 0.0, 0.0)

    def joint_position(self, a, joint):
        path = self.joint_prim(a, joint)
        key = self.joint_key(path)
        q = key.coordinate(lambda p: tuple(map(lambda x: [float(v) for v in x], self.pose(p))))
        if not key.revolute:
            return q, {"joint": path, "kind": "prismatic"}
        q = math.radians(q)
        # the pose-derived angle is wrapped to (-pi, pi]; a hinge travelling past +-180 deg (7af68b32's 270 deg
        # flaps) is unwrapped continuously, starting from the joint's authored state (the goal's value) or 0
        self._unwrap = getattr(self, "_unwrap", {})
        ref = self._unwrap.get(path)
        if ref is None:
            st = self.stage.GetPrimAtPath(path).GetAttribute("state:angular:physics:position")
            ref = math.radians(float(st.Get())) if st and st.Get() is not None else 0.0
        q = q + 2 * math.pi * round((ref - q) / (2 * math.pi))
        self._unwrap[path] = q
        return q, {"joint": path, "kind": "revolute", "unwrapped_from": round(ref, 4)}

    def tcps(self):
        out = {}
        for arm in self.manifest.get("articulations") or []:
            links = sorted(b for b in self.rigid if b.startswith(arm + "/"))
            fingers = [b for b in links if "finger" in b.rsplit("/", 1)[-1]]
            if not fingers and "arm" not in arm.rsplit("/", 1)[-1]:
                continue  # an articulated OBJECT (a box, a leg exerciser) exported as an articulation: not a hand
            if len(fingers) >= 2:
                out[arm] = np.mean([self.pose(f)[0] for f in fingers[:2]], axis=0)
            elif links:
                out[arm] = self.pose(links[-1])[0]
        return out

    # -------------------------------------------------------------------------------- measure
    def measure(self, check: dict) -> dict:
        m, args = check.get("measure"), check.get("args") or {}
        # Level 1 is a goal-state test: history conditions (a prior lift, the robot's contact sequence, which
        # actor/arm) cannot be shown without a manipulation run. The FINAL-STATE part is measured and the history
        # args are recorded as deferred to Level 2 (coordinator decision 2026-11-12).
        deferred = sorted(k for k in args if k in HISTORY_ARGS)
        if m == "joint_cycles" and args.get("history") == "count_over_episode":
            deferred = sorted(set(deferred) | {"history"})  # a count over the whole manipulation: Level 2
        if m == "wiped_with":
            deferred = sorted(set(deferred) | {"sweep"})  # a sweep over the run: Level 2
        if m == "distance" and any(w in str(args.get("metric", "")) for w in ("contact", "coverage", "trace")):
            # a contact-trace coverage metric (GX011062's scribed lines: directed_hausdorff_contact_coverage) is
            # history -- what the tool tip swept over the episode: Level 2 (fixer 4's proposal, 2026-11-13)
            return {"value": None, "pass": None, "detail": {"history_deferred": sorted(set(deferred) | {"contact_trace"}),
                                                            "metric": args.get("metric")}}
        if deferred:
            args = {k: v for k, v in args.items() if k not in HISTORY_ARGS}
            if m == "hands_clear" and args.get("a") == self.robot and args.get("b"):
                args = {**args, "a": args["b"], "b": self.robot}  # the part, against the hands
        op, target = check.get("op"), check.get("value")
        self._units = check.get("units")
        self._cur_value = check.get("value")
        # restatements of the default, not new meaning: dropped (2026-11-13 arg scan); anything else is refused below
        if m == "upright" and "absolute" in args and "unsigned" not in args:
            args = {**{k: v for k, v in args.items() if k != "absolute"}, "unsigned": args["absolute"]}
        if m == "upright" and "reference_axis" in args and "world_axis" not in args and not args.get("b"):
            args = {**{k: v for k, v in args.items() if k != "reference_axis"}, "world_axis": args["reference_axis"]}
        if m == "upright" and args.get("relative_axis_angle") is True and args.get("b") \
                and str(check.get("units") or "").lower() in ("rad", "deg", "degree", "degrees"):
            # the angle between a's axis_a and b's axis_b IS the rad/deg branch (GX011415): a restatement
            args = {k: v for k, v in args.items() if k != "relative_axis_angle"}
        reg = args.get("region")
        if m == "containment" and isinstance(reg, dict) and str(reg.get("type", "")).lower() == "cylinder" \
                and "radius_m" in reg and not any(k in args for k in ("radius", "radius_b")):
            # a cylinder region in b's body frame (EM1-0369: a camera on a round plate) -> the cylinder containment
            args = {**{k: v for k, v in args.items() if k != "region"}, "radius": reg["radius_m"],
                    "z_min": reg.get("z_min_m", reg.get("z_min")), "z_max": reg.get("z_max_m", reg.get("z_max"))}
        if m == "distance" and args.get("point") in ("body_origin", "origin"):
            args = {k: v for k, v in args.items() if k != "point"}  # EM1-0369: origin-to-origin is the default
        if m == "height" and args.get("frame") == "work_surface" and not args.get("b"):
            args = {k: v for k, v in args.items() if k != "frame"}  # t0135: height above the work surface (default)
        if m == "height" and args.get("frame") == "world" and not args.get("b"):
            # an explicit WORLD z (07fba252: 0.745 just under a 0.75 table is ambiguous for the threshold rule)
            args = {**{k: v for k, v in args.items() if k != "frame"}, "_world_z": True}
        try:
            bad = unknown_args(m, args) + unknown_region_keys(args)
            if bad:
                raise Unmeasurable(f"{m} args {bad} are not read by this measure (refused, never ignored: the check "
                                   f"would pass with another meaning); it reads {sorted(MEASURE_ARGS[m])}")
            if m == "containment" and args.get("particle_set") is not None and (
                    not isinstance(args.get("a"), str) or self.deformable_of(args["a"]) is None):
                # only the deformable branch reads particle_set: elsewhere it would be dropped (psbug 2026-11-20)
                raise Unmeasurable(f"containment particle_set={args['particle_set']!r}: {args.get('a')!r} is not a deformable")
            self._check_name_collapse(args)
            value, detail = self._value(m, args)
            hist = args.get("history")
            if m == "wiped_with":
                return {"value": None, "pass": None, "detail": {**(detail or {}), "coverage": value,
                                                                "history_deferred": deferred}}
            if m == "joint_cycles" and hist == "count_over_episode":
                # counted (detail.count) but judged in Level 2: no pass / fail on a goal state
                return {"value": None, "pass": None, "detail": {**(detail or {}), "count": value,
                                                                "history_deferred": deferred}}
            if hist and value is not None and not isinstance(value, str):
                try:
                    value, detail = self._history(check, hist, float(value), detail)
                except _HistoryDeferred:
                    # a history Level 1 cannot show (2026-11-13: ever_held, GX011187's modes): pending for Level 2
                    return {"value": None, "pass": None,
                            "detail": {**(detail or {}), "final_state_value": round(float(value), 6),
                                       "history_deferred": sorted(set(deferred) | {"history:" + str(hist)})}}
        except Unmeasurable as exc:
            return {"value": None, "pass": None, "detail": {"unmeasurable": str(exc), **({"history_deferred": deferred}
                                                                                       if deferred else {})}}
        except Exception as exc:  # noqa: BLE001
            return {"value": None, "pass": None, "detail": {"unmeasurable": f"{type(exc).__name__}: {exc}"}}
        if deferred:
            detail = {**(detail or {}), "history_deferred": deferred}
        if value is None:
            return {"value": None, "pass": None, "detail": detail}
        ok = compare(value, op, target)
        if ok and set(deferred) & TEMPORAL_HISTORY_ARGS:
            # a sequence / contact / prior-lift condition is history: the final state passing is not the check passing
            # (2026-11-13: EM1-0405's after_contact_sequence, 019fe9be's [pressed, released] x2 read as met at the
            # start). Pending for Level 2; a final state that FAILS still fails.
            detail = {**detail, "final_state_pass": True, "history_pending": True}
            ok = None
        return {"value": value if isinstance(value, str) else round(float(value), 6), "pass": ok, "detail": detail}

    @staticmethod
    def _pick_compartment(comps, fp, fq, view_right, ordinal=1, tie_m=0.005):
        """(index, left-to-right order, projections): body-frame compartment box centres through the container's pose
        (fp, fq), projected on the viewer's right; ordinal 1 = leftmost, or "middle" of an odd count. Two neighbours
        within tie_m (the container pointing along the view axis): unmeasurable, never a guess."""
        R = qmat(fq)
        vr = np.asarray(view_right, float)
        vr = vr / (np.linalg.norm(vr) or 1.0)
        proj = []
        for c in comps:
            xy = c["xy_ranges"]
            z = c.get("z_range", (0.0, 0.15))
            ctr = np.array([(xy[0] + xy[2]) / 2, (xy[1] + xy[3]) / 2, (min(z) + max(z)) / 2], float)
            proj.append(float((R @ ctr + np.asarray(fp, float)) @ vr))
        order = sorted(range(len(comps)), key=lambda i: proj[i])
        gaps = [proj[order[k + 1]] - proj[order[k]] for k in range(len(order) - 1)]
        if gaps and min(gaps) < tie_m:
            raise Unmeasurable(f"compartment order ambiguous: neighbouring centres {min(gaps) * 1000:.1f} mm apart "
                               "along the view (the container points along the view axis)")
        if ordinal == "middle":
            if len(order) % 2 == 0:
                raise Unmeasurable("compartment ordinal 'middle' needs an odd count")
            k = len(order) // 2
        else:
            k = int(ordinal) - 1
            if not 0 <= k < len(order):
                raise Unmeasurable(f"compartment ordinal {ordinal} out of 1..{len(order)}")
        return order[k], order, proj

    def _volume_samples(self, a, per_axis=14):
        """points filling a rigid thing's colliders: a per_axis^3 grid over each collider's box, kept where it lies
        inside that collider's convex hull (PhysX collides convex pieces), world frame at the live pose"""
        from scipy.spatial import Delaunay

        own = self.parts_of(a)
        out = []
        for c in self.colliders:
            if not any(c == r or c.startswith(r + "/") for r in own):
                continue
            try:
                frame, allp, _ = self._collider_points_local(c)
                p, q = self.pose(frame)
            except Exception:  # noqa: BLE001
                continue
            w = np.asarray(allp, float) @ qmat(q).T + p
            if len(w) < 4:
                continue
            lo, hi = w.min(axis=0), w.max(axis=0)
            g = np.stack(np.meshgrid(*[np.linspace(lo[k], hi[k], per_axis) for k in range(3)], indexing="ij"), -1)
            g = g.reshape(-1, 3)
            try:
                tri = Delaunay(w)
                g = g[tri.find_simplex(g) >= 0]
            except Exception:  # noqa: BLE001  (flat / degenerate collider: its box samples)
                pass
            out.append(g)
        if not out:
            raise Unmeasurable(f"volume of {a!r}: no colliders")
        return np.concatenate(out)

    def _articulation_tie(self, name, out):
        """A pose-map name whose body tied (twin_info: "ambiguous ... next at 0.00 mm") between links of ONE
        articulation that share its origin -- raw_df2bca's clips: upper and lower links at the same point, the pick
        arbitrary -- is that articulation as a whole: their common parent prim (fixer 6b 2026-11-14), so posing it
        moves the clip and its origin is the clip's."""
        notes = (self.info.get("pose_map_issues") or {}).get(name) or []
        if len(out) != 1 or not any("ambiguous" in str(n) for n in notes):
            return out
        p = out[0]
        parent = p.rsplit("/", 1)[0]
        if not parent or parent.count("/") < 2:
            return out
        sibs = [r for r in self.rigid if r.startswith(parent + "/") and r != p]
        if not sibs:
            return out
        try:
            p0 = np.asarray(self.usd_pose(p)[0], float)
            tied = [r for r in sibs if np.linalg.norm(np.asarray(self.usd_pose(r)[0], float) - p0) <= 2e-3]
        except Exception:  # noqa: BLE001
            return out
        if not tied:
            return out
        self._kind[name] = "pose_map_articulation"
        return [parent]

    def _approximation(self, c):
        """the collider prim's physics:approximation token ('' when none or no stage)"""
        try:
            at = self.stage.GetPrimAtPath(c).GetAttribute("physics:approximation")
            return str(at.Get()) if at and at.Get() is not None else ""
        except Exception:  # noqa: BLE001
            return ""

    def _support_under(self, a, gap_m, pen_m=0.003, near_m=0.4):
        """What a rests on: the collider (not a's own) whose top under a's xy footprint is within [-pen_m, gap_m] of
        a's lowest point (live poses). {"body", "gap_m"} or {"body": None, "nearest_gap_m"}."""
        own = set(self.parts_of(a))
        ap = self.points(a, full=True)
        lo, hi = ap.min(axis=0), ap.max(axis=0)
        bottom = float(lo[2])
        best, hull = None, None
        for c in self.colliders:
            if any(c == r or c.startswith(r + "/") for r in own):
                continue
            try:
                frame, allp, _ = self._collider_points_local(c)
                p, q = self.pose(frame)
            except Exception:  # noqa: BLE001
                continue
            if float(np.linalg.norm(np.asarray(p) - (lo + hi) / 2)) > near_m + 1.0:
                continue
            w = allp @ qmat(q).T + p
            under = w[(w[:, 0] >= lo[0]) & (w[:, 0] <= hi[0]) & (w[:, 1] >= lo[1]) & (w[:, 1] <= hi[1])
                      & (w[:, 2] <= bottom + pen_m)]
            if not len(under):
                # a collider with no vertex under the footprint (a box larger than it; a container whose floor
                # triangles span it -- 20747e74's basket, its rim above the box bottom): the span of its vertices
                # at or below the box bottom must cover the footprint; its top is then their highest
                low = w[w[:, 2] <= bottom + pen_m]
                if not len(low):
                    continue
                cmin, cmax = low.min(axis=0), low.max(axis=0)
                if cmin[0] <= lo[0] and cmax[0] >= hi[0] and cmin[1] <= lo[1] and cmax[1] >= hi[1]:
                    top = float(cmax[2])
                elif cmin[0] <= hi[0] and cmax[0] >= lo[0] and cmin[1] <= hi[1] and cmax[1] >= lo[1] \
                        and w[:, 2].max() <= bottom + pen_m:
                    top = float(cmax[2])  # the old rule: a whole collider below the bottom overlapping the footprint
                else:
                    continue
            else:
                top = float(under[:, 2].max())
            g = bottom - top
            # a convex-DECOMPOSED collider (a basket's concave floor) collides as hulls that sit up to ~1 cm above
            # its authored mesh vertices: its gap may be that much larger (20747e74: stable boxes 5.4-10.8 mm
            # over the basket's floor vertices)
            if best is None or abs(g) < abs(best[1]):
                best = (c, g)
            if -pen_m <= g <= gap_m + HULL_SLACK_M and self._approximation(c) == "convexDecomposition" \
                    and (hull is None or g < hull[1]):
                hull = (c, g)
        if best is not None and -pen_m <= best[1] <= gap_m:
            return {"body": best[0], "gap_m": round(best[1], 5)}
        if hull is not None:
            return {"body": hull[0], "gap_m": round(hull[1], 5), "hull_slack_m": HULL_SLACK_M}
        return {"body": None, "nearest_gap_m": None if best is None else round(best[1], 5), "nearest": best and best[0]}

    def _check_name_collapse(self, args):
        """Two different scene names that a FALLBACK name map put on the same prims (no pose map: GX011109's
        blue_latch and carton both on the carton's articulation root) cannot be told apart: unmeasurable, never a
        same-thing reading (distance 0, containment of itself)."""
        a, b = args.get("a"), args.get("b")
        if not (isinstance(a, str) and isinstance(b, str)) or a == b:
            return
        try:
            pa, pb = self.parts_of(a), self.parts_of(b)
        except Unmeasurable:
            return
        fallback = {"articulation_by_at", "articulation_by_order", "alias"}
        if pa == pb and (self._kind.get(a) in fallback or self._kind.get(b) in fallback):
            raise Unmeasurable(f"name map ambiguous: {a!r} and {b!r} both resolve to {pa[0]} "
                               f"({self._kind.get(a)} / {self._kind.get(b)}; pose map: "
                               f"{(self.info.get('pose_map_error') or 'ok')[:60]})")

    # ---------------------------------------------------------------- grader v3 measures (opt-in, 2026-11-21)
    def _v3_value(self, m, args):
        a, b = args.get("a"), args.get("b")
        if m in ("count", "fraction"):
            return self._count(m, args)
        if not isinstance(a, str) or not a:
            raise Unmeasurable(f"{m}: a must name a thing")
        if b is None or b == "":
            raise Unmeasurable(f"{m}: b is required")
        if m == "side_of":
            return self._side_of(a, b, args)
        if m == "apart":
            if not isinstance(b, str):
                raise Unmeasurable("apart: b must name a thing")
            return self._apart(a, b)
        if m == "outside":
            return self._outside(a, b, args)
        if m == "on":
            if not isinstance(b, str):
                raise Unmeasurable("on: b must name a thing")
            return self._on(a, b, float(args.get("support_gap_m", 0.005)))
        raise Unmeasurable(f"{m}: not implemented")

    @staticmethod
    def _hull2(P):
        """counter-clockwise convex hull of 2-D points (monotone chain); degenerate -> its few points"""
        pts = sorted(set(map(tuple, np.round(np.asarray(P, float)[:, :2], 7))))
        if len(pts) <= 2:
            return np.array(pts, float)

        def half(seq):
            h = []
            for p in seq:
                while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                    h.pop()
                h.append(p)
            return h
        lo, up = half(pts), half(pts[::-1])
        return np.array(lo[:-1] + up[:-1], float)

    @staticmethod
    def _poly_area(P):
        if len(P) < 3:
            return 0.0
        x, y = P[:, 0], P[:, 1]
        return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))

    @staticmethod
    def _clip(subject, clip):
        """Sutherland-Hodgman: convex subject polygon clipped by a convex ccw clip polygon"""
        out = [tuple(p) for p in subject]
        n = len(clip)
        for i in range(n):
            a, b = clip[i], clip[(i + 1) % n]
            inp, out = out, []
            if not inp:
                break

            def side(p):
                return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            for j in range(len(inp)):
                cur, prev = inp[j], inp[j - 1]
                sc, sp = side(cur), side(prev)
                if sc >= 0:
                    if sp < 0:
                        t = sp / (sp - sc)
                        out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                    out.append(cur)
                elif sp >= 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
        return np.array(out, float) if out else np.zeros((0, 2))

    def _on(self, a, b, gap_m):
        """on(a, b): a SUPPORTED by b -- a's lowest point within [-ON_PEN_M, gap_m] of b's top under a's footprint
        (b's own colliders only: rigid collision vertices at the live pose, or a deformable's points) -- and the
        share of a's xy footprint (convex hull of its points) over b's footprint; 0.0 when not supported"""
        if a == b:
            raise Unmeasurable("on: a and b are the same thing")
        self._check_name_collapse({"a": a, "b": b})
        Pa = self.points(a, full=True)
        bottom = float(Pa[:, 2].min())
        fa = self._hull2(Pa)
        area_a = self._poly_area(fa)
        if area_a <= 1e-10:
            raise Unmeasurable(f"on: {a!r} has no xy footprint")
        lo, hi = Pa.min(axis=0), Pa.max(axis=0)
        groups = []
        if self.deformable_of(b) is not None:
            groups.append(self.points(b, full=True))
        else:
            own = self.parts_of(b)
            for c in self.colliders:
                if not any(c == r or c.startswith(r + "/") for r in own):
                    continue
                try:
                    frame, allp, _ = self._collider_points_local(c)
                except Unmeasurable:
                    continue
                p, q = self.pose(frame)
                groups.append(np.asarray(allp, float) @ qmat(q).T + p)
            if not groups:
                groups.append(self.points(b, full=True))
        best = None
        for w in groups:
            # its top under a's footprint: its highest vertex at or below a's bottom + pen inside the footprint box;
            # else (a box larger than a, whose corners lie outside the footprint) the highest such vertex when they
            # span the footprint
            low = w[w[:, 2] <= bottom + ON_PEN_M]
            if not len(low):
                continue
            under = low[(low[:, 0] >= lo[0]) & (low[:, 0] <= hi[0]) & (low[:, 1] >= lo[1]) & (low[:, 1] <= hi[1])]
            if len(under):
                top = float(under[:, 2].max())
            else:
                cmin, cmax = low.min(axis=0), low.max(axis=0)
                if not (cmin[0] <= hi[0] and cmax[0] >= lo[0] and cmin[1] <= hi[1] and cmax[1] >= lo[1]):
                    continue
                top = float(cmax[2])
            g = bottom - top
            if best is None or abs(g) < abs(best):
                best = g
        Pb = np.concatenate(groups)
        fb = self._hull2(Pb[Pb[:, 2] <= bottom + ON_PEN_M]) if np.any(Pb[:, 2] <= bottom + ON_PEN_M) else np.zeros((0, 2))
        ov = self._poly_area(self._clip(fa, fb)) / area_a if len(fb) >= 3 else 0.0
        supported = best is not None and -ON_PEN_M <= best <= gap_m
        return (float(min(1.0, ov)) if supported else 0.0), {
            "mode": "supported by b (gap) x footprint overlap", "support_gap_m": None if best is None else round(best, 5),
            "supported": supported, "footprint_overlap": round(float(ov), 4), "gap_window_m": [-ON_PEN_M, gap_m]}

    def count_items(self, args):
        """the group a count check runs over (v3_group: items, or prefix / match minus exclude)"""
        try:
            names = v3_group(args, self.info)
        except ValueError as exc:
            raise Unmeasurable(str(exc))
        if args.get("n_items") is not None and len(names) != int(args["n_items"]):
            raise Unmeasurable(f"count: the group has {len(names)} things, the check expects n_items={args['n_items']}")
        return names

    def _count(self, m, args):
        sub = args.get("check")
        if not isinstance(sub, dict) or not sub.get("measure"):
            raise Unmeasurable("count: check must be a sub-check {measure, args, op, value}")
        sm = sub["measure"]
        if sm not in COUNT_SUB_MEASURES:
            raise Unmeasurable(f"count: sub-check measure {sm!r} not countable (one of {sorted(COUNT_SUB_MEASURES)})")
        extra = sorted(set(sub) - {"measure", "args", "op", "value", "units"})
        if extra:
            raise Unmeasurable(f"count: sub-check keys {extra} are not read (hold_s belongs to the count check)")
        sargs = dict(sub.get("args") or {})
        if "a" in sargs:
            raise Unmeasurable("count: the sub-check's a is filled per item (remove it)")
        hist = sorted(k for k in sargs if k in HISTORY_ARGS or k in ("history", "temporal"))
        if hist:
            raise Unmeasurable(f"count: history args {hist} in the sub-check (an end-state count only; episode counts "
                               "are Level 2)")
        if sub.get("op") not in OPS:
            raise Unmeasurable(f"count: sub-check op {sub.get('op')!r}")
        stat = args.get("statistic", "fraction" if m == "fraction" else "count")
        if stat not in ("count", "fraction"):
            raise Unmeasurable(f"count statistic {stat!r} (count | fraction)")
        names = self.count_items(args)
        saved = (self._units, self._cur_value)
        per = []
        try:
            for n in names:
                c = {"measure": sm, "args": {**sargs, "a": n}, "op": sub["op"], "value": sub.get("value")}
                if "units" in sub:
                    c["units"] = sub["units"]
                r = self.measure(c)
                per.append((n, r))
        finally:
            self._units, self._cur_value = saved
        bad = [(n, r) for n, r in per if r["pass"] is None]
        if bad:
            why = (bad[0][1].get("detail") or {}).get("unmeasurable") or "pending"
            raise Unmeasurable(f"count: {len(bad)} of {len(names)} items could not be judged ({bad[0][0]}: {str(why)[:120]})")
        passing = [n for n, r in per if r["pass"]]
        k = len(passing)
        det = {"mode": f"count({sm})", "statistic": stat, "n_items": len(names), "n_passing": k,
               "passing": passing[:64], "failing": [n for n, r in per if not r["pass"]][:64],
               "values": {n: r["value"] for n, r in per[:64]}}
        return (float(k) if stat == "count" else k / len(names)), det

    def _centre(self, name):
        """a thing's centre: deformable point mean, chain / rod link-origin mean, rigid collision-box centre (its
        carrying body's local box through its live pose; a compound: the world box of its collision points), a
        region's box centre; a virtual static's declared pose"""
        if isinstance(name, dict) or (name in (self.info.get("regions") or {}) and name not in self.index):
            return self._region_ref(name)[0]
        d = self.deformable_of(name)
        if d is not None:
            return self.deform_points(d).mean(axis=0)
        if self.is_family(name):
            return self.link_origins(name).mean(axis=0)
        try:
            parts = self.parts_of(name)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            return vs[0]
        fr = self.body_of(name)
        if fr and len(parts) == 1:
            fp, fq = self.pose(fr)
            _, allp, _ = self._collider_points_local(fr)
            return qmat(fq) @ ((allp.min(axis=0) + allp.max(axis=0)) / 2) + fp
        P = self.points(name, full=True)
        return (P.min(axis=0) + P.max(axis=0)) / 2

    def _region_ref(self, b):
        """(centre, R, corners) of a region (scene.py name or inline box): box centre, its frame's rotation (identity
        for a work-surface / world box), its 8 world corners"""
        reg = b if isinstance(b, dict) else (self.info.get("regions") or {}).get(b)
        if reg is None:
            raise Unmeasurable(f"region {b!r} not found")
        bad = [k for k in reg if k not in REGION_KEYS and not REGION_ANNOTATION.search(k)]
        if bad or any(k in reg for k in ("compartments", "any_of", "point")):
            raise Unmeasurable(f"region {b!r}: keys {sorted(set(bad) | ({'compartments', 'any_of', 'point'} & set(reg)))}"
                               " not supported as a side_of / outside reference")
        rf = self.region_frame(reg)
        if rf is not None:
            llo, lhi, fp, fq = rf
            R = qmat(fq)
            C = np.array([[x, y, z] for x in (llo[0], lhi[0]) for y in (llo[1], lhi[1]) for z in (llo[2], lhi[2])])
            return fp + R @ ((llo + lhi) / 2), R, C @ R.T + fp
        lo, hi, _ = self.box(b)
        C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        return (lo + hi) / 2, np.eye(3), C

    def _side_of(self, a, b, args):
        is_region = isinstance(b, dict) or (isinstance(b, str) and b in (self.info.get("regions") or {})
                                            and b not in self.index)
        if not is_region and not isinstance(b, str):
            raise Unmeasurable(f"side_of: b {b!r} is neither a thing nor a region")
        frame = str(args.get("frame", "world")).lower()
        if frame not in ("world", "reference", "b"):
            raise Unmeasurable(f"side_of frame {args.get('frame')!r} (world | reference)")
        if is_region:
            ref, Rb, bpts = self._region_ref(b)
        else:
            self._check_name_collapse({"a": a, "b": b})
            ref = self._centre(b)
            Rb = None
            if frame != "world":
                if self.deformable_of(b) is not None or self.is_family(b):
                    raise Unmeasurable(f"side_of frame 'reference': {b!r} has no rigid frame (deformable / chain)")
                Rb = qmat(self.pose(self.body_of(b) or self.prim_of(b))[1])
            bpts = None
        if "axis" in args:
            if "side" in args:
                raise Unmeasurable("side_of: give side or axis, not both")
            ax = np.asarray(args["axis"], float).reshape(3)
            d = ax if frame == "world" else (Rb if Rb is not None else np.eye(3)) @ ax
            side = "axis"
        else:
            side = str(args.get("side", "")).lower().replace(" ", "_")
            side = {"in_front": "front", "in_front_of": "front", "front_of": "front", "back": "behind",
                    "left_of": "left", "right_of": "right"}.get(side, side)
            if side not in ("left", "right", "front", "behind"):
                raise Unmeasurable(f"side_of side {args.get('side')!r} (left | right | front | behind)")
            up = np.array([0.0, 0.0, 1.0])
            if frame == "world":
                if args.get("view_frame"):
                    if args.get("view_right_world") is not None:
                        raise Unmeasurable("side_of: view_frame and view_right_world both given")
                    Rv = qmat(self.usd_pose(self.prim_of(args["view_frame"]) if not str(args["view_frame"]).startswith("/")
                                            else args["view_frame"])[1])
                    right, away = Rv[:, 0], -Rv[:, 2]  # a camera: +x right, looking along -z
                else:
                    right = np.asarray(args.get("view_right_world") or [1.0, 0.0, 0.0], float)
                    away = np.cross(up, right)
            else:
                R = Rb if Rb is not None else np.eye(3)
                right, away = R[:, 0], R[:, 1]
            right, away = right - up * (right @ up), away - up * (away @ up)
            if np.linalg.norm(right) < 1e-6 or np.linalg.norm(away) < 1e-6:
                raise Unmeasurable("side_of: the view / reference axes are vertical (no horizontal left/right)")
            d = {"right": right, "left": -right, "behind": away, "front": -away}[side]
        if np.linalg.norm(d) < 1e-9:
            raise Unmeasurable("side_of: zero direction")
        d = d / np.linalg.norm(d)
        mode = args.get("mode", "centroid")
        if mode == "whole":
            P = self.points(a, full=True)
        elif mode in ("centroid", "centre", "center"):
            P = self._centre(a)[None]
        else:
            raise Unmeasurable(f"side_of mode {mode!r} (centroid | whole)")
        sa = (np.atleast_2d(P) - ref) @ d
        frm = args.get("from", "centre")
        if frm == "edge":
            if bpts is None:
                bpts = self.points(b, full=True)
            off = float(((bpts - ref) @ d).max())
        elif frm in ("centre", "center"):
            off = 0.0
        else:
            raise Unmeasurable(f"side_of from {frm!r} (centre | edge)")
        v = float(sa.min()) - off
        return v, {"mode": f"side_of({side}, frame {frame}, a {mode}, from {frm})",
                   "direction": [round(float(x), 4) for x in d], "ref": [round(float(x), 4) for x in ref],
                   "edge_offset_m": round(off, 5), "a_offset_m": round(float(sa.min()), 5)}

    def _apart(self, a, b):
        """least surface gap, never generous: every term is a LOWER bound of the true gap. Rigid vs rigid: per pair
        of convex pieces (box / hull) an LP -- max t with every face plane of both pieces at signed distance <= -t
        from one point: t > 0 = they overlap (t = the largest ball inside both), else 2|t| <= the gap (plane distance
        <= Euclidean distance; exact for facing faces, down to 1/sqrt(3) of it corner to corner); pieces whose world
        boxes are > APART_NEAR_M apart: their box gap. A deformable: its points against the other's pieces (plane
        distance), or point to point between two deformables."""
        from scipy.spatial import cKDTree

        if a == b:
            raise Unmeasurable("apart: a and b are the same thing")
        self._check_name_collapse({"a": a, "b": b})
        da, db = self.deformable_of(a) is not None, self.deformable_of(b) is not None
        Pa, Pb = self.points(a, full=True), self.points(b, full=True)
        pp = float(cKDTree(Pb).query(Pa)[0].min())  # an UPPER bound (reported only), unless both are deformable

        def pieces(name):
            out = []
            for (A, bb, p, q), (lo, hi, _, _) in zip(self._collider_convex(name), self._collider_obbs(name)):
                R = qmat(q)
                n = np.linalg.norm(A, axis=1)
                n = np.where(n > 0, n, 1.0)
                Aw = (A @ R.T) / n[:, None]
                bw = (bb - (A @ R.T) @ p) / n
                C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ R.T + p
                out.append((Aw, bw, C.min(axis=0), C.max(axis=0)))
            if not out:
                raise Unmeasurable(f"apart: {name!r} has no colliders")
            return out

        def pts_to_pieces(P, pcs):
            return float(min(((np.atleast_2d(P) @ A.T) + bw).max(axis=1).min() for A, bw, _, _ in pcs))

        det = {"point_pair_m": round(pp, 5)}
        if da and db:
            v, det["mode"] = pp, "closest point pair (two deformables)"
        elif da or db:
            P, other = (Pa, b) if da else (Pb, a)
            v = pts_to_pieces(P, pieces(other))
            det["mode"] = "deformable points vs convex colliders (plane distance)"
        else:
            from scipy.optimize import linprog

            v, n_lp = None, 0
            pa_, pb_ = pieces(a), pieces(b)
            for A1, b1, l1, h1 in pa_:
                for A2, b2, l2, h2 in pb_:
                    box_gap = float(np.linalg.norm(np.maximum(0.0, np.maximum(l1 - h2, l2 - h1))))
                    if box_gap > APART_NEAR_M:
                        lb = box_gap
                    else:
                        A = np.vstack([A1, A2])
                        res = linprog([0, 0, 0, -1], A_ub=np.hstack([A, np.ones((len(A), 1))]),
                                      b_ub=-np.concatenate([b1, b2]), bounds=[(None, None)] * 3 + [(None, 1.0)],
                                      method="highs")
                        n_lp += 1
                        if res.status != 0:
                            raise Unmeasurable(f"apart: LP failed ({res.message})")
                        t = float(-res.fun)
                        lb = -t if t > 0 else 2.0 * (-t)
                    v = lb if v is None else min(v, lb)
            det.update(mode="convex piece pairs: LP lower bound (near), box gap (far)", n_lp=n_lp,
                       n_pairs=len(pa_) * len(pb_))
        return float(v), det

    def _outside(self, a, b, args):
        if any(k in args for k in ("radius", "radius_b")):
            raise Unmeasurable("outside: a cylinder region is not implemented")
        c = self._centre(a)
        margin = float(args.get("margin_m") or 0.0)
        if margin < 0:
            raise Unmeasurable("outside margin_m must be >= 0")
        cargs = {k: v for k, v in args.items() if k != "margin_m"}
        frac, det = self._value("containment", {**cargs, "_probe": c[None], "_probe_tol": margin})
        out = float(frac) == 0.0
        return (1.0 if out else 0.0), {**(det or {}), "mode": "centre outside region", "centre": [round(float(x), 4) for x in c],
                                        "margin_m": margin, "inside": not out}

    def _whole_points(self, a):
        """(volume samples, collision vertices / box corners) of rigid thing a, world frame at the live pose: a
        WHOLE_PER_AXIS^3 grid over each collider's local box kept inside its convex hull, computed once per thing in
        its carriers' frames (thinned evenly to WHOLE_MAX_SAMPLES)"""
        cache = self.__dict__.setdefault("_whole_cache", {})
        if a not in cache:
            from scipy.spatial import Delaunay

            own = self.parts_of(a)
            out = []
            for c in self.colliders:
                if not any(c == r or c.startswith(r + "/") for r in own):
                    continue
                try:
                    frame, allp, _ = self._collider_points_local(c)
                except Unmeasurable:
                    continue
                allp = np.asarray(allp, float)
                if len(allp) < 4:
                    continue
                lo, hi = allp.min(axis=0), allp.max(axis=0)
                g = np.stack(np.meshgrid(*[np.linspace(lo[k], hi[k], WHOLE_PER_AXIS) for k in range(3)],
                                         indexing="ij"), -1).reshape(-1, 3)
                try:
                    g = g[Delaunay(allp).find_simplex(g) >= 0]
                except Exception:  # noqa: BLE001  (flat / degenerate collider: its box samples)
                    pass
                out.append([frame, g, allp])
            if not out:
                raise Unmeasurable(f"whole {a!r}: no colliders")
            total = sum(len(g) for _, g, _ in out)
            if total > WHOLE_MAX_SAMPLES:
                for rec in out:
                    k = max(1, int(round(len(rec[1]) * WHOLE_MAX_SAMPLES / total)))
                    rec[1] = rec[1][np.linspace(0, len(rec[1]) - 1, k).astype(int)] if len(rec[1]) else rec[1]
            cache[a] = out
        vs, verts = [], []
        for frame, g, allp in cache[a]:
            p, q = self.pose(frame)
            R = qmat(q)
            if len(g):
                vs.append(g @ R.T + p)
            verts.append(allp @ R.T + p)
        vs = np.concatenate(vs) if vs else np.concatenate(verts)
        return vs, np.concatenate(verts)

    def _history(self, check, hist, value, detail):
        """``history``: "minimum_over_episode" -- the least value sampled since the run began (each sample);
        "minimum_while_near" -- the least value over samples while ``part`` was within ``near_m`` of ``region``
        (origin to region centre); +inf until it has been near."""
        key = json.dumps(check, sort_keys=True, default=str)
        self._hist = getattr(self, "_hist", {})
        args = check.get("args") or {}
        if hist == "minimum_over_episode":
            best = min(self._hist.get(key, float("inf")), value)
        elif hist == "minimum_while_near":
            # the near test is its own distance check, at near_m (not the outer check's value, which switched the
            # distance mode: GX011603's ram -0.0225 <= the slab-gap threshold)
            saved = self._cur_value
            self._cur_value = float(args.get("near_m") or 0.0)
            try:
                d, _ = self._value("distance", {"a": args.get("part"), "b": args.get("region")})
            finally:
                self._cur_value = saved
            near = d <= float(args.get("near_m") or 0.0)
            best = min(self._hist.get(key, float("inf")), value) if near else self._hist.get(key, float("inf"))
            detail = {**detail, "part_distance": round(d, 5), "near_now": near}
        else:
            raise _HistoryDeferred(hist)
        self._hist[key] = best
        return best, {**detail, "history": hist, "current": round(value, 6)}

    def measure_all(self, checks):
        return [self.measure(c) for c in checks]

    def _value(self, m, args):
        # synonyms the twins write (2026-11-13 L1 reconciliation: EM1-0729 a_point/b_point, 019fdc6e / EM1-0750
        # a_local/b_local), and keys that change the meaning but are not implemented: refused, never ignored
        for alias, name in (("a_local", "a_offset"), ("b_local", "b_offset"), ("a_point", "point_a"), ("b_point", "point_b"),
                            # body-frame points under other spellings (2026-11-13 arg scan: EM1-0746 offset_a/_b,
                            # Video_626e local_point_a/_b, t0068 b_point_local)
                            ("offset_a", "a_offset"), ("offset_b", "b_offset"), ("local_point_a", "point_a"),
                            ("local_point_b", "point_b"), ("a_point_local", "point_a"), ("b_point_local", "point_b")):
            if alias in args and name not in args:
                args = {**{k: v for k, v in args.items() if k != alias}, name: args[alias]}
        # a point's frame: the point args ARE body-frame (landmark()); "body" / "local" restates that, anything else
        # (world, another body) would change what is measured (019fe5d1 b_frame: body; GX011062 frame_b: body)
        for fk in ("a_frame", "b_frame", "frame_a", "frame_b"):
            if fk in args:
                if str(args[fk]).lower() not in ("body", "local"):
                    raise Unmeasurable(f"{m} {fk}={args[fk]!r} not implemented (points are body-frame)")
                args = {k: v for k, v in args.items() if k != fk}
        if m == "containment" and isinstance(args.get("points"), str) and args["points"].lower().startswith("all"):
            args = {k: v for k, v in args.items() if k != "points"}  # "all paper particles" (GX011116): the default
        # a point / offset / landmark key that is not one the measures read (a misspelling such as "pointb", "b_pt",
        # "b_landmark") would silently fall back to the body's origin / centroid (fixer 4e 2026-11-13, 019fe5d1:
        # b_point -> centroid made a check hold at start): refused, never ignored
        odd = [k for k in args if POINTISH_ARG.search(k) and k not in POINT_ARGS]
        if odd:
            raise Unmeasurable(f"{m} args {odd} not understood (point args: {sorted(POINT_ARGS)}; "
                               f"aliases a_point/b_point/a_local/b_local)")
        if m == "distance":
            bad = [k for k in ("frame", "surface_offset_a", "surface_offset_b", "metric") if k in args]
            if bad:
                raise Unmeasurable(f"distance args {bad} not implemented (would change what is measured)")
        if m == "joint_position" and isinstance(args.get("a"), str) and "/" in args["a"] and not args.get("joint") \
                and not args.get("b"):
            obj, jn = args["a"].split("/", 1)  # "printer/tray_slide" (10eff463)
            args = {**args, "a": obj, "joint": jn}
        a, b = args.get("a"), args.get("b")
        if m in V3_MEASURES:  # grader v3 (opt-in): never reached by a check that does not name these measures
            return self._v3_value(m, args)
        if m == "containment" and args.get("mode") == "whole" and any(k in args for k in ("radius", "radius_b")):
            raise Unmeasurable("containment mode 'whole' with a cylinder (radius) is not implemented")
        if m == "height" and ("point" in args or "relative_to" in args):
            drop = [k for k in ("point_a", "point_b", "axis", "absolute", "statistic", "feature", "method", "reference",
                                "a_set", "b_set") if k in args]
            if drop:  # this path reads only point / relative_to / b (psbug 2026-11-20: never ignored)
                raise Unmeasurable(f"height args {drop} are not read with point/relative_to")
            pa = self.landmark(a, args.get("point", "body_origin"))
            rel = args.get("relative_to", "origin")
            if b and rel in ("support_top", "top"):
                ref = float(self.aabb(b)[1][2])
            elif b:
                ref = float(self.origin(b)[2])
            else:
                ref = float(self.surface[2])
            return float(pa[2]) - ref, {"mode": f"{args.get('point', 'body_origin')} - {rel}", "ref_z": round(ref, 5)}
        if m == "speed" and isinstance(b, str) and b:
            # relative linear speed: finite difference of a's origin relative to b's
            cur = self.origin(a) - self.origin(b)
            key = f"__rel__{a}__{b}"
            self.last[1][key] = cur
            v, why = self._windowed_speed(key, cur)
            return v, ({"note": why} if why else {"mode": f"relative_linear_speed(net over {SPEED_WINDOW_S}s)"})
        if m == "joint_position" and not args.get("joint") and isinstance(b, str):
            args = {**args, "joint": b}  # a joint named in b (016591a: {"a": box, "b": "end_flap_hinge"})
        if m == "hands_clear" and args.get("definition") == "minimum_collision_surface_distance":
            part = a if a != self.robot else b
            pts = self.points(part, full=True)
            grip = []
            for arm in self.manifest.get("articulations") or []:
                for link in sorted(x for x in self.rigid if x.startswith(arm + "/") and "finger" in x.rsplit("/", 1)[-1]):
                    grip.append(self.points(link, full=True))
            if not grip:
                return float("inf"), {"note": "no gripper finger links"}
            g = np.concatenate(grip)
            sub = subsample(pts, 400)
            d = float(np.sqrt(((sub[:, None, :] - subsample(g, 400)[None]) ** 2).sum(-1).min()))
            return d, {"mode": "min collision point distance to finger links"}
        if m == "containment" and isinstance(b, dict) and "compartments" in b:
            # the ordinal-th compartment counted left to right AS THE VIEWER SEES IT, from the container's pose NOW
            # (eval_1 9e7e56f9: a dynamic bin whose "first compartment" depends on how it ends up)
            frame = b.get("frame")
            fb = self.body_of(frame) or self.prim_of(frame)
            fp, fq = self.pose(fb)
            if b.get("view_frame"):
                vr = qmat(self.usd_pose(b["view_frame"])[1])[:, 0]
            else:
                vr = np.asarray(b.get("view_right_world") or [1.0, 0.0, 0.0], float)
            idx, order, proj = self._pick_compartment(b["compartments"], fp, fq, vr, b.get("ordinal", 1))
            comp = b["compartments"][idx]
            reg = {"frame": frame, "xy_ranges": comp["xy_ranges"], "z_range": comp.get("z_range", (0.0, 0.15))}
            v, det = self._value("containment", {**{k: x for k, x in args.items() if k != "b"}, "b": reg})
            return v, {**(det or {}), "compartment_index": idx, "order_left_to_right": order,
                       "projections_m": [round(x, 4) for x in proj], "view_right": [round(float(x), 3) for x in vr]}
        if m == "containment" and isinstance(b, str) and b and any(k in args for k in ("radius", "radius_b")):
            return self._cylinder_containment(a, b, args)
        if m == "containment" and isinstance(b, str) and b and ("ranges" in args or "xy_ranges" in args) \
                and not isinstance(args.get("region"), dict):
            # a region box given at the top level (Video_8256: ranges / z_range next to b): the same region relative to
            # b as a "region" dict
            reg = {"ranges": args.get("xy_ranges") or args["ranges"], "z_range": args.get("z_range", (0.0, 0.15))}
            rest = {k: v for k, v in args.items() if k not in ("ranges", "xy_ranges", "z_range")}
            return self._value("containment", {**rest, "region": reg})
        if m == "containment" and (isinstance(b, list) or (isinstance(b, dict) and "any_of" in b)):
            # inside ANY of several regions (GX011078's 48 free ring holders): the max over them, each by the
            # ordinary containment rule; an unmeasurable member is skipped unless all are
            members = b if isinstance(b, list) else b["any_of"]
            if not members:
                raise Unmeasurable("containment: empty region list")
            best, best_i, per, why = None, None, [], []
            for i, r in enumerate(members):
                try:
                    v, _ = self._value("containment", {**args, "b": r})
                except Unmeasurable as exc:
                    why.append(str(exc)[:80])
                    per.append(None)
                    continue
                per.append(round(float(v), 4))
                if best is None or v > best:
                    best, best_i = float(v), i
            if best is None:
                raise Unmeasurable(f"containment: no region of the {len(members)} measurable ({why[:2]})")
            return best, {"mode": f"max over {len(members)} regions", "best_index": best_i,
                          "best_region": members[best_i] if isinstance(members[best_i], str) else best_i,
                          "n_unmeasurable": sum(1 for x in per if x is None), "values": per[:64]}
        if m == "containment":
            if isinstance(args.get("region"), dict):
                # a region given relative to object b (frame "b")
                reg = dict(args["region"])
                fr = args.get("frame")
                if fr is not None and fr not in ("b", b) and not reg.get("frame"):
                    raise Unmeasurable(f"containment frame {fr!r}: only 'b' (the region relative to b) is implemented")
                reg.setdefault("frame", b if isinstance(b, str) else "")
                lo, hi, how = self.box(reg)
                how = f"region_rel:{reg['frame']}"
            else:
                reg = b if isinstance(b, dict) else (self.info.get("regions") or {}).get(b) if isinstance(b, str) else None
                cav = ((self.info.get("bodies") or {}).get(b) or {}).get("cavity") if isinstance(b, str) and reg is None \
                    else None
                if cav:  # an object's cavity: a box in its body frame, placed with the body's full pose
                    reg = {"frame": b, "xy_ranges": [cav[0], cav[1], cav[3], cav[4]], "z_range": [cav[2], cav[5]],
                           "_follow_points": True}  # a soft body's declared cavity follows its points
                lo, hi, how = self.box(b)
            rf = self.region_frame(reg) if reg else None
            if rf is not None:
                # a frame-attached region: the box in its frame's FULL current pose (rotation included) --
                # identical to RSS's translation-only region_bounds while the frame has no rotation, and right
                # when it has turned (019fdeed's flipped keyboard, its scene.py site_contains); the same
                # convention as distance-to-region
                llo, lhi, fp, fq = rf

                def inside(X, tol=0.0):
                    L = (np.atleast_2d(X) - fp) @ qmat(fq)
                    return np.all((L >= llo - tol) & (L <= lhi + tol), axis=1)
                how += "(frame pose)"
            else:
                def inside(X, tol=0.0):
                    return np.all((np.atleast_2d(X) >= lo - tol) & (np.atleast_2d(X) <= hi + tol), axis=1)
            self._bag_pocket = None
            box_inside = inside
            bspec = ((self.info.get("bodies") or {}).get(b) or {}) if isinstance(b, str) else {}
            if isinstance(b, str) and reg is None and not args.get("region") and self._deformable_or_none(b) is not None:
                # a BAG (any deformable container: a pouch, a cloth sleeve) as the container: inside its pocket, i.e. film both above and below the point within a
                # small xy radius (and inside the film's box) -- not merely inside the flat film's AABB, which a
                # thing lying ON the empty bag also is (6899141a; its notes: "must use the actual deforming pocket")
                dpath = self.deformable_of(b)
                bagp = self.deform_points(dpath)
                self._bag_points_now = bagp
                n_ax, r_ray = self._bag_axis(b, dpath, bagp)
                self._bag_normal = np.asarray(n_ax, float)  # spec +z carried: the film-SUPPORT direction (unchanged)
                if "b_set" in args:
                    # ONE pocket of a multi-pocket film (fc14daef: one deformable 'mailers' = mailer_01..11): the pocket
                    # test and the film box use only that named particle set's points (the manifest's particle_sets;
                    # refused if missing). The film's rotation/normal, the film-through-item and film-support tests
                    # keep the whole film.
                    ib_set = self._particle_set(b, args, ("b_set",))
                    bagp = bagp[ib_set]
                    lo, hi = bagp.min(axis=0), bagp.max(axis=0)

                    def inside(X, tol=0.0, _lo=lo, _hi=hi):
                        return np.all((np.atleast_2d(X) >= _lo - tol) & (np.atleast_2d(X) <= _hi + tol), axis=1)
                    how = f"b_set:{args['b_set']}({len(ib_set)} pts, AABB)"
                lay = self._bag_layer_axis
                remapped = lay is not None and abs(float(lay @ self._bag_normal)) < np.cos(np.radians(1.0))
                if lay is not None:
                    n_ax = lay  # both sides along the LAYER axis (== n_ax for a stock bag)
                box_inside = inside

                def pocket(X):
                    X = np.atleast_2d(X)
                    ok = np.ones(len(X), bool)
                    for i, x in enumerate(X):
                        rel = bagp - x
                        along = rel @ n_ax
                        lateral = np.linalg.norm(rel - np.outer(along, n_ax), axis=1)
                        near = along[lateral <= r_ray]
                        ok[i] = bool((near > 0).any()) and bool((near < 0).any())
                        if i == 0:
                            self._pocket_dbg = {"n_film_pos": int((near > 0).sum()), "n_film_neg": int((near < 0).sum()),
                                                "normal": [round(v, 3) for v in n_ax]}
                    return ok

                def inside(X, tol=0.0):
                    return box_inside(X, tol) & pocket(X)
                self._bag_pocket = pocket
                how += f"+bag_pocket(film on both sides along its normal, r={r_ray:.4f})"
                lst = ((self.info.get("layer_axes_detail") or {}).get(b) or {}).get("status")
                if remapped:
                    how += f"+layer_axis({[round(float(v), 3) for v in n_ax]}, twin_info: remapped layers)"
                elif lst in ("non_uniform", "no_pairs"):
                    how += f"+layer_axis(spec +z; twin_info: {lst})"
            if "b_set" in args and self._bag_pocket is None:
                raise Unmeasurable(f"containment b_set={args['b_set']!r}: b={b!r} is not a bag container (a deformable "
                                   "b without a region); b_set names one pocket of a bag film")
            if args.get("_probe") is not None:
                # grader v3 outside(): given world points (a's centre) against this box / cavity / pocket; internal
                # key, only reachable from _outside (measure() refuses it in a task: not in MEASURE_ARGS)
                P = np.atleast_2d(np.asarray(args["_probe"], float))
                tol = float(args.get("_probe_tol") or 0.0)
                return float(inside(P, tol).mean()), {"box_lo": [round(v, 4) for v in lo],
                                                      "box_hi": [round(v, 4) for v in hi], "box": how,
                                                      "substrate": "probe_points", "grown_m": tol}
            if args.get("mode") == "whole":
                # grader v3: the WHOLE rigid thing -- volume share inside, 1.0 only when every collision vertex /
                # box corner is inside (ORIGIN_TOL_M slack: PhysX rests bodies um below a support)
                if self.deformable_of(a) is not None:
                    raise Unmeasurable(f"containment mode 'whole' is for rigid things: {a!r} is a deformable (its "
                                       "points' share is the default)")
                vs, verts = self._whole_points(a)
                vin = inside(verts, ORIGIN_TOL_M)
                frac_v = float(inside(vs, ORIGIN_TOL_M).mean())
                all_in = bool(vin.all())
                frac = 1.0 if all_in else min(frac_v, 0.999)
                return frac, {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how,
                              "substrate": "whole(volume_samples+vertices)", "volume_fraction": round(frac_v, 4),
                              "vertices_inside": int(vin.sum()), "n_vertices": int(len(verts)),
                              "n_volume_samples": int(len(vs)), "tolerance_m": ORIGIN_TOL_M}
            if args.get("mode") == "volume" and self.deformable_of(a) is None:
                # the share of its VOLUME inside (EM1-0316: "fraction of bottle volume inside the bowl cavity"):
                # samples on a grid inside each of its convex colliders' hulls
                vs = self._volume_samples(a)
                frac = float(inside(vs).mean())
                return frac, {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how,
                              "substrate": "collider_volume_samples", "n_points": len(vs)}
            if (args.get("mode") == "full_object" or args.get("geometry") in ("collision_vertices", "vertices")) \
                    and self.deformable_of(a) is None:
                # the whole thing inside: the share of its collision points (not its origin)
                vp = self.points(a, full=True)
                frac = float(inside(vp).mean())
                return frac, {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how,
                              "substrate": "full_object_points", "n_points": len(vp)}
            d = self.deformable_of(a)
            det = {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how}
            if d is not None:
                pts = self.deform_points(d)
                if args.get("particle_set") is not None:
                    # only a named particle set of it (raw_7543ceea's carton flap tips; manifest particle_sets)
                    pts = pts[self._particle_set(a, args, ("particle_set",))]
                    det["particle_set"] = args["particle_set"]
                if getattr(self, "_bag_pocket", None) is not None and "bag_pocket" in how:
                    # a soft thing in a bag: its points in the bag's box, and its centroid between the films (its
                    # edges meet the films at the seams)
                    cen = pts.mean(axis=0)
                    cpk = bool(self._bag_pocket(cen)[0])
                    fbox = float(box_inside(pts).mean())
                    frac = fbox if cpk else 0.0
                    # which part decided it (61ffc4dc: a 0.0 could not be told apart -- centroid not between the films
                    # vs points outside the film's box)
                    det["centroid"] = {"pocketed": cpk, "film_counts": self._pocket_dbg,
                                       "xyz": [round(float(v), 4) for v in cen]}
                    det["share_in_film_box"] = round(fbox, 4)
                else:
                    # the same 1 mm slack as a rigid origin: PhysX rests cloth/paper a restOffset above a support
                    # (Video_19ca's sheet 0.5 mm under a region floor set at the tray top)
                    frac = float(inside(pts, ORIGIN_TOL_M).mean())
                    det["tolerance_m"] = ORIGIN_TOL_M
                    if "open_top_window" in how and float(pts[:, 2].min()) > self._open_rim.get(b, np.inf) + ORIGIN_TOL_M:
                        frac = 0.0  # over the rim window but not resting in it (held above / on something else)
                        det["unsupported_above_rim"] = True
                det["substrate"] = "deformable_points"
                return frac, det
            if self.is_family(a):
                lo_ = self.link_origins(a)
                det["substrate"] = f"link_origins({len(lo_)})"
                det["tolerance_m"] = ORIGIN_TOL_M
                return float(inside(lo_, ORIGIN_TOL_M).mean()), det
            o = self.origin(a)
            self._pocket_dbg = None
            if getattr(self, "_bag_pocket", None) is not None and "bag_pocket" in how:
                # a rigid thing in a bag: its origin in the bag's box, and its CENTRE between the films (an origin on
                # the base sits on the bottom film: 5c4a's clasps)
                # its CENTRE: the carrying body's collision box centre (d6784057: a tray whose open lid stands up --
                # the union AABB's centre sits above the tray, past the film over it)
                fr = self.body_of(a) or self.prim_of(a)
                fp, fq = self.pose(fr)
                _, allp, _ = self._collider_points_local(fr)
                c_w = qmat(fq) @ ((allp.min(axis=0) + allp.max(axis=0)) / 2) + fp
                # its collision CENTRE in the film's box (not its origin: d6784057's plastic_box origin sits 9 mm under
                # its own bottom, outside a film hugging it), between the films
                cib, cpk = bool(box_inside(c_w, ORIGIN_TOL_M)[0]), bool(self._bag_pocket(c_w)[0])
                frac = float(cib and cpk)
                det["bag_test_point"] = "collision_centre"
                det["centre"] = {"in_film_box": cib, "pocketed": cpk, "film_counts": self._pocket_dbg,
                                 "xyz": [round(float(v), 4) for v in c_w]}
                # and the film must not run THROUGH it (00be8c5b: film on both sides of a case's centre, but passing
                # through the shut case): no film point inside its colliders or a hollow it encloses (an open tray's
                # hollow, d6784057, is outside it)
                n_pen = int(self._film_inside_item(a, self._bag_points_now))
                det["film_points_inside_item"] = n_pen
                # and the film must hold it up (film agent's rule, 2026-11-12: 019fdcba's badge went through the film
                # and lay on the table beside the film's flat edge -- film both sides of its centre within the ray
                # radius, none under it): some film point inside its shrunk xy footprint at or below its lowest point
                # -- along the BAG'S NORMAL, its footprint in the film's plane (a bag lying tilted, 5c4a's at ~15 deg:
                # world z put the film under a clasp's shrunk footprint above its lowest corner)
                full = self.points(a, full=True)
                film = self._bag_points_now
                supported, sdet = film_support(full, film, self._bag_normal)
                det.update(sdet)
                if not supported:
                    frac = 0.0
                if n_pen:
                    frac = 0.0
            else:
                frac = float(inside(o, ORIGIN_TOL_M)[0])
                if frac and args.get("support") == "floor_or_contents":
                    # per-check option (eval_2 20747e74, user decision 2026-11-13): also RESTING -- its lowest
                    # collision point on another collider's top (the container's floor or its contents) under its
                    # footprint, gap in [-3 mm, support_gap_m]
                    sup = self._support_under(a, float(args.get("support_gap_m", 0.005)))
                    det["support"] = sup
                    if sup.get("body") is None:
                        frac = 0.0
                if frac and "open_top_window" in how:
                    low = float(self.points(a, full=True)[:, 2].min())
                    if low > self._open_rim.get(b, np.inf) + ORIGIN_TOL_M:
                        frac = 0.0
                        det["unsupported_above_rim"] = True
                det["pocket"] = self._pocket_dbg
            vp = self.points(a)
            det.update(substrate="rigid_origin", origin=[round(v, 4) for v in o], tolerance_m=ORIGIN_TOL_M,
                       vertex_fraction=round(float(inside(vp).mean()), 4))
            return frac, det
            if self.is_family(a):
                lo_ = self.link_origins(a)
                det["substrate"] = f"link_origins({len(lo_)})"
                return float(np.all((lo_ >= lo) & (lo_ <= hi), axis=1).mean()), det
            o = self.origin(a)
            frac = float(np.all((o >= lo) & (o <= hi)))
            vp = self.points(a)
            det.update(substrate="rigid_origin", origin=[round(v, 4) for v in o],
                       vertex_fraction=round(float(np.all((vp >= lo) & (vp <= hi), axis=1).mean()), 4))
            return frac, det
        if m == "height" and args.get("method") == "plane_offset":
            # a deformable's set a_set off the plane fitted (SVD) through set b_set of b (b defaults to a): the MEAN
            # PERPENDICULAR distance of a_set's points from that plane (GX011116's sleeve opening: broad_top off the
            # broad_bottom plane, fixer6b 2026-11-14). Along the plane's own normal, so a sleeve collapsed by shear
            # (top layer slid sideways onto the bottom one) reads its few-mm layer gap, not the slide.
            bb = b if isinstance(b, str) and b else a
            if args.get("reference") not in (None, bb):
                raise Unmeasurable(f"plane_offset: reference={args['reference']!r} is not the plane's object {bb!r} "
                                   "(name it as b)")
            drop = [k for k in ("point", "point_a", "point_b", "relative_to", "axis", "absolute", "statistic") if k in args]
            if drop:
                raise Unmeasurable(f"height method plane_offset does not read {drop}")
            ia = self._particle_set(a, args, ("a_set",))
            ib = self._particle_set(bb, args, ("b_set",))
            if ia is None or ib is None:
                raise Unmeasurable("height method plane_offset needs a_set and b_set (manifest particle_sets)")
            Pa = self.deform_points(self.deformable_of(a))[ia]
            Pb = self.deform_points(self.deformable_of(bb))[ib]
            if len(Pb) < 3:
                raise Unmeasurable(f"plane_offset: b_set {args['b_set']!r} has {len(Pb)} points (a plane needs 3)")
            cb = Pb.mean(axis=0)
            _, sv, Vt = np.linalg.svd(Pb - cb, full_matrices=False)
            nrm = Vt[-1] / (np.linalg.norm(Vt[-1]) or 1.0)
            d = (Pa - cb) @ nrm
            return float(np.abs(d).mean()), {"mode": "plane_offset(mean |perpendicular distance| of a_set from b_set's "
                                                     "fitted plane)", "normal": [round(x, 4) for x in nrm],
                                             "b_plane_rms_m": round(float(sv[-1] / np.sqrt(len(Pb))), 5),
                                             "signed_mean_m": round(float(d.mean()), 5), "n_a": len(Pa), "n_b": len(Pb)}
        for alias, name in (("particle_set_a", "a_set"), ("particle_set_b", "b_set")):  # GX011116's spelling
            if alias in args and name not in args:
                args = {**{k: v for k, v in args.items() if k != alias}, name: args[alias]}
        feats = [k for k in ("feature_a", "feature_b", "a_feature", "b_feature", "a_set", "b_set") if k in args]
        if feats:
            # named particle sets through the bundle's manifest "particle_sets" {object: {set: [vertex index]}} (fixer's
            # exporter extension, 2026-11-13); a set the bundle does not carry stays UNMEASURABLE (never an
            # origin-distance stand-in)
            if m != "distance":
                raise Unmeasurable(f"named particle sets ({', '.join(f'{k}={args[k]!r}' for k in feats)}) only for distance")
            ia = self._particle_set(a, args, ("feature_a", "a_feature", "a_set"))
            ib = self._particle_set(b, args, ("feature_b", "b_feature", "b_set"))
            args = {k: v for k, v in args.items() if k not in feats}
            if ia is not None:
                args["a_points"] = ia
            if ib is not None:
                args["b_points"] = ib
        if m == "distance" and ("point_a" in args or "point_b" in args):
            both = [k for k, pk in (("a_points", "point_a"), ("b_points", "point_b")) if k in args and pk in args]
            if both:  # a landmark AND a particle set on the same side: one of them would be dropped
                raise Unmeasurable(f"distance: {both} given together with point_a/point_b on the same side")

            def _set_centroid(obj, key):  # a named particle set given with a landmark on the other side
                return self.deform_points(self.deformable_of(obj))[args[key]].mean(axis=0)
            pa = self.landmark(a, args["point_a"]) if "point_a" in args else \
                (_set_centroid(a, "a_points") if args.get("a_points") else self.origin(a))
            if "point_b" in args:
                pb = self.landmark(b, args["point_b"])
            elif args.get("b_points"):
                pb = _set_centroid(b, "b_points")  # GX011139: pump barrel landmark to the ball's 1-vertex valve set
            elif isinstance(b, dict) and "point" in b:
                pb = self.surface + np.asarray(b["point"], float)
            else:
                pb = self.origin(b)
            self._distance_refuse(args, ("a_offset", "b_offset", "reduction"), "with point_a/point_b")
            v, ax = self._axes_norm(pa - pb, args)
            return v, {"mode": "landmarks(body frame)" + (f"({ax})" if ax else ""), "pa": [round(x, 5) for x in pa],
                       "pb": [round(x, 5) for x in pb]}
        if m == "distance":
            if isinstance(args.get("a_points"), str) or isinstance(args.get("b_points"), str):
                raise Unmeasurable(f"named point sets ({args.get('a_points')!r} / {args.get('b_points')!r}) are the twin's "
                                   "own particle grids, not in the exported bundle")
            if "a_points" in args or "b_points" in args:
                pa, pb = self.points(a, full=True), self.points(b, full=True)
                ia, ib = args.get("a_points"), args.get("b_points")
                ca = pa[ia].mean(axis=0) if ia else pa.mean(axis=0)
                cb = pb[ib].mean(axis=0) if ib else pb.mean(axis=0)
                red = args.get("reduction", "centroid_distance")
                if red not in ("centroid_distance", None):
                    raise Unmeasurable(f"distance reduction {red!r} not implemented")
                self._distance_refuse(args, ("a_offset", "b_offset"), "with particle sets")
                v, ax = self._axes_norm(ca - cb, args)
                return v, {"mode": "point_centroids" + (f"({ax})" if ax else ""),
                           "n_a": len(ia) if ia else len(pa), "n_b": len(ib) if ib else len(pb),
                           "n_a_mesh": len(pa), "n_b_mesh": len(pb)}
            if isinstance(b, dict) or (isinstance(b, str) and b in (self.info.get("regions") or {})):
                self._distance_refuse(args, ("a_offset", "b_offset", "axes", "reduction"), "to a point / region")
            if isinstance(b, dict) and "point" in b:
                v = float(np.linalg.norm(self.origin(a) - (self.surface + np.asarray(b["point"], float))))
                return v, {"mode": "origin_to_point(work_surface frame)"}
            if isinstance(b, dict) or (isinstance(b, str) and b in (self.info.get("regions") or {})):
                # a region (scene.py RegionSpec, or inline ranges): its CENTRE -- frame origin + box centre, the
                # world-axis box containment uses; detail also gives the distance to the box (0 inside)
                # RegionSpec's own words: ranges "in the frame of whatever it is attached to" -- for a distance (no RSS
                # implementation to match) the box is taken in the frame's full pose, rotation included
                # (calibrated: openaoe 019fda26's sockets on a yawed housing match their plugs only so)
                reg = b if isinstance(b, dict) else self.info["regions"][b]
                xy = reg.get("xy_ranges") or reg.get("ranges")
                z = reg.get("z_range", (0.0, 0.15))
                frame = reg.get("frame", "")
                llo = np.array([min(xy[0], xy[2]), min(xy[1], xy[3]), min(z)], float)
                lhi = np.array([max(xy[0], xy[2]), max(xy[1], xy[3]), max(z)], float)
                if frame:
                    fb = self.body_of(frame) or self.prim_of(frame)
                    fp, fq = self.pose(fb)
                    fp = self.origin(frame) if self.is_family(frame) else fp
                else:
                    fp, fq = self.surface, np.array([0, 0, 0, 1.0])
                oa = self.origin(a)
                local = (oa - fp) @ qmat(fq)  # a's origin in the frame
                cl = (llo + lhi) / 2
                v = float(np.linalg.norm(local - cl))
                gap = float(np.linalg.norm(np.maximum(0.0, np.maximum(llo - local, local - lhi))))
                if isinstance(self._cur_value, (int, float)) and float(self._cur_value) <= SLAB_GAP_MAX_M:
                    # a contact-scale threshold to a region means "in / at it": the distance to its box, 0 inside
                    # (c06c7816: mailers <= 1 cm of a 0.4 x 0.4 x 0.25 m output region)
                    return gap, {"mode": "distance_to_region_box(frame pose)", "frame": frame or "work_surface",
                                 "centre_distance": round(v, 5)}
                return v, {"mode": "origin_to_region_centre(frame pose)", "frame": frame or "work_surface",
                           "distance_to_box": round(gap, 5), "centre": [round(x, 4) for x in fp + qmat(fq) @ cl]}
            bspec = ((self.info.get("bodies") or {}).get(b) or {}) if isinstance(b, str) else {}
            bkind = str(bspec.get("kind", ""))
            # a support slab: an rss.slab (StaticSpec), or a static body declared as a box (half extents) without a
            # cavity (3f3b9721's marble_table)
            contact_scale = isinstance(self._cur_value, (int, float)) and float(self._cur_value) <= SLAB_GAP_MAX_M
            if contact_scale and ("Static" in bkind or (bspec.get("static") and bspec.get("half") and not bspec.get("cavity"))):
                self._distance_refuse(args, ("a_offset", "b_offset", "axes", "reduction"), "as a surface gap to a slab")
                # b is a support slab (rss.slab / StaticSpec): the gap between a's collision surface and the slab's
                # box ("closest surface gap ... over the tabletop", 3f3b9721's notes); 0 when resting on it
                spec = (self.info.get("bodies") or {}).get(b) or {}
                if spec.get("half") and spec.get("pose"):
                    c = self.surface + np.asarray(spec["pose"][:3], float)
                    q = np.asarray(spec["pose"][3:7], float) if len(spec["pose"]) >= 7 else np.array([0, 0, 0, 1.0])
                    hb = np.asarray(spec["half"], float)
                    L = (self.points(a, full=True) - c) @ qmat(q)
                    gap = np.linalg.norm(np.maximum(0.0, np.abs(L) - hb), axis=1)
                    return float(gap.min()), {"mode": "surface_gap_to_slab(spec box)", "slab_centre": c.round(4).tolist()}
                lo, hi = self.aabb(b)
                P = self.points(a, full=True)
                gap = np.linalg.norm(np.maximum(0.0, np.maximum(lo - P, P - hi)), axis=1)
                return float(gap.min()), {"mode": "surface_gap_to_slab(aabb)"}
            oa, ob = self.origin(a), self.origin(b)
            det0 = {}
            if args.get("b_offset") is not None:
                # a point given in b's frame (GX011106: a crate-local slot)
                fb = self.body_of(b) or self.prim_of(b)
                ob = ob + qmat(self.pose(fb)[1]) @ np.asarray(args["b_offset"], float)
                det0["b_point"] = [round(x, 4) for x in ob]
            if args.get("a_offset") is not None:
                fa = self.body_of(a) or self.prim_of(a)
                oa = oa + qmat(self.pose(fa)[1]) @ np.asarray(args["a_offset"], float)
            axes = args.get("axes")
            if isinstance(axes, (list, tuple)):
                axes = "".join(str(c) for c in axes)
            if isinstance(axes, str) and axes and set(axes) <= set("xyz"):
                # a planar / per-axis distance (EM1-0699: axes "xy", the lid off the jar sideways)
                idx = ["xyz".index(c) for c in axes]
                return float(np.linalg.norm((oa - ob)[idx])), {"mode": f"origin_distance({axes})", **det0}
            if det0:
                return float(np.linalg.norm(oa - ob)), {"mode": "origin_distance(offset)", **det0}
            v = float(np.linalg.norm(oa - ob))
            det = {"mode": "origin_distance"}
            try:
                la, ha = self.aabb(a)
                lb, hb = self.aabb(b)
                det["aabb_centre_distance"] = round(float(np.linalg.norm((la + ha) / 2 - (lb + hb) / 2)), 5)
                pa, pb = self.points(a), self.points(b)
                det["closest_point_gap"] = round(float(np.sqrt(((pa[:, None, :] - pb[None]) ** 2).sum(-1).min())), 5)
            except Exception:  # noqa: BLE001
                pass
            return v, det
        if m == "height" and ("point_a" in args or "point_b" in args):
            pa = self.landmark(a, args["point_a"]) if "point_a" in args else self.origin(a)
            if b:
                pb = self.landmark(b, args["point_b"]) if "point_b" in args else self.origin(b)
            else:
                pb = np.array(self.surface, float)
            ax = args.get("axis", "z")
            axv = np.eye(3)["xyz".index(ax)] if isinstance(ax, str) and ax in ("x", "y", "z") else np.asarray(ax, float)
            v = float((pa - pb) @ (axv / np.linalg.norm(axv)))
            if args.get("absolute"):
                v = abs(v)
            return v, {"mode": "landmarks(body frame) along axis", "pa": [round(x, 5) for x in pa],
                       "pb": [round(x, 5) for x in pb], "absolute": bool(args.get("absolute"))}
        if m == "height" and any(k in args for k in ("feature", "method", "reference")):
            # never measure something else silently (GX011116's height(feature=sleeve_opening_height) read the origin)
            raise Unmeasurable(f"height feature/method {args.get('feature') or args.get('method')!r} not implemented "
                               "(the twin's own geometry, not in the bundle)")
        if m == "height" and args.get("statistic") is not None:
            st = args["statistic"]
            if st != "z_extent":
                raise Unmeasurable(f"height statistic {st!r} not implemented")
            # its vertical extent: max z - min z over its points (a deformable's / inflatable's vertices, else its
            # collision points at its live pose) -- GX011139's inflatable shell, 2026-11-13
            pts = self.points(a, full=True)
            return float(pts[:, 2].max() - pts[:, 2].min()), {"mode": "z_extent(max z - min z of its points)",
                                                               "n_points": int(len(pts))}
        if m == "height":
            o = self.origin(a)
            det = {"origin_z": round(float(o[2]), 5), "work_surface_z": float(self.surface[2])}
            if b:
                # above b: an object's ORIGIN (the builders' "signed world z(a) - z(b)" between body origins,
                # caryx EM1-0586 -- a bottle in a dish's recessed well), a support slab's TOP face ("above the
                # tabletop", EM1-0721; 6172fe's dustpan on its table)
                kind = str(((self.info.get("bodies") or {}).get(b) or {}).get("kind", ""))
                support = "Static" in kind if kind else not self.body_of(b)
                if not support and self.deformable_of(b) is None:
                    ref = float(self.origin(b)[2])
                    det["b_ref"] = "origin"
                else:
                    ref = float(self.aabb(b)[1][2])
                    det["b_ref"] = "top"
                det["b_ref_z"] = round(ref, 5)
                return float(o[2]) - ref, det
            sz = float(self.surface[2])
            if args.get("_world_z"):
                det["frame"] = "world (frame: world)"
                return float(o[2]), det
            if sz > 0.1 and isinstance(self._cur_value, (int, float)) and float(self._cur_value) >= sz:
                # a threshold at or above the bench height itself is a WORLD z (63eb4b3d: "world-frame card
                # centroid z >= 0.81 m, against a bench surface at 0.75 m"); smaller ones are above the bench
                det["frame"] = "world (threshold >= work-surface z)"
                return float(o[2]), det
            det["frame"] = "work_surface"
            return float(o[2]) - sz, det
        if m == "fill_fraction":
            # the share of a's particles (a granular / particle body, or any deformable's points) inside b (a region,
            # an inline box, or a container) -- containment's point test, 2026-11-13 (GX011574)
            if self.deformable_of(a) is None:
                raise Unmeasurable(f"fill_fraction: {a!r} has no particles (not a particle / deformable body)")
            v, det = self._value("containment", {k: v_ for k, v_ in args.items() if k != "history"})
            dpath = self.deformable_of(a)
            det = {**(det or {}), "mode": "particles_inside_b / all particles", "n_particles": int(len(self.deform_points(dpath)))}
            if dpath in self.granular:
                det["note"] = "Newton MPM points: PhysX does not step them; their positions are as posed"
            return v, det
        if m == "speed":
            v, why = self._speed(a)
            return v, ({"note": why} if why else {"mode": f"net_displacement_over_{SPEED_WINDOW_S}s"})
        if m == "upright":
            d = self.deformable_of(a)
            axis_name = args.get("axis") if isinstance(args.get("axis"), str) else None
            akind = str(((self.info.get("bodies") or {}).get(a) or {}).get("kind", "")) if isinstance(a, str) else ""
            if d is not None and axis_name is None and args.get("local_axis") is None and "bag" in akind.lower() \
                    and not (isinstance(b, str) and b) and str(self._units or "").lower() not in ("rad", "deg"):
                # a bag's "upright" is mouth above its sewn bottom (b0d62's builders: "a rigid-body quaternion is
                # not meaningful"; 39fc7ea2 / 81aae read a flat pouch as upright by its film normal)
                axis_name = "sewn_bottom_to_mouth"
            if axis_name:
                if d is None or "mouth" not in axis_name:
                    raise Unmeasurable(f"upright axis {axis_name!r} not defined for {a!r}")
                # rss.bag's own frame: local +x runs from the sewn (closed) end to the mouth
                # (robosimstudio_materials/bag.py). The builders' definition: dot(normalize(mouth centroid - sewn
                # bottom centroid), world up), on the same particles as they move.
                ref = self.deform_ref.get(d)
                cur = self.deform_points(d)
                if ref is None or len(cur) != len(ref):
                    raise Unmeasurable(f"upright of {a!r}: no start shape to find its sewn end and mouth")
                q0 = ((self.info.get("bodies") or {}).get(a) or {}).get("quat") or [0, 0, 0, 1]
                d0 = qmat(q0) @ np.array([1.0, 0.0, 0.0])
                proj = (ref - ref.mean(axis=0)) @ d0
                lo_q, hi_q = np.quantile(proj, [0.1, 0.9])
                bottom, mouth = proj <= lo_q, proj >= hi_q
                v = cur[mouth].mean(axis=0) - cur[bottom].mean(axis=0)
                val = float(v[2] / (np.linalg.norm(v) or 1.0))
                return val, {"mode": "bag sewn_bottom->mouth (10% end bands)", "n_bottom": int(bottom.sum()),
                             "n_mouth": int(mouth.sum())}
            if d is not None:
                ref = self.deform_ref.get(d)
                if ref is None:
                    raise Unmeasurable(f"upright of deformable {a!r}: no start shape captured")
                cur = self.deform_points(d)
                if len(cur) != len(ref):
                    raise Unmeasurable(f"upright of deformable {a!r}: point count changed")
                # best-fit rotation of its points since the start (Kabsch), times its spec's start orientation
                A, B = ref - ref.mean(axis=0), cur - cur.mean(axis=0)
                U, _, Vt = np.linalg.svd(A.T @ B)
                D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
                Rfit = Vt.T @ D @ U.T
                q0 = ((self.info.get("bodies") or {}).get(a) or {}).get("quat") or [0, 0, 0, 1]
                R = Rfit @ qmat(q0)
                return float(R[2, 2]), {"mode": "deformable_kabsch_x_spec_quat", "spec_quat": q0,
                                        "fit_rotation_deg": round(math.degrees(math.acos(max(-1, min(1, (np.trace(Rfit) - 1) / 2)))), 2)}
            body = self.body_of(a) or self.prim_of(a)
            R = qmat(self.pose(body)[1])
            units = str(self._units or "").lower()
            # a's local axis: args local_axis / axis (a vector), else +z -- in EVERY branch (2026-11-13: with b the
            # axis was dropped, 019fef18's upright(hard_drive, countertop, axis=[0,0,-1]) measured +z vs +z)
            # a's local axis: local_axis / axis / axis_a (a vector), else +z; b's local axis: axis_b, else +z
            # (2026-11-13: GX011103 wrote axis_a / axis_b, which were ignored -- +z vs +z read -1 for flipped pins)
            unknown = [k for k in args if k.startswith("axis") and k not in ("axis", "axis_a", "axis_b")]
            if unknown:
                raise Unmeasurable(f"upright: axis argument(s) {unknown} not understood (axis / local_axis / axis_a / axis_b)")
            la = np.asarray(args.get("local_axis") or (args.get("axis") if not isinstance(args.get("axis"), str) else None)
                            or args.get("axis_a") or [0, 0, 1], float)
            la = la / (np.linalg.norm(la) or 1.0)
            lb = np.asarray(args.get("axis_b") or [0, 0, 1], float)
            lb = lb / (np.linalg.norm(lb) or 1.0)
            if args.get("horizontal_project") and ((isinstance(b, str) and b) or units in ("rad", "deg", "degree", "degrees")):
                raise Unmeasurable("upright: horizontal_project is only defined against world_axis (no b, cos units)")
            if (isinstance(b, str) and b) and units not in ("rad", "deg", "degree", "degrees"):
                # against b, as a FRACTION: cos between a's local axis and b's local +z (GX011061: "dot product of
                # box local +z and world +z", b = the floor)
                Rb = qmat(self.pose(self.body_of(b) or self.prim_of(b))[1])
                return float((R @ la) @ (Rb @ lb)), {"body": body, "mode": "cos(a local axis, b local axis)",
                                                    "local_axis": la.tolist(), "b_axis": lb.tolist()}
            if units in ("rad", "deg", "degree", "degrees"):
                # an ANGLE between a's local +z and b's local +z (world +z without b), in the check's units
                ref = qmat(self.pose(self.body_of(b) or self.prim_of(b))[1]) @ lb if isinstance(b, str) and b \
                    else np.array([0, 0, 1.0])
                ang = math.acos(float(np.clip((R @ la) @ ref, -1, 1)))
                if units.startswith("deg"):
                    ang = math.degrees(ang)
                return ang, {"body": body, "mode": f"angle_between_local_z({'deg' if units.startswith('deg') else 'rad'})",
                             "relative_to": b or "world +z"}
            wa = np.asarray(args.get("world_axis") or [0, 0, 1], float)
            ax = R @ la
            if args.get("horizontal_project"):
                # a YAW check that lean must not affect (fixer 2l, e77b8baf leaning nested discs, 2026-11-13): a's
                # axis projected on the world xy plane, normalised, against world_axis
                ax = np.array([ax[0], ax[1], 0.0])
                n = float(np.linalg.norm(ax))
                if n < 1e-6:
                    raise Unmeasurable("upright: horizontal_project of a vertical axis is undefined")
                ax = ax / n
            v = float(ax @ (wa / np.linalg.norm(wa)))
            if args.get("unsigned"):
                v = abs(v)
            return v, {"body": body, "local_axis": la.tolist(), "world_axis": wa.tolist(),
                       **({"horizontal_project": True} if args.get("horizontal_project") else {})}
        if m == "wiped_with":
            # contact-sweep coverage (Level 2 history; 2026-11-13, eval_2 15510f07): the share of b's TOP surface cells
            # (cell_m grid over its collision points within top_band_m of its top) that a's contact points -- its
            # particles (cloth) or collision points within contact_m above that surface -- have touched since the start
            cell = float(args.get("cell_m", 0.01))
            band = float(args.get("top_band_m", 0.004))
            contact = float(args.get("contact_m", 0.004))
            bp = self.points(b, full=True)
            top = float(bp[:, 2].max())
            tp = bp[bp[:, 2] >= top - band]
            lo_xy = tp[:, :2].min(axis=0)
            key = f"__wipe__{a}__{b}"
            if not hasattr(self, "_wipes"):
                self._wipes = {}
            st = self._wipes.setdefault(key, {"cells": None, "swept": set()})
            cells = {tuple(c) for c in np.floor((tp[:, :2] - lo_xy) / cell).astype(int)}
            st["cells"] = cells if st["cells"] is None else st["cells"] | cells
            ap = self.deform_points(self.deformable_of(a)) if self.deformable_of(a) is not None else self.points(a, full=True)
            near = ap[(ap[:, 2] >= top - band) & (ap[:, 2] <= top + contact)]
            touched = {tuple(c) for c in np.floor((near[:, :2] - lo_xy) / cell).astype(int)} & st["cells"]
            st["swept"] |= touched
            cov = len(st["swept"]) / max(1, len(st["cells"]))
            return float(cov), {"mode": "contact-sweep coverage of b's top surface", "cells": len(st["cells"]),
                                "swept": len(st["swept"]), "touching_now": len(touched), "cell_m": cell}
        if m == "joint_cycles":
            # full cycles of a joint coordinate since the episode start: >= high, down to <= low, back to >= high
            # (GX011139's pump strokes). Counted at every sample; Level 1 defers it (history count_over_episode)
            q, det = self.joint_position(a, args.get("joint"))
            hi_, lo_ = float(args["high"]), float(args["low"])
            key = f"__cyc__{a}__{args.get('joint')}"
            if not hasattr(self, "_cycles"):
                self._cycles = {}
            st = self._cycles.setdefault(key, {"armed": None, "n": 0, "t": None})
            if st["t"] != getattr(self, "t", None):
                st["t"] = getattr(self, "t", None)
                if q >= hi_:
                    if st["armed"] == "low":
                        st["n"] += 1
                    st["armed"] = "high"
                elif q <= lo_ and st["armed"] == "high":
                    st["armed"] = "low"
            return float(st["n"]), {**(det or {}), "mode": "full cycles high->low->high", "q": q, "phase": st["armed"]}
        if m == "joint_position":
            return self.joint_position(a, args.get("joint"))
        if m == "hands_clear":
            emb = {self.robot, "robot", "embodiment"}
            tcps = self.tcps()
            if not tcps:
                return float("inf"), {"note": "no arm articulation: no hands"}
            parts = [a] if a and a not in emb else []
            if not parts:  # the embodiment itself: every dynamic object
                parts = [p.rsplit("/", 1)[-1] for p in self.rigid if p.startswith("/root/Objects/") and p.count("/") == 3]
            best, who = float("inf"), None
            for name in parts:
                o = self.origin(name)
                for arm, tcp in tcps.items():
                    dd = float(np.linalg.norm(o - tcp))
                    if dd < best:
                        best, who = dd, (name, arm)
            return best, {"nearest": who, "tcp": "finger midpoint (approx.)"}
        if m == "encircles":
            return self._encircles(a, b, args)
        if m == "mechanism_state":
            return self.mechanism_state(a, args)
        raise Unmeasurable(f"measure {m!r} not implemented")


# ----------------------------------------------------------------------------------------------- holds
class HoldTracker:
    """Per check, every sample's (t, result); ``verdict(t_end)`` judges each check over its last hold_s window."""

    def __init__(self, checks):
        self.checks = checks
        self.samples: list[list] = [[] for _ in checks]

    def add(self, t, results):
        for i, r in enumerate(results):
            self.samples[i].append((t, r))

    def verdict(self, t_end=None, window_from=None):
        out = []
        for c, ss in zip(self.checks, self.samples):
            if not ss:
                out.append({"check": c, "value": None, "pass": None, "detail": {"unmeasurable": "no samples"}})
                continue
            h = float(c.get("hold_s") or 0.0)
            te = ss[-1][0] if t_end is None else t_end
            if (c.get("args") or {}).get("temporal") == "ever_for_hold_s" and window_from is None:
                # latched: true once it has held continuously for hold_s at any time in the run
                run_start, latched = None, False
                for t, r in ss:
                    if r["pass"]:
                        run_start = t if run_start is None else run_start
                        if t - run_start >= h - 1e-9:
                            latched = True
                    else:
                        run_start = None
                last = ss[-1][1]
                det = {**(last["detail"] or {}), "temporal": "ever_for_hold_s"}
                if not latched:
                    # an event that must have happened at some point (EM1-0306's lift): a goal-state run shows only
                    # the end state, so this is deferred to Level 2, not failed
                    det["history_deferred"] = sorted(set(det.get("history_deferred", [])) | {"temporal"})
                out.append({"check": c, "value": last["value"], "pass": True if latched else None,
                            "n_samples": len(ss), "detail": det})
                continue
            if window_from is not None:
                win = [r for t, r in ss if window_from - 1e-9 <= t <= window_from + h + 1e-9]
            else:
                win = [r for t, r in ss if t >= te - h - 1e-9]
            win = [r for r in win if not (r["value"] is None and "two samples" in json.dumps(r["detail"]))] or win
            passes = [r["pass"] for r in win]
            ok = None if any(p is None for p in passes) else all(passes)
            last = win[-1]
            vals = [r["value"] for r in win if isinstance(r["value"], (int, float))]
            rec = {"check": c, "value": last["value"], "pass": ok, "n_samples": len(win), "detail": last["detail"]}
            if vals:
                rec["window_min"], rec["window_max"] = round(min(vals), 6), round(max(vals), 6)
                # report the value the decision rests on -- the window's WORST against the op (2026-11-13: d69e00640
                # reported its final 1.0 while an earlier sample in the hold window failed); the last sample is kept
                op = str(c.get("op", ""))
                if len(vals) == len(win) and op in (">=", ">", "<=", "<"):
                    rec["final_value"] = last["value"]
                    rec["value"] = rec["window_min"] if op in (">=", ">") else rec["window_max"]
                    rec["value_basis"] = "hold-window worst"
            else:
                rec["window_values"] = sorted({str(r["value"]) for r in win})
            if ok is False and "value_basis" not in rec:
                bad = next((r for r in win if r["pass"] is False), None)
                if bad is not None and bad is not last:
                    rec["final_value"] = last["value"]
                    rec["value"] = bad["value"]
                    rec["value_basis"] = "first failing sample in the hold window"
            if ok is None:
                rec["unmeasurable"] = next((r["detail"].get("unmeasurable") for r in win if r["pass"] is None
                                            and isinstance(r["detail"], dict) and r["detail"].get("unmeasurable")),
                                           "a sample could not be judged")
            out.append(rec)
        return out
