# run_var.sh <tag> <src> key=val... : make a variant of <src> as out/var_<tag> and run the production check on it
cd ~/rss/dev/seal; tag=$1; src=$2; shift 2
~/rss/robosimstudio/.venv/bin/python tools/variant.py $src out/var_$tag "$@" > logs/var_$tag.log 2>&1
bash chk_prod.sh $PWD/out/var_$tag 2 >> logs/var_$tag.log 2>&1
~/rss/robosimstudio/.venv/bin/python tools/summ.py out/var_$tag/isaac_check.json >> logs/var_$tag.log 2>&1
echo VAR_DONE >> logs/var_$tag.log
