"""Stream one eval package's audit-relevant text to stdout as JSON (read-only): small json/usda files, the usdz
root layer, and from each usdz asset.usda only physics-relevant lines."""
import json, os, re, sys, zipfile
root = sys.argv[1]
out = {"files": {}, "usdz": {}}
KEEP = re.compile(r"apiSchemas|[Dd]eformable|omniphysics|physx|physics:|PhysicsRigid|RigidBody|^\s*def |^\s*over |customData|source_object_id|references|kinematic|Cloth|Particle|tetVertex")
def red(t):
    return "\n".join(l for l in t.splitlines() if KEEP.search(l))
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d not in ("granular", "deps")]
    for f in fn:
        p = os.path.join(dp, f); rel = os.path.relpath(p, root)
        try:
            sz = os.path.getsize(p)
        except OSError:
            continue
        if f.endswith(".json") and sz < 5_000_000:
            out["files"][rel] = open(p, "rb").read().decode("utf-8", "replace")
        elif f.endswith(".usda"):
            t = open(p, "rb").read().decode("utf-8", "replace")
            out["files"][rel] = t if sz < 200_000 else red(t)
        elif f.endswith(".usdz"):
            try:
                z = zipfile.ZipFile(p)
                for i in z.infolist():
                    if i.filename.endswith(".usda"):
                        t = z.read(i).decode("utf-8", "replace")
                        out["usdz"][rel + "::" + i.filename] = t if i.filename.startswith("inspection") else red(t)
                    elif i.filename.endswith((".usdc", ".usd")):
                        out["usdz"][rel + "::" + i.filename] = "BINARY"
            except Exception as e:
                out["usdz"][rel] = f"ERROR {e}"
json.dump(out, sys.stdout)
