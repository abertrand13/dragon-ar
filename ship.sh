#!/bin/sh
# Bump the version and publish: ./ship.sh "what changed"
set -e
cd "$(dirname "$0")"
v=$(( $(cat version.txt) + 1 ))
echo "$v" > version.txt
sed -i.bak "s/^const VERSION = '[0-9]*'/const VERSION = '$v'/" index.html && rm index.html.bak
git add -A && git commit -m "v$v: ${1:-update}" && git push
