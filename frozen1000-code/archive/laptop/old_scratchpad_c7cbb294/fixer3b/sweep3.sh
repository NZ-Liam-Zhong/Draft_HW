cd ~/rss/fixes; export OMNI_KIT_ACCEPT_EULA=YES; D=egoinfinity__raw_f04b0513754a
for TF in "$@"; do T=${TF%_*}; F=${TF#*_}
 B=f3b/b2_$TF; [ -d $B ] || ~/rss/isaac/bin/python f3b/setcap2.py $D/staged/isaac $B $T $F >/dev/null 2>&1
 timeout 400 ~/rss/isaac/bin/python f3b/catch_lid.py --bundle $B --snap case_clasp --cover /root/Robots/tool_case_articulation/lid --chassis /root/Robots/tool_case_articulation/base --rt _exporter/catch_rt --out f3b/c3_$TF.json > f3b/c3_$TF.log 2>&1
 echo "TF=$TF $(grep -h "^F3B" f3b/c3_$TF.log | cut -c1-200) $(grep -h "^{\"pass" f3b/c3_$TF.log | cut -c1-110)" >> f3b/sweep3.txt
done; echo DONE >> f3b/sweep3.txt
