#!/bin/bash
# 🎨💰 Dec 26: which AI painter draws the pictures? No deploy needed, it works within a minute (prices change with it).
#   bash ~/painter.sh flash   = Seedream 5 Flash first ($0.018 a picture, half the price), Lite is the back-up
#   bash ~/painter.sh lite    = back to Seedream 5 Lite ($0.035 a picture)
#   bash ~/painter.sh         = only show which one is on
F=s3://hehulab-voices-data/studio/config/painter.json
case "$1" in
  flash|lite) echo "{\"painter\": \"$1\"}" | aws s3 cp - $F --content-type application/json >/dev/null || { echo "❌ Could not save the switch"; exit 1; } ;;
  "") ;;
  *) echo "❌ Write flash or lite after the command"; exit 1 ;;
esac
NOW=$(aws s3 cp $F - 2>/dev/null | grep -o 'flash\|lite'); echo "🎨 The Studio draws with: Seedream 5 ${NOW:-lite (never switched)}"
