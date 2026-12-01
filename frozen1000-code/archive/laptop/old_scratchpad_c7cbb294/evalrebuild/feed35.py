"""(2026-11-09 copy for the 35 never-certified evals) Laptop, left running: each eval rebuild clip that has been cut (segment.json) but is not in queue.csv yet is pushed
to its host (D/C 3:1, from d_all.txt / c_all.txt) with a one-row temporary queue, and only then added at the front of
queue.csv -- so the dispatcher never sees it unplaced. Ends when all are queued.

    python -u feed.py [--every 120]
"""
import csv, json, subprocess, sys, time
from pathlib import Path

E = Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild')
Q = Path('/home/test/rss_real2sim_pipeline/queue/queue.csv')
OUT = Path('/mnt/nas/Finished_Scenes/rss/_sources/egoinfinity')
RUNNER = Path('/home/test/rss_real2sim_pipeline/runner')
host_of = {**{s: 'rss-d-u' for s in (E / 'd35.txt').read_text().split()},
           **{s: 'rss-c-u' for s in (E / 'c35.txt').read_text().split()}}


def log(m):
    print(f"{time.strftime('%H:%M:%S')} {m}", flush=True)


def row_for(sid, fields):
    s = json.loads((OUT / sid / 'segment.json').read_text())
    return {**{f: '' for f in fields}, 'scene_id': sid, 'clip_id': s['clip_id'], 'dataset': 'egoinfinity',
            'family': s.get('family', ''), 'duration_s': f"{s['duration_s']:.1f}",
            'source': f'Finished_Scenes/rss/_sources/egoinfinity/{sid}/clip.mp4', 'copy_kind': 'segment',
            'material': 'flexible', 'diversity_round': '1', 'status': 'queued'}


def push(sid, row, fields):
    h = host_of[sid]
    tq = E / f'tq_{sid}.csv'
    with open(tq, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerow(row)
    ssh = ['ssh', '-n', '-o', 'BatchMode=yes', h]
    if subprocess.run(ssh + [f'mkdir -p ~/rss/sources/{sid}'], capture_output=True).returncode:
        return False
    if subprocess.run(['rsync', '-a', str(OUT / sid / 'previous_attempts.md'), f'{h}:rss/sources/{sid}/previous_attempts.md'],
                      capture_output=True, stdin=subprocess.DEVNULL).returncode:
        return False
    r = subprocess.run([sys.executable, '-u', 'push_sources.py', '--queue', str(tq), '--manifest',
                        '/mnt/nas/00_READY/single_arm_workflows-2026-10-13/manifest.csv', '--nas-root', '/mnt/nas',
                        '--host', h, '--scratch', str(E.parent / 'dispatchwork'), '--only', sid],
                       cwd=RUNNER, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    tq.unlink(missing_ok=True)
    ok = '"status": "ok"' in r.stdout or 'already on' in r.stdout and '0 to send' in r.stdout
    log(f"push {sid} -> {h}: {'ok' if ok else 'FAILED ' + (r.stdout + r.stderr)[-200:]}")
    return ok


def add_front(new_rows):
    rows = list(csv.DictReader(open(Q)))
    fields = list(rows[0].keys())
    have = {r['scene_id'] for r in rows}
    new_rows = [r for r in new_rows if r['scene_id'] not in have]
    if not new_rows:
        return
    tmp = Q.with_name('queue.csv.tmp_evalrebuild')
    with open(tmp, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(new_rows + rows)
    tmp.replace(Q)
    log(f"queue.csv: added {len(new_rows)} at the front")


def main():
    every = float(sys.argv[sys.argv.index('--every') + 1]) if '--every' in sys.argv else 120
    while True:
        rows = list(csv.DictReader(open(Q)))
        fields = list(rows[0].keys())
        have = {r['scene_id'] for r in rows}
        todo = [s for s in host_of if s not in have]
        if not todo:
            log('all eval rebuild clips queued; done')
            return
        for sid in todo:
            if not (OUT / sid / 'segment.json').exists():
                continue
            row = row_for(sid, fields)
            if push(sid, row, fields):
                add_front([row])
        time.sleep(every)


if __name__ == '__main__':
    main()
