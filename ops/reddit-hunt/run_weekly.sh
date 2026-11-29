#!/bin/bash
# Weekly Reddit hunt. Called by launchd (com.vilouraai.reddit-hunt.plist)
# every Monday at 6:00 PM local time. The Mac must be set to America/Chicago
# so 18:00 is 6:00 PM CT, across CST/CDT changes.
#
# Jilsha (2026-11-29): weekly, not daily 6 AM; 7-day lookback; focus on problems
# people say they would pay to fix.
#
# Install (fill the plist checkout path first):
#   cp ops/reddit-hunt/com.vilouraai.reddit-hunt.plist ~/Library/LaunchAgents/
#   launchctl load ~/Library/LaunchAgents/com.vilouraai.reddit-hunt.plist
#
# This script never posts, never commits, and never spends money.
# It may call kdispatch (free factory agents only) for triage. If no agent is
# idle, triage is skipped and weekly.py uses the code-scored top 20%.
set -euo pipefail

CHECKOUT="${CHECKOUT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
BASE="${REDDIT_HUNT_DIR:-$HOME/kiwi-work/reddit-hunt}"
FACTORY="${FACTORY:-$HOME/kiwi-work/factory}"
KDISPATCH="${KDISPATCH:-$FACTORY/bin/kdispatch}"
HOURS="${REDDIT_HUNT_HOURS:-168}"
MAX_PAGES="${REDDIT_HUNT_MAX_PAGES:-8}"
mkdir -p "$BASE/out" "$BASE/logs"

DAY="$(TZ=America/Chicago date +%F)"
status=0
summary=$(python3 "$CHECKOUT/ops/reddit-hunt/hunt.py" \
  --subs-file "$CHECKOUT/ops/reddit-hunt/subs.txt" \
  --phrases-file "$CHECKOUT/ops/reddit-hunt/phrases.txt" \
  --db "$BASE/hunt.db" \
  --out-dir "$BASE/out" \
  --hours "$HOURS" \
  --max-pages "$MAX_PAGES" \
  --pay-focus) || status=$?

triage=" triage=skipped"
if [ "$status" -eq 0 ] && [ -f "$BASE/out/${DAY}.md" ]; then
  emitted=$(grep -c '^### ' "$BASE/out/${DAY}.md" 2>/dev/null || true)
  emitted=${emitted:-0}
  if [ "$emitted" -gt 0 ]; then
    if [ -x "$KDISPATCH" ]; then
      # Any idle fx-* agent? jobs.sh prints a table ending with AGENT/STATE rows.
      idle=""
      if [ -x "$FACTORY/bin/jobs.sh" ]; then
        idle=$("$FACTORY/bin/jobs.sh" 2>/dev/null | awk '
          $1 ~ /^fx-/ && $2 == "idle" { print $1; exit }
        ') || true
      fi
      if [ -n "$idle" ]; then
        task_id="reddit-hunt-${DAY}"
        task="$FACTORY/tasks/${task_id}.md"
        mkdir -p "$FACTORY/tasks"
        {
          echo "type: summary"
          echo
          echo "Read the prompt in $CHECKOUT/ops/reddit-hunt/triage.md and apply it to the attached daily file."
          echo "The daily file is $BASE/out/${DAY}.md. Read that file from disk. Do not invent posts."
          echo "Write your full result to results/${task_id}.md as you go."
          echo "End with ## Summary and a final line DONE."
          echo "Never post to Reddit. Never include ad-like links or a price in a reply draft."
          echo
          echo "## Prompt"
          echo
          cat "$CHECKOUT/ops/reddit-hunt/triage.md"
          echo
          echo "Attached daily file: $BASE/out/${DAY}.md"
        } > "$task"
        tstatus=0
        KD_TIMEOUT="${KD_TIMEOUT:-1200}" "$KDISPATCH" route summary "$task_id" \
          >/dev/null 2>>"$BASE/logs/hunt.stderr.log" || tstatus=$?
        if [ -f "$FACTORY/results/${task_id}.md" ]; then
          cp "$FACTORY/results/${task_id}.md" "$BASE/out/${DAY}-triage.md"
          triage=" triage=ok idle=$idle exit=$tstatus"
        else
          triage=" triage=no-result idle=$idle exit=$tstatus"
        fi
      else
        triage=" triage=skipped-no-idle-agent"
      fi
    else
      triage=" triage=skipped-no-kdispatch"
    fi
  else
    triage=" triage=skipped-no-emitted"
  fi
fi

wstatus=0
python3 "$CHECKOUT/ops/reddit-hunt/weekly.py" --out-dir "$BASE/out" \
  --week-ending "$DAY" >/dev/null || wstatus=$?

echo "$(TZ=America/Chicago date '+%F %T %Z') hunt_exit=$status${triage} weekly_exit=$wstatus ${summary}" >> "$BASE/logs/hunt.stdout.log"
exit "$status"
