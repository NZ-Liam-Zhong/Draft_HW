"""Film soft-contact export for one rebuild (scenes whose brief has "film": true; user-approved film rule 2026-11-12:
soft_contact.patch defaults -- rigid bodies uncapped near film, light bodies in piles capped 0.2 m/s, folded sheets keep
their rest crease; the same exporter file as the film re-export on l4g/l4i, md5 d644113d).

    python film_export.py SID     (venv python)
Runs the runner's own isaac_export (export, roundtrip, Isaac rest check, grain check) with PIPE = ~/rss/m34/film_pipe
into results/<name>/isaac.film. On a pass the shipped-standard export is kept as isaac.std_r<rev> and isaac.film
becomes isaac (status.json: isaac = the film export's gates, isaac_film = details). Writes ~/rss/m34/film/<sid>.json.
"""
import json, shutil, sys
from pathlib import Path

H = Path.home()
sys.path.insert(0, str(H / "rss/rss_real2sim_pipeline/runner"))
import runner  # noqa: E402

FILM_PIPE = H / "rss/m34/film_pipe"


def main(sid):
    name = f"{sid}__claude"
    twin = runner.LIVE / "twins" / name; res = runner.RESULTS / name; logs = runner.LOGS / name / "film"
    logs.mkdir(parents=True, exist_ok=True)
    st = json.loads((res / "status.json").read_text())
    rev = len(st.get("m34_repairs") or [])
    out = res / "isaac.film"
    shutil.rmtree(out, ignore_errors=True)
    runner.PIPE = FILM_PIPE
    r = runner.isaac_export(twin, out, 0, logs)
    ok = bool(r.get("validation_ok") and r.get("isaac_check_ok") and r.get("grain_check_ok") is not False)
    why = ""
    try:
        c = json.loads((out / "isaac_check.json").read_text())
        why = "; ".join(f"{x['body'].rsplit('/', 1)[-1]} drifted {1000 * x['drift_m']:.1f} mm" for x in (c.get("rest_failures") or [])[:6])
        why += "; ".join(f" soft {x['prim'].rsplit('/', 1)[-1]} peak {1000 * (x.get('peak_point_motion_m') or 0):.0f} mm"
                         for x in (c.get("deformables") or []) if not x.get("ok", True))[:600]
    except Exception:
        pass
    rec = {"sid": sid, "rev": rev, "ok": ok, "gates": {k: r.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok", "grain_check_ok")},
           "why": why or ("passed" if ok else "export/gates failed (see logs/film)"), "exporter_md5": "d644113d (soft_contact.patch defaults)"}
    if ok:
        keep = res / f"isaac.std_r{rev}"
        shutil.rmtree(keep, ignore_errors=True)
        (res / "isaac").rename(keep)
        out.rename(res / "isaac")
        st["isaac_film"] = dict(rec, standard_export_kept_as=keep.name)
        st["isaac"] = dict(st.get("isaac") or {}, **{k: r.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok", "grain_check_ok")},
                           film_soft_contact=True)
        (res / "status.json").write_text(json.dumps(st, indent=2, ensure_ascii=False))
    d = H / "rss/m34/film"; d.mkdir(exist_ok=True)
    (d / f"{sid}.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec))


if __name__ == "__main__":
    main(sys.argv[1])
