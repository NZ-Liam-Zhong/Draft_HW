#!/bin/bash
cd ~/rss/fx7d/gx1519/gateprep
for t in fast cpu; do
  timeout 7200 .venv/bin/python scripts/testrun.py --tier $t > ../gate_$t.log 2>&1; echo "TIER $t rc=$?" >> ../gate_$t.log
done
echo GATEDONE >> ../gate_cpu.log
