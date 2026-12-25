#!/bin/bash
# 🔀 Dec 25: which AI plans the scenes, fixes and checks the pictures? No deploy needed, it works within a minute.
#   bash ~/text_ai.sh openai   = back to OpenAI (GPT-6 Sol + Luna)
#   bash ~/text_ai.sh qwen     = Qwen first, OpenAI as the back-up
#   bash ~/text_ai.sh          = only show which one is on
F=s3://hehulab-voices-data/studio/config/text_ai.json
case "$1" in
  qwen|openai) echo "{\"ai\": \"$1\"}" | aws s3 cp - $F --content-type application/json >/dev/null || { echo "❌ Could not save the switch"; exit 1; } ;;
  "") ;;
  *) echo "❌ Write qwen or openai after the command"; exit 1 ;;
esac
NOW=$(aws s3 cp $F - 2>/dev/null | grep -o 'openai\|qwen'); echo "🔀 The Studio uses: ${NOW:-qwen (never switched)}"
