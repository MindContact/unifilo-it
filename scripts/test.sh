#!/usr/bin/env bash
# Verification gate: run before every commit.
#
# Usage: scripts/test.sh [-u] [-h]
#
#   -u  accept the regenerated pages instead of failing when they were stale
#   -h  show this help
#
# Rebuilds site/index.html and site/en/index.html from page.html and
# texts.json, fails if the committed pages were stale, and fails if a page
# contains an email address (contact goes through the form only).
# Needs Python 3 only.
set -euo pipefail

update=0
while getopts "uh" opt; do
  case "$opt" in
    u) update=1 ;;
    h) sed -n '2,/^set -euo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) exit 2 ;;
  esac
done

cd "$(dirname "$0")/.."

before="$(cat site/index.html site/en/index.html 2>/dev/null | sha256sum)"
python3 build.py
after="$(cat site/index.html site/en/index.html | sha256sum)"
if [ "$update" -eq 0 ] && [ "$before" != "$after" ]; then
  echo "site/ was stale and has been rebuilt: review and commit it." >&2
  exit 1
fi

if grep -rqE 'mailto:|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(it|net|com|org|io|app|cloud)\b' site --include=*.html; then
  echo "email address found in the pages" >&2
  exit 1
fi

echo "OK"
