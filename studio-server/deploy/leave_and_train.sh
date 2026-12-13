#!/bin/bash
# 🧳 HehuLab — ONE script before leaving (Dec 13, 2026):
#   1. bash ~/go.sh  → sends the new "start by itself" server code (live progress on screen)
#   2. downloads + runs auto_somali_swahili.sh → after the Somali download: Swahili download → training of all 4 languages
# Run: bash ~/leave_and_train.sh
set -e
echo "━━━ 1/2 Updating the server (go.sh) ━━━"
bash ~/go.sh
echo
echo "━━━ 2/2 Saving the auto-start (Somali → Swahili → training) ━━━"
curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/e6c9cf8/studio-server/deploy/auto_somali_swahili.sh -o ~/auto_somali_swahili.sh
bash ~/auto_somali_swahili.sh
