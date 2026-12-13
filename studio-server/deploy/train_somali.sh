#!/bin/bash
# 🌍 HehuLab — teach the STUDIO language model SOMALI (free CC BY 4.0 clips) while keeping Tigrinya + Amharic: ALL approved recordings, the
# news reader's sentence clips, then a fair test: OLD vs NEW model, same voice, same 12 sentences, scored by our
# listening AI. About 3 hours on the GPU (~$7). The old model is never overwritten; you switch only if NEW wins.
# Run: bash ~/train_somali.sh   (after somali_data.sh). Somali gets its own [so] tag; Tigrinya is scored as before,
# Somali is judged by ear (sample_new_languages.mp3). The model is saved to training/v3/multi/model (nothing overwritten).
set -e
B=hehulab-voices-data
P=studio/
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "🌍 Studio language model — learning Somali (order $JID)"
echo "1. Collecting the approved recordings with text..."
JID=$JID python3 - <<'PY'
import boto3, json, os
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
rows, kw = [], {"FilterExpression": Attr("audioKey").exists() & Attr("lang").is_in(["ti", "am"])}
skip = {"no text": 0, "not approved": 0, "length": 0, "clipped": 0}
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        text = str(it.get("tigrinyaText") or "").strip()
        sec = float(it.get("durationSec") or 0)
        clip = float((it.get("quality") or {}).get("clipRatio") or 0)
        if it.get("status") not in ("approved", "auto_approved"):
            skip["not approved"] += 1
        elif not text:
            skip["no text"] += 1
        elif not 1.5 <= sec <= 15:
            skip["length"] += 1
        elif clip > 0.001:
            skip["clipped"] += 1
        else:
            rows.append({"audio": it["audioKey"], "text": text, "lang": it["lang"], "speaker": str(it.get("userId")), "sec": sec})
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
news = 0
try:
    body = s3.get_object(Bucket=B, Key="training/v2/news_reader/manifest.jsonl")["Body"].read().decode()
    for l in body.splitlines():
        if l.strip():
            m = json.loads(l)
            if 1.5 <= m["seconds"] <= 15:
                rows.append({"audio": m["audio"], "text": m["text"], "lang": "ti", "speaker": "news_reader", "sec": m["seconds"],
                             "ai_text": bool(m.get("ai_text"))}); news += 1
except Exception:
    pass
so = 0
for l in s3.get_object(Bucket=B, Key="training/v3/somali/manifest.jsonl")["Body"].read().decode().splitlines():
    if l.strip():
        m = json.loads(l)
        rows.append({"audio": m["audio"], "text": m["text"], "lang": "so", "speaker": "so:" + (m.get("speaker") or "free"),
                     "sec": m["seconds"]}); so += 1
ti, am = sum(1 for r in rows if r["lang"] == "ti"), sum(1 for r in rows if r["lang"] == "am")
print(f"   ✓ Tigrinya {ti:,} (of them news reader {news}) · Amharic {am:,} · Somali {so:,} (free, CC BY 4.0)")
print("   left out: " + " · ".join(f"{k} {v:,}" for k, v in skip.items()))
s3.put_object(Bucket=B, Key="training/v3/multi/data.jsonl", Body="\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode())
TESTS = ["ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም።", "ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ክህሉ እዩ።", "ሓድሽ ቤት ትምህርቲ ኣብ ከተማ ተኸፊቱ።",
         "ሓረስቶት ጽቡቕ ምህርቲ ይጽበዩ ኣለዉ።", "ኣብ ዝቕጽል ዜና ክንራኸብ ኢና።", "ቡን ኣብ ባህልና ዓቢ ቦታ ኣለዎ።",
         "ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ።", "እዚ ሓድሽ ድኳን ብዙሕ ኣቕሑ ኣለዎ።", "ማይ ምስታይ ንጥዕና ጠቓሚ እዩ።",
         "ሓደ ግዜ ኣብ ርሑቕ ዓዲ ሓደ ለባም ሓረስታይ ይነብር ነበረ።", "ጽባሕ ደበናን ቀሊል ንፋስን ክህሉ እዩ።", "የቐንየልና፡ ሰናይ መዓልቲ ይግበረልኩም።"]
LISTEN = [["Salaan, ku soo dhawoow wararka maanta.", "so"], ["Maanta cimiladu waa fiican tahay.", "so"],
          ["Carruurtu waxay ku ciyaarayaan dugsiga.", "so"], ["Mahadsanid, maalin wanaagsan.", "so"]]
job = {"id": JID, "kind": "train", "data_key": "training/v3/multi/data.jsonl", "base": "training/v3/studio/model",
       "out": "training/v3/multi/model", "budget_min": 150, "card": "studio_same", "tests": TESTS, "listen": LISTEN,
       "repeat": {"news_reader": 5},  # ⭐ the news reader is very fluent: her sentences count 5x
       "title": "🌍 Studio language model — learning Somali", "owner": "admin", "email": "", "style": "voice",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
PY
echo "2. Starting the GPU machine (if it is off)..."
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ asked"
echo "3. Live progress (every minute — about 3 hours; you can close this window and check later with:"
echo "   bash ~/studio_status.sh )"
LAST=""
for i in $(seq 1 240); do
  ST=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null || echo '{}')
  LINE=$(echo "$ST" | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('progress',0), '% ·', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep 60
done
if [[ "$LINE" == done* ]]; then
  echo
  echo "🎧 Old vs new (Tigrinya) + 🌍 the new model reading Somali (links work about 1 hour):"
  for k in $(echo "$ST" | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin).get('outputs',[])))"); do
    echo "   ▶️ $(basename $k): $(aws s3 presign s3://$B/$k --expires-in 3600)"
  done
  echo
  echo "If the NEW model is clearer, tell Claude — the switch is one short command."
fi
