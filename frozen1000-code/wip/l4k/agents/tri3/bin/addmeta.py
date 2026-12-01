#!/usr/bin/env python3
"""addmeta.py <sid> <job> [orig_twin_dir_or_file_map]: add level1.run_utc (+runner) from RUNNER.md and unified DIFF.patch (twin/<f> -> staged_twin/<f>) to work/<sid>/stage_tri3, re-upload."""
import json, sys, os, re, subprocess, tempfile, shutil
sid, job = sys.argv[1], sys.argv[2]; orig = sys.argv[3] if len(sys.argv) > 3 else ''
O = f'/home/test/rss/agents/tri3/work/{sid}/stage_tri3'
r = subprocess.check_output(['gsutil', 'cat', f'gs://rss-frozen1000-sync/jobpool/out/tri3/{job}/RUNNER.md']).decode()
m = re.search(r'start: (\S+)\s+end: (\S+)', r); host = re.search(r'runner: (\S+)', r).group(1)
v = json.load(open(f'{O}/VERIFY.json'))
for k in ('level1', 'L1_after'):
    v[k].update(run_utc=m.group(1), run_end_utc=m.group(2), runner=host)
v['run_utc'] = m.group(1)
if os.path.isdir(f'{O}/staged_twin'):
    t = tempfile.mkdtemp(); os.makedirs(f'{t}/twin')
    shutil.copytree(f'{O}/staged_twin', f'{t}/staged_twin')
    pat = ''
    for f in sorted(os.listdir(f'{O}/staged_twin')):
        src = orig if os.path.isfile(orig) else os.path.join(orig, f)
        if os.path.exists(src):
            shutil.copy(src, f'{t}/twin/{f}'); a = f'twin/{f}'
        else:
            a = '/dev/null'
        p = subprocess.run(['diff', '-u', a, f'staged_twin/{f}'], cwd=t, capture_output=True, text=True).stdout
        if a == '/dev/null': p = re.sub(r'^--- /dev/null.*$', '--- /dev/null', p, count=1, flags=re.M)
        pat += p
    assert pat.strip(), 'empty diff'
    open(f'{O}/DIFF.patch', 'w').write(pat); v['diff_patch'] = 'DIFF.patch (diff -u twin/<f> staged_twin/<f>)'
json.dump(v, open(f'{O}/VERIFY.json', 'w'), indent=1)
subprocess.check_call(['gsutil', '-q', '-m', 'cp', '-r', f'{O}/*', f'gs://rss-frozen1000-sync/fixes_staged/{sid}__tri3/'])
print(sid, 'run_utc', m.group(1), host, 'DIFF' if os.path.exists(f'{O}/DIFF.patch') else 'no-twin-change')
