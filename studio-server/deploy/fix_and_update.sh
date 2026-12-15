#!/bin/bash
# 🔧 HehuLab — put the NEW site + server back and add today's work (Dec 15, 2026).
# Why: the first system test "fixed" the site with the wrong branch (main) → the old blue site + old server came back.
# This: 1) go.sh (studio-v1: new site + server)  2) teacher photos for Hodan (Somali) and Neema (Swahili)
#       3) the fixed system test  4) Amharic kids' voices + any missing Somali/Swahili lines (GPU, ~30 min, by itself)
# Run: bash ~/fix_and_update.sh
set -e
B=hehulab-voices-data
SITE=hehulab-kids-staging-807954077262
BR=https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server/deploy
echo "━━━ 1/4 New site + server (studio-v1) ━━━"
bash ~/go.sh
for f in system_test.sh plan_events.sh writer_key.sh edu_voices.sh; do curl -sL $BR/$f -o ~/$f; done
echo; echo "━━━ 2/4 Teacher photos (Hodan = Somali · Neema = Swahili) ━━━"
for g in somali bilen tigre kunama; do
  aws s3 cp s3://$B/backups/staging-20261125-1240/images/teachers/$g.jpg s3://$SITE/images/teachers/$g.jpg --only-show-errors \
    --content-type image/jpeg && echo "   ✅ images/teachers/$g.jpg"
done
set +e
echo; echo "━━━ 3/4 System test ━━━"
bash ~/system_test.sh
echo; echo "━━━ 4/4 Amharic kids' voices (+ missing Somali/Swahili lines) ━━━"
NODEPLOY=1 bash ~/edu_voices.sh fill
