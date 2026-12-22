#!/bin/bash
# 🎙️ HehuLab — the journalist as our lead voice, STEP 2 (Fik, Dec 21): find her best style clips.
# The GPU listens to all her recordings (news_reader/), keeps only HER voice (no guests, no music), picks 4 clips each
# for 📖 storytelling, 📰 news and 📢 lively, and lets the AI read one test line in each style.
# You get 24 links: her_story_1.mp3 = her real clip · ai_story_1.mp3 = our AI in that style. About 20–30 minutes.
# Run:  bash ~/style_clips.sh
set -e
B=hehulab-voices-data
P=studio/
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "🎙️ Her style clips (order $JID)"
echo "1. Collecting her recordings..."
JID=$JID python3 - <<'PY'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")
seen, keys = set(), []
for o in s3.list_objects_v2(Bucket=B, Prefix="news_reader/").get("Contents", []):
    k = o["Key"]
    if k.lower().endswith((".mp3", ".mpeg", ".m4a", ".wav")) and "intro" not in k.lower() and o["Size"] not in seen:
        seen.add(o["Size"]); keys.append(k)
print(f"   ✓ {len(keys)} recordings")
job = {"id": JID, "kind": "styleclips", "keys": keys, "per_style": 4, "owner": "admin", "email": "", "style": "voice",
       "title": "🎙️ Journalist style clips", "created": datetime.now(timezone.utc).isoformat(),
       "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0},
       "lines": {"story": "ቅድሚ ብዙሕ ዓመታት፡ ኣብ ሓንቲ ንእሽቶ ዓዲ ኣብ ከበሳ ኤርትራ፡ ሓደ ለባም ሰብኣይ ይነብር ነበረ።",
                 "news": "ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም። ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ክህሉ እዩ።",
                 "lively": "ሎሚ ጥራይ፡ ኩሉ ነገር ብፍሉይ ዋጋ! ቀልጢፍኩም ንዑ!"}}
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
PY
echo "2. Starting the GPU machine..."
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ asked (it takes 5–10 minutes to start)"
echo "3. Live progress (updates every 30 seconds — leave this window open):"
LAST=""
for i in $(seq 1 160); do
  ST=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null || echo '{}')
  LINE=$(echo "$ST" | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep 30
done
if [[ "$LINE" == done* ]]; then
  echo "$ST" | python3 -c "
import json,sys
r=json.load(sys.stdin).get('report',{})
print(f\"\n👤 {r.get('her',0)} of {r.get('pieces',0)} pieces are clearly her · {r.get('clean',0)} without music\")
for st,rows in r.get('picked',{}).items():
    for x in rows: print(f\"   {st}_{x['n']}: {x['file'][:45]} at {x['at_min']} min · AI {x['clear_pct']}% clear\")"
  echo
  echo "🎧 Listen (links work for 1 hour — open them right away). her_ = her real clip · ai_ = our AI in that style:"
  for k in $(echo "$ST" | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin).get('outputs',[])))"); do
    echo "   ▶️ $(basename $k):"
    echo "   $(aws s3 presign s3://$B/$k --expires-in 3600)"
  done
  echo
  echo "✅ Done. Tell Claude the best number for each style, e.g. story 2 · news 1 · lively 3."
else
  echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"
fi
