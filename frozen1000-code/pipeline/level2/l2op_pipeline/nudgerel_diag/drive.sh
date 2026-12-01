#!/bin/bash
# s1457 nudge-release diag: 2 lanes, one scene at a time per lane (l4b 16 cores: <=2 Isaac)
D=/home/test/rss/doab_level2gap/dev/l2op_nudgerel; TK=9fe42e1d283afee7f6df7875ec854382; OV=6776e3335e78074d5844147694c35e86
lane() { while IFS=$'\t' read -r sid tr; do j=nrel_$(echo "$sid" | md5sum | cut -c1-8)
  echo "$(date -u +%H:%MZ) start $j $sid $tr"; bash $D/rn_local.sh $j "$sid" $TK "$tr" $OV > /tmp/l2op_s1457/log_$j.txt 2>&1; echo "$(date -u +%H:%MZ) end $j rc $?"; done < $1; }
cd /tmp/l2op_s1457; awk 'NR%2==1' plan_order.tsv > lane1.tsv; awk 'NR%2==0' plan_order.tsv > lane2.tsv
lane lane1.tsv >> drive.log 2>&1 & lane lane2.tsv >> drive.log 2>&1 & wait; echo "$(date -u +%H:%MZ) ALL DONE" >> drive.log
