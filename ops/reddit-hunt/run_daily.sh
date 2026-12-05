#!/bin/bash
# Retired daily 6:00 AM entry point. Jilsha asked on 2026-11-29 for a weekly
# Monday 6:00 PM CT run instead. This file now execs run_weekly.sh so a stale
# launchd job cannot keep scanning every morning. Install the updated plist
# (Weekday=1, Hour=18) from com.vilouraai.reddit-hunt.plist.
set -euo pipefail
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/run_weekly.sh" "$@"
