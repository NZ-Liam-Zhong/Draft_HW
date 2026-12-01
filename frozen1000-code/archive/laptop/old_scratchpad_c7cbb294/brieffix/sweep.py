"""Corrected-brief sweep (2026-11-07): NAS staging copies + not-started host copies on D/C/E.
Rewrites previous_attempts.md (backup .bak_softall) for eval rebuild clips; never touches a clip with a results dir.
Loops until every intake clip has a corrected NAS brief, then does 3 more host sweeps 5 min apart. STOP file ends it."""
import json, subprocess, sys, time, types
from pathlib import Path
B = Path(__file__).resolve().parent
E = B.parent / 'evalrebuild'; sys.path.insert(0, str(E))
m = types.ModuleType('egoinfinity_intake'); m.FFMPEG = ''; m.check_clip = None; sys.modules['egoinfinity_intake'] = m
from cut_eval import brief  # noqa: E402
OUT = Path('/mnt/nas/Finished_Scenes/rss/_sources/egoinfinity')
MARK = 'brief corrected 2026-11-07'
HOSTS = ['rss-d-u', 'rss-c-u', 'rss-e-u']
rows = {r['scene_id']: r for r in json.load(open(E / 'intake.json'))['ok']}
NEW = B / 'new'; NEW.mkdir(exist_ok=True)
REMOTE = r'''cd ~/rss; for f in brieffix_new/*.md; do s=$(basename $f .md); d=sources/$s; p=$d/previous_attempts.md
[ -d $d ] || continue
if [ -e results/${s}__codex ] || [ -e results/${s}__claude ]; then continue; fi
[ -e $p ] && grep -q "''' + MARK + r'''" $p && continue
[ -e $p ] && [ ! -e $p.bak_softall ] && cp -p $p $p.bak_softall
cp $f $p.tmp_bf && mv $p.tmp_bf $p && echo "rewrote $s"; done'''


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def nas_pass():
    done = 0
    for sid, r in rows.items():
        d = OUT / sid
        seg = d / 'segment.json'
        if not seg.exists():
            continue
        s = json.loads(seg.read_text())
        txt = brief(r, float(s['t0']), float(s['t1']))
        (NEW / f'{sid}.md').write_text(txt)
        p = d / 'previous_attempts.md'
        if p.exists() and MARK in p.read_text():
            done += 1; continue
        bak = d / 'previous_attempts.md.bak_softall'
        if p.exists() and not bak.exists():
            bak.write_bytes(p.read_bytes())
        p.write_text(txt); done += 1
        log(f'NAS rewrote {sid}')
    return done


def host_pass():
    for h in HOSTS:
        ssh = ['ssh', '-n', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', h]
        if subprocess.run(['rsync', '-a', str(NEW) + '/', f'{h}:rss/brieffix_new/'], capture_output=True).returncode:
            log(f'{h}: rsync failed'); continue
        r = subprocess.run(ssh + [REMOTE], capture_output=True, text=True, timeout=300)
        for line in r.stdout.split('\n'):
            if line.strip():
                log(f'{h}: {line}')


def main():
    tail = 0
    while not (B / 'STOP').exists():
        n = nas_pass()
        host_pass()
        if n >= len(rows):
            tail += 1
            if tail > 3:
                log('all NAS briefs corrected; final host sweeps done; exiting'); return
            time.sleep(300)
        else:
            log(f'{n}/{len(rows)} NAS briefs corrected; waiting for cuts')
            time.sleep(20)


if __name__ == '__main__':
    main()
