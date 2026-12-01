"""Release Q (019fe12e): a pose-map build runs in its own process group; a SIGTERM to the caller (a job timeout) must
kill that group, not orphan it. Also: a normal finish restores the caller's handlers."""
import os, signal, subprocess, sys, textwrap, time, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
tk = sys.argv[1]
sys.path.insert(0, tk); import doab_eval as de


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:  # a zombie is dead
        return open(f"/proc/{pid}/stat").read().split()[2] != "Z"
    except OSError:
        return False


caller = textwrap.dedent(f"""
    import sys, subprocess, time, types
    sys.modules.setdefault("pxr", types.ModuleType("pxr"))
    sys.path.insert(0, {tk!r}); import doab_eval as de
    p = subprocess.Popen([sys.executable, "-c", "import subprocess,sys,time; subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']); time.sleep(120)"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    de._reap_group_on_exit(p)
    print(p.pid, flush=True)
    p.wait()
""")
c = subprocess.Popen([sys.executable, "-c", caller], stdout=subprocess.PIPE, text=True)
line = c.stdout.readline()
if not line.strip():
    print("REAPGROUP caller started the build", "FAIL (no reaper in this toolkit)"); sys.exit(0)
gpid = int(line)
time.sleep(1.0)
kids = [int(x) for x in subprocess.run(["pgrep", "-g", str(gpid)], capture_output=True, text=True).stdout.split()]
c.send_signal(signal.SIGTERM)
c.wait(timeout=20)
time.sleep(0.5)
left = [k for k in kids if alive(k)]
print("REAPGROUP SIGTERM to the caller kills the build's whole group",
      "PASS" if len(kids) >= 2 and not left else f"FAIL kids={kids} left={left}")
print("REAPGROUP the caller still ends by SIGTERM", "PASS" if c.returncode == -signal.SIGTERM else f"FAIL rc={c.returncode}")
# a normal finish: restore() puts the previous handler back
prev = signal.getsignal(signal.SIGTERM)
p = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
r = de._reap_group_on_exit(p); p.wait(); r()
print("REAPGROUP restore() puts the caller's handler back", "PASS" if signal.getsignal(signal.SIGTERM) == prev else "FAIL")
for k in left:
    os.kill(k, signal.SIGKILL)
