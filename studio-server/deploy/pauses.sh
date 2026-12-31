#!/bin/bash
# 🌬️ Dec 30: how our voices stop in documentaries and stories. No deploy needed, it counts from the next film on.
#   bash ~/pauses.sh old   = the snapshot: the stops as they were before Dec 30
#   bash ~/pauses.sh new   = the new stops (documentary: a breath about every 5 seconds · storytelling: more and longer stops)
#   bash ~/pauses.sh       = only show which one is on
F=s3://hehulab-voices-data/studio/config/pauses.json
case "$1" in
  old|new) echo "{\"pauses\": \"$1\"}" | aws s3 cp - $F --content-type application/json >/dev/null || { echo "❌ Could not save the switch"; exit 1; } ;;
  "") ;;
  *) echo "❌ Write old or new after the command"; exit 1 ;;
esac
NOW=$(aws s3 cp $F - 2>/dev/null | grep -o 'old\|new'); echo "🌬️ The voices use the ${NOW:-new} stops"
