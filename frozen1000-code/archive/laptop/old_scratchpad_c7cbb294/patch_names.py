"""Exporter fix (user-approved 2026-11-11): name each body prim after its task object (the label's first segment),
not its last segment, so harnesses can find task objects by name. Objects with several bodies get
<object>__<part>. Joints/mechanisms use body_path, so they follow automatically."""
import sys, shutil
p = sys.argv[1]; s = open(p).read()
old = '''            label = self.body_label[b] if b < len(self.body_label) else ""
            path = self.names(parent, label, f"body_{b}")'''
new = '''            label = self.body_label[b] if b < len(self.body_label) else ""
            path = self.names(parent, self._object_label(label), f"body_{b}")'''
assert s.count(old) == 1, "body naming anchor"
s = s.replace(old, new)
anchor = "    def _physics_scene(self) -> None:"
helper = '''    def _object_label(self, label: str) -> str:
        """'mug/body' -> 'mug'; for an object with several bodies 'cart/wheel' -> 'cart__wheel' (2026-11-11)."""
        parts = [x for x in (label or "").strip("/").split("/") if x]
        if len(parts) < 2:
            return label
        if not hasattr(self, "_multi_body_objects"):
            import collections
            c = collections.Counter([x.strip("/").split("/")[0] for x in self.body_label if x and "/" in x.strip("/")])
            self._multi_body_objects = {k for k, v in c.items() if v > 1}
        return parts[0] if parts[0] not in self._multi_body_objects else f"{parts[0]}__{parts[-1]}"

'''
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor)
shutil.copy(p, p + ".bak_names1111"); open(p, "w").write(s); print("patched")
