#!/bin/bash
# 🚀🩺 HehuLab — update everything, then the deep system test (it fixes what it safely can, then tests again).
# Dec 15: 3-screen Create · AI writer "change it with words" · plans (Education · Creator · both) · Education demo lock
# Run: bash ~/update_and_test.sh
set -e
echo "━━━ 1/3 Updating the server + website (go.sh) ━━━"
bash ~/go.sh
BR=https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server/deploy
for f in system_test.sh plan_events.sh writer_key.sh edu_voices.sh; do curl -sL $BR/$f -o ~/$f; done
set +e
echo; echo "━━━ 2/3 Stripe: monthly plan messages ━━━"
bash ~/plan_events.sh
echo; echo "━━━ 3/3 Deep system test ━━━"
bash ~/system_test.sh
