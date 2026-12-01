import sys, json
from pathlib import Path
sys.path.insert(0, '/tmp/rsstest'); import runner as R
R.log = lambda m: print('LOG', m)
twin = Path(sys.argv[1]); out = Path(sys.argv[2]); logs = Path(sys.argv[3]); logs.mkdir(parents=True, exist_ok=True)
env = R.base_env(int(sys.argv[4]) if len(sys.argv) > 4 else 2)
print(json.dumps(R.run_lint(twin, env, logs, out_path=out)))
# an error path: a bogus twin must not raise
print(json.dumps(R.run_lint(Path('/nonexistent/twin'), env, logs, out_path=out.with_name('x.json'))))
