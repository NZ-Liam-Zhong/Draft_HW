set -e; cd ~/rss/$1; [ "$(md5sum isaac_pack_new.py|cut -c1-8)" = cd9a565b ] || { echo "SKIP base changed $(md5sum isaac_pack_new.py|cut -c1-8)"; exit 0; }
cp -p isaac_pack_new.py isaac_pack_new.py.bak_cd9a565b; cp /tmp/isaac_pack_1af.py .isaac_pack_new.tmp; mv .isaac_pack_new.tmp isaac_pack_new.py; chmod 664 isaac_pack_new.py; echo "$(hostname) $1 $(md5sum isaac_pack_new.py|cut -c1-8)"
