#!/bin/bash
# 🧪 HehuLab Studio — make the new news/documentary AI voice: a blend of
#    the news reader 35% · Ruth 25% · Adiam 20% · Aki 20%   (Fik, Dec 10 — Studio only, never for kids)
# Run:  bash ~/news_voice_card.sh                                   (today's language model)
#       bash ~/news_voice_card.sh news_blend training/v3/studio/model (the newly trained one)
# It picks Tigrinya clips of each speaker (approved recordings only; the news reader's files from news_reader/),
# starts the Studio GPU, and the GPU makes the voice card + 2 test MP3s (new voice and today's voice, same lines).
# Live progress is printed here; at the end you get 2 links to listen. About 20–30 minutes.
set -e
B=hehulab-voices-data
P=studio/
NAME=${1:-news_blend}
LANGBASE=${2:-}
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "🧪 New AI voice “$NAME” (order $JID)"
echo "1. Choosing the clips..."
JID=$JID NAME=$NAME LANGBASE=$LANGBASE python3 - <<'PY'
import boto3, json, os, random
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, JID, NAME = "hehulab-voices-data", "studio/", os.environ["JID"], os.environ["NAME"]
s3 = boto3.client("s3")
random.seed(11)
# the news reader: every audio in news_reader/ (copies with the same size and the intro left out)
seen, reader = set(), []
for o in s3.list_objects_v2(Bucket=B, Prefix="news_reader/").get("Contents", []):
    k = o["Key"]
    if k.lower().endswith((".mp3", ".mpeg", ".m4a", ".wav")) and "intro" not in k.lower() and o["Size"] not in seen:
        seen.add(o["Size"]); reader.append(k)
# Ruth, Adiam, Aki: their approved TIGRINYA recordings (never Amharic — voices never mix languages)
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
speakers = [{"name": "news reader", "weight": 0.35, "keys": reader}]
for n, w in (("Ruth", 0.25), ("Adiam", 0.20), ("Aki", 0.20)):
    keys = found[n]
    random.shuffle(keys)
    speakers.append({"name": n, "weight": w, "keys": keys[:80]})
for s in speakers:
    print(f"   🎙️ {s['name']:<12} {s['weight']:.0%}  ·  {len(s['keys'])} clips to choose from")
    if len(s["keys"]) < 3:
        raise SystemExit(f"   STOP: too few clips for {s['name']}. Send Claude a screenshot.")
job = {"id": JID, "kind": "voicecard", "name": NAME, "lang_base": os.environ.get("LANGBASE", ""), "base": "studio_same", "only": "studio", "speakers": speakers,
       "title": f"🧪 New AI voice: {NAME}", "owner": "admin", "email": "", "style": "voice",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0},
       "sentences": ["ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም።",
                     "ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ክህሉ እዩ፡ ድሕሪ ቀትሪ ግን ቀሊል ዝናብ ይጽበ።",
                     "ሓድሽ ቤት ትምህርቲ ኣብ ከተማ ተኸፊቱ፡ ብዙሓት ቆልዑ ድማ ትምህርቲ ጀሚሮም።",
                     "ኣብ ዝቕጽል ዜና ክንራኸብ ኢና፡ ሰናይ መዓልቲ ይግበረልኩም።"]}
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
  echo
  echo "🎧 Listen now (links work for about 1 hour — open them right away):"
  for k in $(echo "$ST" | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin).get('outputs',[])))"); do
    echo "   ▶️ $(basename $k):"
    echo "   $(aws s3 presign s3://$B/$k --expires-in 3600)"
  done
  echo
  echo "✅ Done. sample_$NAME.mp3 = the NEW voice · sample_studio_same.mp3 = today's voice (same 4 lines)."
else
  echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"
fi
