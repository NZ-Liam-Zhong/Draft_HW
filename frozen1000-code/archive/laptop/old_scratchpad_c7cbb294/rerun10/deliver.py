"""rerun10 post-step (laptop; user-approved 2026-11-07): deliver the re-runs of the 10 flagged eval rebuilds.

Both pullers are kept off these 10 NAS folders: their status.host_mtime was set to 9999999999 (the real value is in
status.host_mtime.pre_rerun10). The D puller (pid 967167, code of 2026-11-05) would otherwise overwrite the NAS
copy whether the re-run passes or not, and C's --replace-only-if-pass would delete NEEDS_REVIEW.md.

Every 5 min, for each id: when results/<id>__codex/status.json exists on its host and was not looked at yet,
  - if its Isaac check passes (status.json isaac.isaac_check_ok, as pull_results.py --replace-only-if-pass):
    every non-"_" entry of the NAS folder (twin, isaac, logs, status.*, NEEDS_REVIEW.md) goes into _pre_rebuild/
    (_pre_rebuild_<ts>/ if that exists), then pull_results.pull() copies the re-run in, then the real stamp and
    status.host are written, so the normal pullers treat it as delivered from then on;
  - if not: the NAS copy stays as it is (still blocked), and the id is watched for a later status.json.
Ends when all 10 are delivered, or after 48 h.

    python -I deliver.py [--once]   (log: deliver.log beside it)
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, "/home/test/rss_real2sim_pipeline/runner")
import pull_results  # noqa: E402

NAS = Path("/mnt/nas/Finished_Scenes/rss")
SCRATCH = HERE / "pullwork"
STATE = HERE / "deliver_state.json"
BLOCK = "9999999999"
HOSTS = {"rss-d-u": (HERE / "D").glob("*_ids.txt"), "rss-c-u": (HERE / "C").glob("*_ids.txt")}
WATCH = {}
for h, files in HOSTS.items():
    for f in files:
        if f.name in ("e_ids.txt", "codex_ids.txt"):
            for s in f.read_text().split():
                WATCH[s] = h


def log(m):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {m}", flush=True)


def host_status(h, s):
    """(mtime, isaac dict) of the host's status.json, or None."""
    code = ("import json,os,sys; p=os.path.expanduser('~/rss/results/%s__codex/status.json')\n"
            "if not os.path.exists(p): print('none'); sys.exit()\n"
            "s=json.load(open(p)); print(json.dumps([int(os.path.getmtime(p)), s.get('isaac') or {}, s.get('outcome')]))"
            % s)
    out = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", h, f"python3 -c \"{code}\""],
                         capture_output=True, text=True).stdout.strip().splitlines()
    if not out or out[-1] == "none":
        return None
    try:
        return json.loads(out[-1])
    except ValueError:
        return None


def deliver(h, s, t):
    d = NAS / s
    if (d / "status.host_mtime").read_text().strip() != BLOCK:
        log(f"{s}: NAS stamp is no longer the block value; not touching it")
        return False
    pre = d / "_pre_rebuild"
    if pre.exists():
        pre = d / f"_pre_rebuild_{time.strftime('%Y%m%dT%H%M%S')}"
    pre.mkdir()
    for p in sorted(d.iterdir()):
        if p.name.startswith("_") or p.name in ("status.json", "status.host_mtime"):
            continue
        shutil.move(str(p), str(pre / p.name))
    # status.json and the block stamp stay until the swap, so neither puller starts on it meanwhile
    shutil.copyfile(d / "status.json", pre / "status.json")
    log(f"{s}: old copy -> {pre.name}/ ({', '.join(sorted(x.name for x in pre.iterdir()))})")
    SCRATCH.mkdir(exist_ok=True)
    res = pull_results.pull(h, f"{s}__codex", d, SCRATCH)
    log(f"{s}: pull {json.dumps(res)}")
    if res.get("status") != "ok":
        return False
    (d / "status.host_mtime").write_text(str(t))
    (d / "status.host").write_text(h)
    log(f"{s}: delivered the passing re-run from {h} (stamp {t})")
    return True


def once(state):
    for s, h in WATCH.items():
        st = state.setdefault(s, {})
        if st.get("delivered"):
            continue
        hs = host_status(h, s)
        if hs is None:
            continue
        t, isaac, outcome = hs
        if st.get("seen_t") == t:
            continue
        st["seen_t"] = t
        ok = isaac.get("isaac_check_ok") is True
        st["last"] = {"t": t, "isaac_check_ok": isaac.get("isaac_check_ok"),
                      "validation_ok": isaac.get("validation_ok"), "outcome": outcome}
        if not ok:
            log(f"{s}: re-run on {h} finished ({outcome}) but does not pass Isaac "
                f"(isaac_check_ok={isaac.get('isaac_check_ok')}); NAS copy kept, still blocked")
            continue
        try:
            st["delivered"] = deliver(h, s, t)
        except Exception as exc:  # noqa: BLE001
            log(f"{s}: delivery error {type(exc).__name__}: {exc}")
            st.pop("seen_t", None)
    STATE.write_text(json.dumps(state, indent=1))


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    log(f"start: {len(WATCH)} ids")
    t0 = time.time()
    while True:
        once(state)
        if all(state.get(s, {}).get("delivered") for s in WATCH):
            log("all delivered; done")
            return
        if "--once" in sys.argv or time.time() - t0 > 48 * 3600:
            return
        time.sleep(300)


if __name__ == "__main__":
    main()
