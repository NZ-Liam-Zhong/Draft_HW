from pathlib import Path
p = Path.home() / "rss/watch.py"; s = p.read_text()
if '"dqq_l1f_*.log"' not in s:
    s = s.replace('"level1": ["dqq_l1_*.log", "dqq_l1x_*.log",', '"level1": ["dqq_l1_*.log", "dqq_l1x_*.log", "dqq_l1f_*.log",')
    assert '"dqq_l1f_*.log"' in s
    p.write_text(s)
print("ok")
