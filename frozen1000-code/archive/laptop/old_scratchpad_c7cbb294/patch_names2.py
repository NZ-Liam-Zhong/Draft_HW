"""Exporter fix v2 (user-approved 2026-11-11): name each body prim after the scene object that owns it
(sim.names() / sim[name].bodies), so harnesses find task objects by name. Bodies of a one-body object get the
object's name; an object with several bodies gets <object>__<label tail>. Bodies owned by no object keep the old
label-tail name. Joints/mechanisms use body_path, so they follow automatically."""
import sys, shutil
p = sys.argv[1]; s = open(p).read()
old = '''            label = self.body_label[b] if b < len(self.body_label) else ""
            path = self.names(parent, label, f"body_{b}")'''
new = '''            label = self.body_label[b] if b < len(self.body_label) else ""
            path = self.names(parent, self._object_label(b, label), f"body_{b}")'''
assert s.count(old) == 1, "body naming anchor"
s = s.replace(old, new)
anchor = "    def _physics_scene(self) -> None:"
helper = '''    def _object_label(self, b: int, label: str) -> str:
        """The owning scene object's name for body b (2026-11-11 naming fix); falls back to the body label."""
        if not hasattr(self, "_body_owner"):
            self._body_owner, counts = {}, {}
            try:
                for name in self.sim.names():
                    try:
                        idx = [int(i) for i in self.sim[name].bodies]
                    except Exception:  # noqa: BLE001 - deformables, regions, cameras own no bodies
                        continue
                    for i in idx:
                        self._body_owner.setdefault(i, name)
                    counts[name] = len(idx)
            except Exception:  # noqa: BLE001
                pass
            self._owner_bodies = counts
        owner = self._body_owner.get(b)
        if not owner:
            return label
        tail = (label or "").strip("/").split("/")[-1]
        return owner if self._owner_bodies.get(owner, 1) <= 1 or not tail else f"{owner}__{tail}"

'''
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor)
open(p, "w").write(s); print("patched v2")
