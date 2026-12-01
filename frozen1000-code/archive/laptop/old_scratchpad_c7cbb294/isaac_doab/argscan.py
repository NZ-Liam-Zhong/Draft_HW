"""argscan.py <dir>...: args keys per measure across task files, flagging keys doab_eval does not read."""
import collections, glob, json, sys
KNOWN = {"containment": {"a", "b", "region", "mode", "frame", "geometry"}, "distance": {"a", "b", "axes", "b_offset", "a_offset", "a_points", "b_points", "reduction", "history", "point_a", "point_b"},
         "height": {"a", "b", "point_a", "point_b", "axis", "absolute"}, "upright": {"a", "b", "axis", "local_axis", "world_axis", "unsigned"}, "speed": {"a"},
         "joint_position": {"a", "joint", "history", "part", "region", "near_m"}, "hands_clear": {"a", "b"},
         "mechanism_state": {"a", "sequence", "min_presses", "history"}, "encircles": {"a", "b", "axis"}}
seen = collections.Counter(); ex = {}
for d in sys.argv[1:]:
    for f in glob.glob(d + "/*.json"):
        try:
            t = json.load(open(f))
        except Exception:
            continue
        for c in (t.get("success") or {}).get("checks") or []:
            m = c.get("measure"); args = c.get("args") or {}
            for k in args:
                if k not in KNOWN.get(m, set()):
                    seen[(m, k)] += 1; ex.setdefault((m, k), (f.rsplit("/", 1)[-1][:45], json.dumps(c)[:220]))
            if m not in KNOWN:
                seen[(m, "*measure*")] += 1; ex.setdefault((m, "*measure*"), (f.rsplit("/", 1)[-1][:45], json.dumps(c)[:220]))
            if isinstance(args.get("b"), dict):
                for k in args["b"]:
                    if k not in {"ranges", "xy_ranges", "z_range", "frame", "point", "convention"}:
                        seen[(m, "b." + k)] += 1; ex.setdefault((m, "b." + k), (f.rsplit("/", 1)[-1][:45], json.dumps(c)[:220]))
print("unhandled:", len(seen))
for k, n in seen.most_common():
    print(n, k, *ex[k])
