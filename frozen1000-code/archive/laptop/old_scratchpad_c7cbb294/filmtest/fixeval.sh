#!/bin/bash
# fixeval.sh: replay L1 goals of the film-containment scenes with the PROPOSED doab_eval.py (film must support the
# item) on base and patched exports. Uses a private copy of isaac_doab's top-level modules; production untouched.
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
F=$E/isaac_doab_fix; mkdir -p $F; cp ~/rss/isaac_doab/*.py $F/; cp ~/rss/filmtest/src_doab_doab_eval.py $F/doab_eval.py
for S in egoinfinity__26d5f0149cbb4564b69b189133dd4c96 egoinfinity__d678405760db4f82855fd276fce34f86 openaoe__raw_019fdcba-6624-46b2-8787-b1fc96c6949d_seg_2 egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d egoinfinity__fcf71dbdd2ef4d87811873388324f9e9 egoinfinity__36c262a51c5c4457a00484b3f96603c2; do
  for V in base patched; do G=goals/$S/doability/goal.json; [ -f $G ] || continue; O=l1fix/$V/$S; mkdir -p $O
    timeout 1500 ~/rss/isaac/bin/python $F/level1.py --bundle exp/$V/$S --twin twins/$S --goal $G --out $O > $O/run.log 2>&1
    python3 -c "import json;r=json.load(open('$O/level1_result.json'));print('$V $S', 'PASS' if r['pass'] else 'fail', sum(c['pass'] for c in r['checks']),'/',len(r['checks']), [(c['check']['args'].get('a'), c['value'], c['detail'].get('film_supports_item')) for c in r['checks'] if 'film_supports_item' in (c.get('detail') or {})])" 2>/dev/null || echo "$V $S ERROR"
  done; done; echo FIXDONE
