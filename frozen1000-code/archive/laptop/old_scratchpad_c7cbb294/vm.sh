#!/bin/bash
# usage: vm.sh l4h 'cmd'
v=$1; shift
case $v in l4|l4b) z=asia-southeast1-a;; *) z=asia-southeast1-c;; esac
exec ssh -o BatchMode=yes -o ConnectTimeout=20 rss-fix-$v.$z.domino-514406 "$@"
