set -e
cd ~/rss/isaac_doab
T=$(mktemp -d ~/rss/isaac_doab/.l2new.XXXX)
tar xzf ~/rss/isaac_doab/.l2_final.tgz -C "$T"
mkdir -p level2
for f in "$T"/level2/*; do b=$(basename "$f"); cp "$f" "level2/.$b.tmp"; mv -f "level2/.$b.tmp" "level2/$b"; done
rm -rf "$T" ~/rss/isaac_doab/.l2_final.tgz
grep -c "_monitor_palm" level2/level2.py; ls level2; hostname
