#!/bin/bash
# 🚀 HehuLab Studio: one command for everything. It downloads the newest scripts from GitHub (no uploads,
# no rm), then: 1 updates the server · 2 updates staging · 3 makes you the owner · 4 HehuLab emails.
#   bash ~/go.sh
set -e
BRANCH=studio-v1
RAW=https://raw.githubusercontent.com/Fikretekie/HehuLab/$BRANCH/studio-server/deploy
# your email is asked once, then remembered in ~/.hehu_email
EMAIL=$(cat ~/.hehu_email 2>/dev/null || true)  # no saved email yet on the first run: fine
while ! echo "$EMAIL" | grep -qE '^[^@ ]+@[^@ ]+\.[A-Za-z]+$'; do
  read -rp "Your HehuLab sign-up email (English keyboard): " EMAIL
done
echo "$EMAIL" > ~/.hehu_email
echo "👤 $EMAIL"
echo "⬇️  Getting the newest scripts..."
for f in studio_deploy studio_users studio_email studio_payments studio_social studio_auth deploy_staging ami_build oregon voice_learn voice_night pauses; do
  curl -fsSL "$RAW/$f.sh" -o ~/$f.sh && echo "   ✓ $f.sh"
done
echo; echo "━━━ 1/4 Server ━━━";   bash ~/studio_deploy.sh $BRANCH
echo; echo "━━━ 2/4 Website ━━━";  bash ~/deploy_staging.sh $BRANCH
echo; echo "━━━ 3/4 Owner ━━━";    bash ~/studio_users.sh owner "$EMAIL"
echo; echo "━━━ 4/4 Emails ━━━";   bash ~/studio_email.sh
echo; echo "🎉 All done. Log out and in on https://staging.hehulab.org/studio/ and press ⚙️"
