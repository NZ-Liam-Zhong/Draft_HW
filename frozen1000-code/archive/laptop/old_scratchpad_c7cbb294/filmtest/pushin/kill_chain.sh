#!/bin/bash
for p in $(pgrep -f "chain_26d5"); do [ $p != $$ ] && kill $p; done; echo ok
