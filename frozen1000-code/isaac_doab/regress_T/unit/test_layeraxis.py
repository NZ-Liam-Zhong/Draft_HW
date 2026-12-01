"""Release O: bag_pocket's layer axis (fixer 1ak, 2dc16d71's standing collection sack). _bag_axis takes twin_info's
per-bag layer axis (spec frame) carried by the film's best-fit rotation; a stock bag (+z) is identical to before."""
import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de


def rotx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class S:
    def __init__(s, info, ref):
        s.info, s.deform_ref = info, {"/pts": ref}


rng = np.random.default_rng(0)
# a standing sack: two walls at y = +-0.05 (its layers), 0.2 x 0.15 (x, z)
g = np.stack(np.meshgrid(np.linspace(-0.1, 0.1, 9), np.linspace(0.0, 0.15, 7)), -1).reshape(-1, 2)
sack = np.concatenate([np.c_[g[:, 0], np.full(len(g), y), g[:, 1]] for y in (0.05, -0.05)])
flat = np.concatenate([np.c_[g[:, 0], g[:, 1] - 0.075, np.full(len(g), z)] for z in (0.004, -0.004)])
R = rotx(0.3)


def run(info, ref, name="b", turn=True):
    sc = S(info, ref)
    cur = ref @ R.T if turn else ref.copy()
    n, r = de.Scene._bag_axis(sc, name, "/pts", cur)
    return n, getattr(sc, "_bag_layer_axis", "unset"), r


old_n = None
# 1. stock bag: layer axis +z -> exactly the old normal (spec +z carried)
n, la, r = run({"bodies": {"b": {"quat": [0, 0, 0, 1]}}, "layer_axes": {"b": [0.0, 0.0, 1.0]}}, flat)
print("LAYERAXIS stock bag: layer axis == film normal (identical to Release N)",
      "PASS" if la is not None and np.allclose(la, n, atol=1e-12) and np.allclose(n, R @ [0, 0, 1], atol=1e-9) else f"FAIL {la} {n}")
# 2. standing sack: layer axis +y carried by the same rotation; the support normal stays spec +z
n, la, r = run({"bodies": {"b": {"quat": [0, 0, 0, 1]}}, "layer_axes": {"b": [0.0, 1.0, 0.0]}}, sack)
print("LAYERAXIS standing sack: layer axis = R @ +y, support normal = R @ +z",
      "PASS" if np.allclose(la, R @ [0, 1, 0], atol=1e-9) and np.allclose(n, R @ [0, 0, 1], atol=1e-9) else f"FAIL {la} {n}")
# 3. the spec quat is applied to the layer axis as to the normal (a bag spec turned 90 deg about z)
q = [0, 0, np.sin(np.pi / 4), np.cos(np.pi / 4)]
n, la, r = run({"bodies": {"b": {"quat": q}}, "layer_axes": {"b": [0.0, 1.0, 0.0]}}, sack, turn=False)
print("LAYERAXIS spec quat applied: +y of a spec turned 90 deg about z is -x",
      "PASS" if np.allclose(la, [-1, 0, 0], atol=1e-9) else f"FAIL {la}")
# 4. twin_info could not read this bag's axis -> refused, never assumed
for errs, tag in (({"b": "TypeError: x"}, "this bag"), ({"*": "import failed"}, "all bags")):
    try:
        run({"bodies": {"b": {}}, "layer_axes": {}, "layer_axes_errors": errs}, flat)
        print(f"LAYERAXIS unreadable axis ({tag}) is refused", "FAIL (measured)")
    except de.Unmeasurable:
        print(f"LAYERAXIS unreadable axis ({tag}) is refused", "PASS")
# 5. no layer_axes field at all (an Isaac-native eval package's doab_info): spec +z, as before
n, la, r = run({"bodies": {"b": {}}}, flat)
print("LAYERAXIS no layer_axes field (eval package): stock +z kept", "PASS" if la is None else f"FAIL {la}")
# 6. the pocket rule itself along each axis: a point between the walls has film on both sides along +y, not along +z
x = np.array([0.0, 0.0, 0.075]); rr = 0.03
def both(B, ax):
    rel = B - x; al = rel @ ax; lat = np.linalg.norm(rel - np.outer(al, ax), axis=1); near = al[lat <= rr]
    return bool((near > 0).any() and (near < 0).any())
print("LAYERAXIS point between a sack's walls: both sides along +y, not along +z",
      "PASS" if both(sack, np.array([0, 1.0, 0])) and not both(sack, np.array([0, 0, 1.0])) else "FAIL")
