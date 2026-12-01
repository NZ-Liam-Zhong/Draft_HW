"""Laptop: deliver machine E's Claude results to the NAS (user-approved 2026-11-06 ~23:05 UTC). A wrapper around the
stock runner/pull_results.py (unchanged; its pull() does the copy):

  * a PASSING result of --main-agent (claude) -- isaac_check_ok true and verdict class "pass" -- is delivered as the
    scene's MAIN folder, Finished_Scenes/rss/<scene_id>/ (twin/, isaac/, logs/, status.json, the codex layout). A main
    folder already there from someone else is kept inside it: every entry not starting with "_" is moved to
    _pre_rebuild/ (_pre_rebuild_2/ ... if that exists), as with --replace-only-if-pass.
  * a FAILING result goes to <scene_id>/_claude/ only and replaces nothing.
  * after a round that delivered something, eval_status.py --write relabels the eval cohorts.

    python -I pull_e_main.py --host rss-e-u --nas-out /mnt/nas/Finished_Scenes/rss --scratch <dir> [--watch 300]
"""
import argparse, json, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "/home/test/rss_real2sim_pipeline/runner")
import pull_results as pr  # noqa: E402

SCR = Path(__file__).resolve().parent.parent
EVAL_STATUS = SCR / "eval_status.py"


def log(m):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {m}", flush=True)


def passes(host):
    code = ("import json,glob,os\nout={}\nfor p in glob.glob(os.path.expanduser('~/rss/results/*/status.json')):\n"
            " try:\n  s=json.load(open(p)); i=s.get('isaac') or {}\n"
            "  out[p.split('/')[-2]]=i.get('isaac_check_ok') is True and (s.get('verdict') or {}).get('class')=='pass'\n"
            " except Exception: pass\nprint(json.dumps(out))")
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "python3 -"], input=code, capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def keep_old_main(d: Path) -> None:
    olds = [p for p in d.iterdir() if not p.name.startswith("_")]
    if not olds:
        return
    pre, k = d / "_pre_rebuild", 2
    while pre.exists():
        pre, k = d / f"_pre_rebuild_{k}", k + 1
    pre.mkdir()
    for p in olds:
        shutil.move(str(p), str(pre / p.name))
    log(f"kept the old main folder of {d.name} as {pre.name}/ ({len(olds)} entries)")


def once(a) -> int:
    nas = Path(a.nas_out)
    found = pr.finished_on_host(a.host)
    ok = passes(a.host) if found else {}
    todo = []
    for n, t in sorted(found.items()):
        sid, _, agent = n.rpartition("__")
        main = agent == a.main_agent and ok.get(n) is True
        d = nas / sid if main else pr.dest_for(nas, n)
        stamp = d / "status.host_mtime"
        ours = (d / "status.json").exists() and pr._host_of_stamp(d) == a.host
        if ours and stamp.exists() and int(stamp.read_text().strip() or 0) >= t:
            continue
        todo.append((n, t, d, main, ours))

    def one(item):
        n, t, d, main, ours = item
        if main and d.exists() and not ours:
            keep_old_main(d)
        res = pr.pull(a.host, n, d, Path(a.scratch))
        if res["status"] == "ok":
            (d / "status.host_mtime").write_text(str(t))
            (d / "status.host").write_text(a.host)
        res["as"] = "main" if main else f"_{a.main_agent}"
        log(json.dumps(res))
        return res["status"] == "ok"

    with ThreadPoolExecutor(max_workers=3) as ex:
        n_ok = sum(ex.map(one, todo))
    if n_ok and not a.no_eval_status:
        r = subprocess.run([sys.executable, str(EVAL_STATUS), "--write"], capture_output=True, text=True)
        log(f"eval_status.py --write: exit {r.returncode} {(r.stdout + r.stderr).strip()[-400:]!r}")
    return n_ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="rss-e-u")
    ap.add_argument("--nas-out", required=True)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--watch", type=float, default=0)
    ap.add_argument("--main-agent", default="claude")
    ap.add_argument("--no-eval-status", action="store_true")
    a = ap.parse_args(argv)
    while True:
        if (Path(__file__).resolve().parent / "STOP_PULL").exists():
            log("STOP_PULL: exiting"); return 0
        try:
            once(a)
        except Exception as exc:  # noqa: BLE001
            log(f"round error {type(exc).__name__}: {exc}")
        if not a.watch:
            return 0
        time.sleep(a.watch)


if __name__ == "__main__":
    sys.exit(main())
