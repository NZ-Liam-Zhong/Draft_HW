import json, sys, re
from pxr import Usd
for D in sys.argv[1:]:
    S = D + "/staged"; B = json.load(open(S + "/task_definition.json"))["native_object_bindings"]; st = Usd.Stage.Open(S + "/scene.usda")
    out = []
    for k, v in sorted(B.items()):
        if not v or not v.get("body_paths") or not re.search(r"part|hub|impeller", k): continue
        p = st.GetPrimAtPath(v["body_paths"][0]); kin = p.GetAttribute("physics:kinematicEnabled").Get(); a = p.GetAttribute("physxRigidBody:maxDepenetrationVelocity")
        out.append(f"{k}:{v['body_paths'][0].split('/')[2]}:{'K' if kin else 'D'}:{a.Get() if a and a.IsValid() and a.HasAuthoredValue() else '-'}")
    print(D.split("__")[1][:4], " ".join(o for o in out if "box_" not in o and "extra" not in o))
