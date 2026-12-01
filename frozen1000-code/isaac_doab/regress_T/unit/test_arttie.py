import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
def S(lower_at, issue=True):
    s = types.SimpleNamespace()
    s.info = {"pose_map_issues": {"clip": ["body 3: ambiguous (/root/Robots/Clip_2/upper at 0.00 mm, next at 0.00 mm)"] if issue else []}}
    s.rigid = ["/root/Robots/Clip_2/upper", "/root/Robots/Clip_2/lower", "/root/Objects/card"]
    pos = {"/root/Robots/Clip_2/upper": np.zeros(3), "/root/Robots/Clip_2/lower": np.asarray(lower_at, float), "/root/Objects/card": np.ones(3)}
    s.usd_pose = lambda p: (pos[p], np.array([0, 0, 0, 1.0]))
    s._kind = {}
    return s
r = de.Scene._articulation_tie(S([0, 0, 0]), "clip", ["/root/Robots/Clip_2/upper"])
print("ARTTIETEST a tie between two links of one clip -> the clip as a whole", "PASS" if r == ["/root/Robots/Clip_2"] else f"FAIL {r}")
r = de.Scene._articulation_tie(S([0, 0, 0.05]), "clip", ["/root/Robots/Clip_2/upper"])
print("ARTTIETEST links 50 mm apart: the matched link kept", "PASS" if r == ["/root/Robots/Clip_2/upper"] else f"FAIL {r}")
r = de.Scene._articulation_tie(S([0, 0, 0], issue=False), "clip", ["/root/Robots/Clip_2/upper"])
print("ARTTIETEST no ambiguity reported: the matched link kept", "PASS" if r == ["/root/Robots/Clip_2/upper"] else f"FAIL {r}")
