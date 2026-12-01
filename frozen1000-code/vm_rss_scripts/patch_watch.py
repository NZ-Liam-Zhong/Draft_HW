from pathlib import Path
p = Path.home() / "rss/watch.py"; s = p.read_text()
s = s.replace('LEVELS = sys.argv[2:] or ["level1", "level2", "level2a"]', 'LEVELS = sys.argv[2:] or ["level1", "level2", "level2a", "level2op"]')
s = s.replace('"level2": ["dqq_l2_*.log", "dqq_on_level2_*.log", "dqq_mig_level2_*.log"],',
              '"level2": ["dqq_l2_*.log", "dqq_l2x_*.log", "dqq_on_level2_*.log", "dqq_mig_level2_*.log"],')
s = s.replace('"level2a": ["dqq_l2a_*.log", "dqq_on_level2a_*.log", "dqq_mig_level2a_*.log"]}[lv]',
              '"level2a": ["dqq_l2a_*.log", "dqq_on_level2a_*.log", "dqq_mig_level2a_*.log"],\n                    "level2op": ["dqq_op_*.log", "dqq_l2op*.log", "dqq_level2op*.log", "dqq_auto_l2op*.log"]}[lv]')
assert '"level2op": ["dqq_op_' in s and 'dqq_l2x_' in s
p.write_text(s); print("patched")
