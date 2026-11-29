#!/bin/bash
# Daily Reddit hunt (HM-41). Called by launchd (com.vilouraai.reddit-hunt.plist) at 6:00 AM local time.
# The Mac must be set to America/Chicago so 6:00 AM is 6:00 AM CT, across CST/CDT changes.
#
# Install (a human does this; nothing here runs launchctl):
#   1. Edit com.vilouraai.reddit-hunt.plist: replace REPLACE_WITH_PRISQO_CHECKOUT with the local
#      prisqo checkout path, and /Users/adhi with your home folder if it differs.
#   2. cp ops/reddit-hunt/com.vilouraai.reddit-hunt.plist ~/Library/LaunchAgents/
#   3. Later, by hand: launchctl load ~/Library/LaunchAgents/com.vilouraai.reddit-hunt.plist
#
# This script never calls kdispatch or any model, never posts, never commits, never calls Slack.
set -euo pipefail

CHECKOUT="${CHECKOUT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
BASE="$HOME/kiwi-work/reddit-hunt"
mkdir -p "$BASE/out" "$BASE/logs"

status=0
summary=$(python3 "$CHECKOUT/ops/reddit-hunt/hunt.py" \
  --subs-file "$CHECKOUT/ops/reddit-hunt/subs.txt" \
  --db "$BASE/hunt.db" \
  --out-dir "$BASE/out") || status=$?

weekly=""
if [ "$(TZ=America/Chicago date +%u)" = "1" ]; then
  wstatus=0
  python3 "$CHECKOUT/ops/reddit-hunt/weekly.py" --out-dir "$BASE/out" \
    --week-ending "$(TZ=America/Chicago date +%F)" >/dev/null || wstatus=$?
  weekly=" weekly_exit=$wstatus"
fi

echo "$(TZ=America/Chicago date '+%F %T %Z') hunt_exit=$status${weekly} ${summary}" >> "$BASE/logs/hunt.stdout.log"
exit "$status"
