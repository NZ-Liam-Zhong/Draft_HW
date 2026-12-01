"""Local HTML gallery of finished scenes on the NAS: final render beside the clip, task, timings, gates.

    python gallery.py --nas-out <share>/Finished_Scenes/rss --out <dir>   (then open <dir>/index.html)
"""
import argparse, html, json, sys
from pathlib import Path
from PIL import Image


def card(scene: Path, out: Path) -> str:
    st = json.loads((scene / "status.json").read_text())
    twin = scene / "twin"
    pics = sorted((twin / "run").glob("cmp_*_beside.png"))
    img = ""
    if pics:
        thumb = out / f"{scene.name}.jpg"
        if not thumb.exists():
            im = Image.open(pics[-1]); im.thumbnail((1400, 700)); im.convert("RGB").save(thumb, quality=85)
        img = f'<img src="{thumb.name}"><p class=cap>Left: simulation render ({pics[-1].name}) · Right: frame from the clip</p>'
    try:
        task = json.loads((twin / "task.json").read_text())
    except Exception:
        task = None
    a, i, d = st.get("agent_run", {}), st.get("isaac", {}), st.get("deliverables", {})
    ok = lambda v: "✓" if v is True else ("✗" if v is False else "–")
    t = "<p class=muted>No task.json.</p>" if not task else (
        f"<p><b>Task:</b> {html.escape(task.get('instruction', ''))}</p><details><summary>Phases and success checks</summary><ol>"
        + "".join(f"<li>{p.get('t_start')}–{p.get('t_end')} s · <b>{html.escape(str(p.get('action')))}</b>: "
                  f"{html.escape(str(p.get('description')))}</li>" for p in task.get("phases", []))
        + "</ol><p><b>Success:</b> " + html.escape((task.get("success") or {}).get("description", "")) + "</p><ul>"
        + "".join(f"<li><code>{html.escape(json.dumps(c, ensure_ascii=False))}</code></li>"
                  for c in (task.get("success") or {}).get("checks", [])) + "</ul></details>")
    return (f"<section><h2>{html.escape(scene.name)}</h2><p class=meta>{a.get('seconds', 0) / 60:.0f} min · "
            f"{st.get('outcome')} · {d.get('compares')} comparisons · Isaac {ok(i.get('isaac_check_ok'))} · "
            f"Newton round trip {ok(i.get('roundtrip_ok'))}</p>{img}{t}</section>")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nas-out", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    scenes = sorted(p for p in Path(a.nas_out).iterdir()
                    if p.is_dir() and not p.name.startswith("_") and (p / "status.json").exists())
    body = "".join(card(s, out) for s in scenes)
    (out / "index.html").write_text(f"""<!doctype html><meta charset=utf-8><title>RSS batch scenes</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;background:#fafafa;color:#222}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px 18px;margin:18px 0}}h2{{margin:0 0 4px;font-size:18px}}
img{{width:100%;border-radius:4px}}.meta,.cap,.muted{{color:#666;font-size:13px;margin:4px 0}}code{{font-size:12px}}</style>
<h1>RoboSimStudio batch: {len(scenes)} finished scenes (Codex, labels-only textures)</h1>{body}""")
    print(f"{len(scenes)} scenes -> {out / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
