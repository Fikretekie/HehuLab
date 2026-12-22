#!/bin/bash
# 🎙️ HehuLab — the journalist's NARRATION with a DIFFERENT girl's SOUND (Fik, Dec 21: "she sounds the same as her").
# Uses her story clips 1 and 2 from step 2 (they keep her way of telling), and the sound of Ruth, Adiam, Aki and a mix
# of all three (70%) with only 30% of her voice. 8 test files, each also saved as a voice card for step 3. ~15 minutes.
# Run:  bash ~/blend_try.sh            (or: bash ~/blend_try.sh 0.2   → only 20% of her voice)
set -e
B=hehulab-voices-data
P=studio/
SRC=1222-002350-315d3b
SHARE=${1:-0.3}
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "🎙️ Narration + new sound (order $JID, her share $SHARE)"
echo "1. Collecting Ruth, Adiam and Aki's Tigrinya recordings..."
JID=$JID SRC=$SRC SHARE=$SHARE python3 - <<'PY'
import boto3, json, os, random
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, JID, SRC = "hehulab-voices-data", "studio/", os.environ["JID"], os.environ["SRC"]
s3 = boto3.client("s3")
random.seed(3)
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
WANT = {"Ruth": "ruth", "Adiam": "adiam", "Aki": "aki"}
found = {n: [] for n in WANT}
kw = {"FilterExpression": Attr("audioKey").exists() & Attr("lang").eq("ti")}
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        who = str(it.get("displayName", "")).lower()
        if it.get("status") not in ("approved", "auto_approved"):
            continue
        for n, w in WANT.items():
            if who.startswith(w):
                found[n].append(it["audioKey"])
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
girls = []
for n, keys in found.items():
    random.shuffle(keys)
    print(f"   👩 {n}: {len(keys)} recordings")
    if len(keys) >= 3:
        girls.append({"name": n, "keys": keys[:40]})
if not girls:
    raise SystemExit("   STOP: no recordings of Ruth, Adiam or Aki. Send Claude a screenshot.")
job = {"id": JID, "kind": "blendtry", "owner": "admin", "email": "", "style": "voice", "title": "🎙️ Narration + new sound",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0},
       "style_keys": {"story1": f"{P}jobs/{SRC}/out/her_story_1.mp3", "story2": f"{P}jobs/{SRC}/out/her_story_2.mp3"},
       "girls": girls, "her_share": float(os.environ["SHARE"]), "card_prefix": "jb_",
       "line": "ቅድሚ ብዙሕ ዓመታት፡ ኣብ ሓንቲ ንእሽቶ ዓዲ ኣብ ከበሳ ኤርትራ፡ ሓደ ለባም ሰብኣይ ይነብር ነበረ። ንሱ ንኹሉ ሰብ ብፍቕሪ ይሰምዖ ነበረ።"}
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
for i in $(seq 1 120); do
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
print(f\"\n🎙️ Narration = 100% the journalist · sound = {int(r.get('her_share',0)*100)}% her + {100-int(r.get('her_share',0)*100)}% the other girl\")
for x in r.get('tries',[]): print(f\"   {x['name']}: AI {x['clear_pct']}% clear\")"
  echo
  echo "🎧 Listen (links work for 1 hour — open them right away). blend_story1_ruth = her story-1 narration with Ruth's sound, and so on:"
  for k in $(echo "$ST" | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin).get('outputs',[])))"); do
    echo "   ▶️ $(basename $k):"
    echo "   $(aws s3 presign s3://$B/$k --expires-in 3600)"
  done
  echo
  echo "✅ Done. Tell Claude which one sounds best AND not like her, e.g. story1_mix."
else
  echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"
fi
