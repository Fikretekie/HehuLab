#!/bin/bash
# 🎧 HehuLab — hear the Studio voice with the NEW model, faster pace and pauses at commas + periods (Dec 13, 2026)
# Does: 1) bash ~/go.sh (new pace/pause code) 2) switch to the 4-language model (undo printed) 3) one test voice
# Run: bash ~/voice_try.sh            (voice studio_same)   ·   bash ~/voice_try.sh news_blend
set -e
B=hehulab-voices-data
P=studio/
VOICE=${1:-studio_same}
echo "━━━ 1/3 Updating the server ━━━"; bash ~/go.sh
echo; echo "━━━ 2/3 Using the new 4-language model ━━━"
curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/531db72/studio-server/deploy/model_switch.sh -o ~/model_switch.sh
bash ~/model_switch.sh
echo; echo "━━━ 3/3 Test voice ($VOICE) ━━━"
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
JID=$JID VOICE=$VOICE python3 - <<'PY'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")
text = ("ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም። ሎሚ ኣብ ኣስመራ፣ ኣብ ምጽዋዕን ኣብ ከረንን ጽቡቕ ኣየር ክህሉ እዩ። "
        "ሓረስቶት ኣብ ቆላን ደጋን፣ ጽቡቕ ምህርቲ ይጽበዩ ኣለዉ። ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ። የቐንየልና፡ ሰናይ መዓልቲ ይግበረልኩም።")
job = {"id": JID, "kind": "voice", "text": text, "voice": os.environ["VOICE"], "style": "news",
       "title": "🎧 Voice try — faster + pauses (new model)", "owner": "admin", "email": "",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
print("   ✓ queued")
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo "   Live progress (the GPU needs ~5-8 min to start). Order page:"
echo "   https://staging.hehulab.org/studio/video/?id=$JID"
LAST=""
for i in $(seq 1 60); do
  ST=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null || echo '{}')
  LINE=$(echo "$ST" | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status','?'), s.get('progress',''), '%', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST="$LINE"
  case "$LINE" in done*|failed*) break;; esac
  sleep 20
done
[[ "$LINE" == done* ]] && echo && echo "🎧 Listen: open the order page above (or this 1-hour link):" && \
  echo "   $(aws s3 presign s3://$B/${P}jobs/$JID/out/voice.mp3 --expires-in 3600)"
