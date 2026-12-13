#!/bin/bash
# 📥 HehuLab — bring the FREE Somali speech data into our training folder and check it (Dec 13, 2026).
# Source: skydheere/soomali-asr-dataset on Hugging Face, license CC BY 4.0 (commercial use OK, credit required:
# the credit is saved with every clip and in training/v3/somali/CREDITS.txt).
# Run: bash ~/somali_data.sh
# The GPU downloads it, keeps clean clips (1.5–15 s, with text, not clipped, not silent), saves them as
# training/v3/somali/clips/ + manifest.jsonl, and prints a report + 3 sample clips for you to listen to.
set -e
B=hehulab-voices-data
P=studio/
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "📥 Free Somali speech data → our training folder (order $JID)"
JID=$JID python3 - <<'PY'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")
job = {"id": JID, "kind": "dataset", "repo": "skydheere/soomali-asr-dataset", "lang": "so",
       "out": "training/v3/somali/", "credit": "Somali speech: skydheere/soomali-asr-dataset on Hugging Face (CC BY 4.0)",
       "title": "📥 Free Somali speech data", "owner": "admin", "email": "", "style": "voice",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
print("   ✓ queued")
PY
echo "2. Waking the studio machine..."
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ asked"
echo "3. Live progress (you can close this; the result also shows on the order page):"
echo "   https://staging.hehulab.org/studio/video/?id=$JID"
LAST=""
for i in $(seq 1 120); do
  ST=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null || echo '{}')
  LINE=$(echo "$ST" | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status','?'), s.get('progress',''), '%', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST="$LINE"
  case "$LINE" in done*|failed*) break;; esac
  sleep 30
done
echo "$ST" | python3 -c "
import json,sys
s=json.load(sys.stdin)
for l in s.get('report',[]):
    if l.startswith('REPORT '):
        r=json.loads(l[7:]); print('\n━━━ Somali data ━━━'); [print(f'   {k}: {v}') for k,v in r.items()]
print('\n🎧 Listen to the 3 samples on the order page above.')
"
