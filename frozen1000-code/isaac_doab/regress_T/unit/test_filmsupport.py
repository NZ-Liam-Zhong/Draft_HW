import sys, types, math
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
g = np.linspace(-0.1, 0.1, 41)
bottom_film = np.array([[x, y, 0.0] for x in g for y in g])
top_film = np.array([[x, y, 0.02] for x in g for y in g])
film = np.vstack([bottom_film, top_film])
def wallet(z0, tilt_deg=0.0):
    """a 80 x 50 x 15 mm box with its bottom at z0; tilt about y"""
    c = np.array([[x, y, z] for x in (-0.04, 0.04) for y in (-0.025, 0.025) for z in (0.0, 0.015)])
    t = math.radians(tilt_deg); R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    c = c @ R.T
    return c + [0, 0, z0 - c[:, 2].min()]
tilted = [math.sin(math.radians(5)), 0.0, math.cos(math.radians(5))]  # a bag normal inherited 5 deg off (c06c7816)
cases = [
    ("resting 0.4 mm on the bottom film, true normal", wallet(0.0004), [0, 0, 1], True),
    ("resting 0.4 mm on the bottom film, normal 5 deg off (c06c7816) -> fallback supports", wallet(0.0004), tilted, True),
    ("pushed 5 mm THROUGH the bottom film, true normal", wallet(-0.005), [0, 0, 1], False),
    ("pushed 5 mm THROUGH the bottom film, normal 5 deg off -> fallback still fails", wallet(-0.005), tilted, False),
    ("pushed 2 mm through, normal 5 deg off", wallet(-0.002), tilted, False),
    ("floating 6 mm above the bottom film: the K base rule's verdict, unchanged (it tests through-the-film only)", wallet(0.006), tilted, True),
]
for name, it, n, want in cases:
    ok, det = de.film_support(it, film, n)
    print("FILMSUPTEST", name, "PASS" if ok == want else f"FAIL got {ok} {det}")
