#!/bin/bash
# 🔍 Shows (on screen) the part of the Voices app that adds lines to a person's folder,
#    so Claude can write update 49. Read-only: nothing is changed.
# Usage:  bash ~/voices_show_folder_code.sh
D=~/hehulab-voices
echo "━━━ Files in $D ━━━"
ls -la "$D" | head -40
echo
echo "━━━ Where the 'too many lines' message and folder-adding code live ━━━"
grep -rn -i --include=*.py --include=*.js --include=*.mjs --include=*.html \
  -e "300" -e "too many" -e "too long" -e "folder" "$D" 2>/dev/null \
  | grep -v node_modules | cut -c1-200 | head -80
echo
echo "━━━ The add-to-folder code (around the limit message) ━━━"
F=$(grep -rl -i --include=*.py --include=*.js --include=*.mjs -e "folder" "$D" 2>/dev/null | grep -v node_modules | head -3)
for f in $F; do
  echo "##### $f"
  L=$(grep -n -i -e "300" -e "too many" "$f" | head -1 | cut -d: -f1)
  if [ -n "$L" ]; then S=$((L>60 ? L-60 : 1)); sed -n "${S},$((L+60))p" "$f" | cat -n | sed "s/^/   /"; fi
done
echo
echo "✅ Done — nothing was changed. Copy everything above and send it to Claude."
