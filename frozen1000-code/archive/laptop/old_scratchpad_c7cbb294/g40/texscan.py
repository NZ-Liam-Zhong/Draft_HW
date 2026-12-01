"""Static texture-collision scan of eval packages (no rendering).
For every UsdShade input whose value is an asset (texture file), find the owning asset prim (/World/asset_XXXX or the
top-level child under /World[/scene_N]) and the usdz sub-folder its geometry came from (N in "[N/asset.usda]").
Flag: a texture resolved INSIDE the usdz from a folder other than the asset's own folder (cross-asset reference = the
flattened-texture collision), unless the root scene.usda overrides it (texture_fix). Also report texture members shared
by materials of different assets. usage: texscan.py <scene.usda> ... -> one JSON line per scene."""
import sys, json, re, collections
from pxr import Usd, UsdShade, Sdf
for path in sys.argv[1:]:
    rec = {"scene": path}
    try:
        st = Usd.Stage.Open(path); root = st.GetRootLayer()
        def owner(prim):
            p = prim
            while p and p.GetParent() and p.GetParent().GetPath() != Sdf.Path("/World") and not p.GetParent().GetName().startswith("scene_"):
                p = p.GetParent()
            return p
        def folder(prim):
            for spec in prim.GetPrimStack():
                m = re.search(r"\[(\d+)/[^\]]*asset\.usda\]", spec.layer.identifier)
                if m: return m.group(1)
            return None
        cross, uses = [], collections.defaultdict(set)
        for prim in st.Traverse():
            if not prim.IsA(UsdShade.Shader): continue
            for inp in UsdShade.Shader(prim).GetInputs():
                v = inp.Get()
                if not isinstance(v, Sdf.AssetPath) or not v.path: continue
                rp = v.resolvedPath or ""
                m = re.search(r"\.usdz\[(\d+)/([^\]]+)\]$", rp)
                own = owner(prim); f = folder(own) if own else None
                overridden = bool(root.GetPropertyAtPath(inp.GetAttr().GetPath()))
                if overridden: rec["overridden"] = rec.get("overridden", 0) + 1
                if m:
                    uses[m.group(1) + "/" + m.group(2)].add((own.GetName() if own else "?") + ":" + prim.GetPath().pathString.split("/asset_materials/")[-1].split("/")[0])
                    if f is not None and m.group(1) != f and not overridden:
                        cross.append(dict(shader=str(prim.GetPath()), asset=own.GetName(), asset_folder=f, texture=m.group(1) + "/" + m.group(2)))
                elif not rp:
                    cross.append(dict(shader=str(prim.GetPath()), asset=own.GetName() if own else "?", unresolved=v.path))
        rec["collisions"] = cross
        rec["shared"] = {k: sorted(v) for k, v in uses.items() if len({x.split(":")[0] for x in v}) > 1}
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"[:200]
    print(json.dumps(rec), flush=True)
