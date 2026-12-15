#!/bin/bash
# 🧒🌍 HehuLab — Somali + Swahili voices for the KIDS' website (Dec 15, 2026).
# Our AI voice (Studio voice, 4-language model ~83%) reads every line the kids' site can say in Somali and Swahili:
# letters (as sounds: b → "ba"), numbers, all lesson words and sentences, cheers and Rodas's teacher lines.
# Then the files are copied to the website (voices/ai/so + sw), where Rodas plays them.
# Run:  bash ~/edu_voices.sh            (deploy + queue + live progress, then publishes by itself; ~30-40 min)
#       bash ~/edu_voices.sh fill       (only the lines that are still missing, then publishes)
#       bash ~/edu_voices.sh publish    (only the copy to the website, if you closed it before the end)
B=hehulab-voices-data
SITE=hehulab-kids-staging-807954077262
P=studio/
publish() {
  echo "━━━ Copying the voices to the kids' website ━━━"
  for L in so sw am; do
    aws s3 ls s3://$B/${P}edu_voices/$L.json >/dev/null || { echo "   ⚠️ $L not made yet"; continue; }
    aws s3 sync s3://$B/${P}edu_voices/$L/ s3://$SITE/voices/ai/$L/ --only-show-errors --content-type audio/mpeg
    aws s3 cp s3://$B/${P}edu_voices/$L.json s3://$SITE/voices/ai/$L.json --only-show-errors --content-type application/json
    echo "   ✅ $L: $(aws s3 ls s3://$SITE/voices/ai/$L/ | wc -l) audio files on the website"
  done
  CF=$(aws cloudfront list-distributions --query "DistributionList.Items[?contains(Origins.Items[0].DomainName,'$SITE')].Id" --output text | head -1)
  [ -n "$CF" ] && aws cloudfront create-invalidation --distribution-id "$CF" --paths "/voices/ai/*" >/dev/null && echo "   ✅ website cache refreshed"
  echo "🎧 Try it: staging.hehulab.org/app/ → pick Somali or Swahili → Learn → a lesson."
}
[ "$1" = "publish" ] && { publish; exit 0; }
FILL=false
[ "$1" = "fill" ] && FILL=true   # 🔁 only the lines still missing (tries short ones again with "." and "!")
set -e
echo "━━━ 1/3 Updating the server + website (go.sh) ━━━"
[ -n "$NODEPLOY" ] && echo "   (skipped: already updated)" || bash ~/go.sh
echo; echo "━━━ 2/3 Queuing the Somali + Swahili kids' voices ━━━"
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
for L in so sw am; do
  curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server/data/edu_lines_$L.json -o /tmp/edu_$L.json
done
JID=$JID FILL=$FILL python3 - <<'PY'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")
lines = {l: json.load(open(f"/tmp/edu_{l}.json")) for l in ("so", "sw", "am")}
job = {"id": JID, "kind": "edu_voices", "voice": "studio_same", "lines": lines, "fill": os.environ["FILL"] == "true", "title": "🧒 Kids' voices: Somali + Swahili + Amharic",
       "owner": "admin", "email": "", "created": datetime.now(timezone.utc).isoformat(),
       "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
print(f"   ✓ queued: Somali {len(lines['so'])} · Swahili {len(lines['sw'])} · Amharic {len(lines['am'])} lines  ({JID})")
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo "   Order page: https://staging.hehulab.org/studio/video/?id=$JID"
echo; echo "━━━ 3/3 Live progress (GPU start ~8 min, then ~15-25 min) ━━━"
LAST=""
for i in $(seq 1 150); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status','?'), s.get('progress',''), '%', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST="$LINE"
  case "$LINE" in done*|failed*) break;; esac
  sleep 20
done
[[ "$LINE" == done* ]] && publish || echo "⚠️ Not finished yet. Later run:  bash ~/edu_voices.sh publish"
