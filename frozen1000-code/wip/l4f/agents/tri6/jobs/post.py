#!/usr/bin/env python3
"""post.py <jobid> <sid> <est> [nl1]: tar jobs/<jobid>/<jobid>, upload to jobpool/inputs/tri6/<jobid>/, queue 4_tri6_<jobid>.md"""
import hashlib, os, socket, subprocess, sys
J, S, est = sys.argv[1:4]
NL = sys.argv[4] if len(sys.argv) > 4 else "2"
SCRIPT = sys.argv[5] if len(sys.argv) > 5 else "l1job.sh"
B = 'gs://rss-frozen1000-sync'
os.chdir(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['tar', 'czhf', f'{J}.tgz', '-C', J, J], check=True)
M = hashlib.md5(open(f'{J}.tgz', 'rb').read()).hexdigest()
subprocess.run(['gsutil', '-q', 'cp', f'{J}.tgz', f'{B}/jobpool/inputs/tri6/{J}/{J}.tgz'], check=True)
md = f"""# Job {J} (owner tri6, {socket.gethostname()})
Purpose: {est}
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 150
## Setup
mkdir -p ~/rss/pool/tri6_{J} && cd ~/rss/pool/tri6_{J} && rm -rf {J} && gsutil -q cp {B}/jobpool/inputs/tri6/{J}/{J}.tgz . && echo "{M}  {J}.tgz" | md5sum -c && tar xzf {J}.tgz && rm {J}.tgz
## Run
cd ~/rss/pool/tri6_{J}/{J} && bash {SCRIPT} {J} {NL}
## Output
self (out.tgz + RESULT.md uploaded by {SCRIPT} to {B}/jobpool/out/tri6/{J}/)
"""
open(f'4_tri6_{J}.md', 'w').write(md)
subprocess.run(['gsutil', '-q', 'cp', f'4_tri6_{J}.md', f'{B}/jobpool/queue/4_tri6_{J}.md'], check=True)
print(J, S, M)
