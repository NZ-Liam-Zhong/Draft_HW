E=$HOME/rss/fixes6/egoinfinity__GX011116_745262965fe7/exp; P=$HOME/rss/rss_real2sim_pipeline/rss_isaac_export
rm -rf "$E/icd_r\$i"; rm -f $E/ic2.status
for i in 1 2 3; do rm -rf $E/icd_r$i; cp -r $E/out_d $E/icd_r$i; OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1200 ~/rss/isaac/bin/python $P/isaac_check.py $E/icd_r$i > $E/icd_r$i.log 2>&1; echo "IC $i rc=$?" >> $E/ic2.status; done
cp $E/icd_r1/isaac_check.json $E/out_d/
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1200 ~/rss/isaac/bin/python $P/grain_check.py $E/out_d > $E/gcd.log 2>&1; echo "GC rc=$?" >> $E/ic2.status
echo IC2DONE >> $E/ic2.status
