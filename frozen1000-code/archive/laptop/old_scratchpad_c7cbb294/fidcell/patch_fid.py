import sys
p = sys.argv[1]
s = open(p).read()
old = "def scene_entities(twin: Path, lint_fresh: bool = True) -> dict:"
new = '''def _cell_entities(twin: Path) -> dict:
    """2026-11-07: entities the scene's cell adds itself (no rss.<kind>("name") call in scene.py): a library bench cell
    (bench_075, bench_0728, ...) builds a static work surface named "table". Without this the eval object gate failed
    scenes whose FIDELITY.md correctly maps the work surface to the cell's `table`."""
    try:
        src = (Path(twin) / "scene.py").read_text(errors="replace")
    except OSError:
        return {}
    m = re.search(r"""\\bcell\\s*=\\s*["']([\\w\\-]+)["']""", src)
    if m and m.group(1).lower() not in ("void", "none", "empty"):
        return {"table": "static"}
    return {}


def scene_entities(twin: Path, lint_fresh: bool = True) -> dict:
    res = _scene_entities(twin, lint_fresh)
    ents = res.get("entities")
    if isinstance(ents, dict):
        for n, k in _cell_entities(twin).items():
            ents.setdefault(n, k)
    return res


def _scene_entities(twin: Path, lint_fresh: bool = True) -> dict:'''
assert s.count(old) == 1
open(p, "w").write(s.replace(old, new))
print("patched")
