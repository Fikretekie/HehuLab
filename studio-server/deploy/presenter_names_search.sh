#!/bin/bash
# 🔎 HehuLab — find the names Fik gave the 4 teacher girls (Bilen, Tigre, Kunama, Somali pictures). Read-only.
# Looks in: the Studio presenter settings, the Nov 25 staging website backup, and the Voices app folder.
# Run: bash ~/presenter_names_search.sh
B=hehulab-voices-data
echo "━━━ 1. Studio presenter settings (Owner page) ━━━"
aws s3 cp s3://$B/studio/config/presenters.json - 2>/dev/null || echo "   (no names saved there yet)"
echo; echo "━━━ 2. Old staging website (Nov 25 backup): text near each teacher picture ━━━"
T=$(mktemp -d)
aws s3 cp s3://$B/backups/staging-20261125-1240/ $T/ --recursive --exclude "*" --include "*.html" --include "*.js" --include "*.json" --include "*.txt" --only-show-errors
for g in bilen tigre kunama somali; do
  echo "   — $g —"
  grep -rhoE ".{0,160}teachers/$g\.(jpg|png|webp).{0,160}" $T 2>/dev/null | head -3 | sed 's/^/     /'
  grep -rhoiE "[\"']?(name|title|alt)[\"']?\s*[:=]\s*[\"'][^\"']{2,40}[\"'][^{}]{0,80}$g" $T 2>/dev/null | head -3 | sed 's/^/     /'
done
echo; echo "━━━ 3. Voices app folder in CloudShell ━━━"
grep -rIhoiE ".{0,120}(bilen|tigre|kunama|somali)[^ ]{0,10}\.(jpg|png).{0,120}" ~/hehulab-voices 2>/dev/null | head -8 | sed 's/^/   /' || true
echo; echo "✅ Done (nothing changed). Copy everything above and send it to Claude."
