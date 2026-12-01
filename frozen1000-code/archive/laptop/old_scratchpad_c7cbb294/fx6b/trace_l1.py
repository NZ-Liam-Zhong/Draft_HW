# trace_l1.py (fixer6b, diagnosis only): run the deployed level1.py with doab_eval.Scene._value wrapped to log every
# containment sample of TRACE_A (env) to TRACE_OUT (jsonl). Nothing deployed is modified.
import os, sys, json, runpy
doab = os.path.expanduser("~/rss/isaac_doab"); sys.path.insert(0, doab)
import doab_eval as de
A = os.environ.get("TRACE_A", "metal_bracket_001"); OUT = os.environ["TRACE_OUT"]
orig = de.Scene._value
def wrapped(self, m, args, *a, **k):
    r = orig(self, m, args, *a, **k)
    try:
        if m == "containment" and isinstance(args, dict) and args.get("a") == A:
            v, det = r if isinstance(r, tuple) else (r, None)
            with open(OUT, "a") as f:
                f.write(json.dumps({"v": v, "det": det}, default=str) + "\n")
    except Exception as e:  # noqa
        pass
    return r
de.Scene._value = wrapped
sys.argv = [os.path.join(doab, "level1.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
