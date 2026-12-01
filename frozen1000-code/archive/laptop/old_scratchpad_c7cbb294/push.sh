#!/bin/bash
# push scratchpad/level2gap/*.py to l4j ~/rss/isaac_doab/level2gap (dev copy)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
cd $S/level2gap && tar czf - *.py *.sh 2>/dev/null | base64 -w0 > $S/l2g.b64
TO=120 $S/j.sh "cd ~/rss/isaac_doab/level2gap && echo $(cat $S/l2g.b64) | base64 -d | tar xzf - && md5sum *.py | cut -c1-8,33-"
