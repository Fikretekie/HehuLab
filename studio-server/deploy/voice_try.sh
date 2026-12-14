#!/bin/bash
# 🎧 HehuLab — hear the Studio voice with the NEW model, faster pace and pauses at commas + periods (Dec 13, 2026)
# Does: 1) bash ~/go.sh (new pace/pause code) 2) switch to the 4-language model (undo printed)
#       3) three test voices of the same text — 1 comma pieces · 2 whole sentence · 3 whole + pause hint
# Run: bash ~/voice_try.sh            (voice studio_same)   ·   bash ~/voice_try.sh news_blend
set -e
B=hehulab-voices-data
P=studio/
VOICE=${1:-studio_same}
echo "━━━ 1/3 Updating the server ━━━"; bash ~/go.sh
echo; echo "━━━ 2/3 Using the new 4-language model ━━━"
curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/531db72/studio-server/deploy/model_switch.sh -o ~/model_switch.sh
bash ~/model_switch.sh
echo; echo "━━━ 3/3 Three test voices ($VOICE): 1 comma pieces · 2 whole sentence · 3 whole + pause hint ━━━"
IDS=""
for MODE in split whole hint; do
  JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n'); IDS="$IDS $JID"
  JID=$JID VOICE=$VOICE MODE=$MODE python3 - <<'PY2'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID, MODE = "hehulab-voices-data", "studio/", os.environ["JID"], os.environ["MODE"]
s3 = boto3.client("s3")
text = ("ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም። ሎሚ ኣብ ኣስመራ፣ ኣብ ምጽዋዕን ኣብ ከረንን ጽቡቕ ኣየር ክህሉ እዩ። "
        "ሓረስቶት ኣብ ቆላን ደጋን፣ ጽቡቕ ምህርቲ ይጽበዩ ኣለዉ። ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ። የቐንየልና፡ ሰናይ መዓልቲ ይግበረልኩም።")
name = {"split": "1 comma pieces", "whole": "2 whole sentence", "hint": "3 whole + pause hint"}[MODE]
job = {"id": JID, "kind": "voice", "text": text, "voice": os.environ["VOICE"], "style": "news", "comma_mode": MODE,
       "title": f"🎧 Voice try {name}", "owner": "admin", "email": "",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
print(f"   ✓ queued {name}: {JID}")
PY2
  sleep 1
done
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo "   Live progress (the GPU needs ~5-8 min to start, then ~1 min each):"
LAST=$(echo $IDS | awk '{print $3}'); PREV=""
for i in $(seq 1 75); do
  ROW=""
  for J in $IDS; do
    ROW="$ROW $(aws s3 cp s3://$B/${P}jobs/$J/status.json - 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('status','?'))")"
  done
  [ "$ROW" != "$PREV" ] && echo "   $(date +%H:%M) 1:$(echo $ROW | awk '{print $1}') · 2:$(echo $ROW | awk '{print $2}') · 3:$(echo $ROW | awk '{print $3}')" && PREV="$ROW"
  case "$(echo $ROW | awk '{print $3}')" in done|failed) break;; esac
  sleep 20
done
echo; echo "🎧 Listen (order pages; or the 1-hour links):"
N=1
for J in $IDS; do
  echo "   $N) https://staging.hehulab.org/studio/video/?id=$J"
  echo "      $(aws s3 presign s3://$B/${P}jobs/$J/out/voice.mp3 --expires-in 3600)"
  N=$((N+1))
done
echo "Tell Claude which one sounds best: 1, 2 or 3."
