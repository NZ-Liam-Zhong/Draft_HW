# reg4i.sh : regression, packer b911 vs 4h with no cfg (topology key unset), 85eb + 3cf9; run under isaac.lock
cd ~/rss/fixes/fx4i_reg
for s in egoinfinity__85eb86699d1a41fcb73668e001aa5e26 egoinfinity__3cf90ff98f704793b93d4211ebeebdcd; do
  B=film_reexport/out/$s/isaac; [ -d $B ] || B=fixes1c/$s/film/isaac
  for PK in isaac_pack_b911.py isaac_pack_4h.py; do
    O=$s/out_${PK%.py}
    OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 timeout 3600 ~/rss/isaac/bin/python ../fx4h/$PK --bundle $PWD/$B --twin $PWD/fixes1c/$s/twin --goal $PWD/fixes1c/$s/ref_doab/goal.json --out $O --doab ~/rss/isaac_doab --l1-even-if-gate-fails > $O.log 2>&1
    echo "REG $s $PK rc=$?"
  done
done
echo REG_DONE
