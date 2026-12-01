set -e
cd ~/rss/isaac_doab
T=$(mktemp -d ~/rss/isaac_doab/.mnew.XXXX)
tar xzf ~/rss/isaac_doab/.l2_mech.tgz -C "$T"
cp "$T/level2/mech_runtime.py" level2/.mech_runtime.py.tmp && mv -f level2/.mech_runtime.py.tmp level2/mech_runtime.py
rm -rf "$T" ~/rss/isaac_doab/.l2_mech.tgz
echo "$(hostname) $(grep -c SEAT_MIN_TURN level2/mech_runtime.py)"
