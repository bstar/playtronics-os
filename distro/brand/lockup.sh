#!/usr/bin/env bash
# Transparent horizontal lockup shared by the system and channel art.
set -eu
echo '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="212" viewBox="0 0 600 106">'
echo '<g transform="translate(-26 -16) scale(1.35)">'
sed '1d;$d' "$1"
echo '</g><g transform="translate(111 10)">'
sed '1d;$d' "$2"
echo '</g></svg>'
