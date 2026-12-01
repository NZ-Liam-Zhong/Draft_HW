#!/bin/bash
# runs a pulled pool spec locally: Setup lines then Run lines
j=$1; spec=~/rss/fixes/f7c/fc/localrun/$j.md
sed -n '/^## Setup/,/^## Run/p' $spec | grep -v '^##' | bash || exit 1
sed -n '/^## Run/,/^## Output/p' $spec | grep -v '^##' | bash
