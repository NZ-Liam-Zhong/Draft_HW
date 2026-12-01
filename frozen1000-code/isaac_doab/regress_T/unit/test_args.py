import sys, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class S: pass
s = S()
def refused(m, args):
    try:
        de.Scene._value(s, m, args); return False
    except de.Unmeasurable:
        return True
    except Exception:
        return False
for k in ("frame", "surface_offset_b", "metric"):
    print("ARGTEST distance with unimplemented", k, "-> unmeasurable", "PASS" if refused("distance", {"a": "x", "b": "y", k: "z"}) else "FAIL")
seen = {}
class S2:
    def __getattr__(self, n):
        raise AttributeError(n)
s2 = S2()
try:
    de.Scene._value(s2, "distance", {"a": "x", "b": "y", "a_local": [0, 0, 1], "b_point": [0, 0, 0]})
except AttributeError as e:
    pass
except de.Unmeasurable as e:
    print("ARGTEST alias a_local/b_point not refused", "FAIL", e); sys.exit()
print("ARGTEST alias a_local/b_point accepted (not refused)", "PASS")
