#!/bin/bash
# 🔗 HehuLab — start-and-walk-away (Dec 13, 2026): when the Somali download is finished, the server by itself
#   1. downloads the FREE Swahili speech (Google FLEURS, Kenyan Swahili, CC BY 4.0, ~20-30 min), then
#   2. trains the Studio language model ONCE on Tigrinya + Amharic + Somali + Swahili (~2.5 hours, ~$7),
#      with the old-vs-new Tigrinya test + a Somali/Swahili sample to judge by ear.
# Nothing to keep open: the server checks every 15 minutes. Run AFTER bash ~/go.sh (it brings the new server code).
# Run: bash ~/auto_somali_swahili.sh            (waits for the Somali order 1213-194928-77a1d3)
#      bash ~/auto_somali_swahili.sh <order id> (waits for another order)
# The old model is never overwritten: the new one goes to training/v3/multi/model.
set -e
B=hehulab-voices-data
P=studio/
AFTER=${1:-1213-194928-77a1d3}
mk() { echo "$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')"; }
SW=$(mk); sleep 1; TR=$(mk)   # the Swahili download gets the older id, so it runs first
echo "🔗 Auto-start after order $AFTER: Swahili download ($SW) → training ($TR)"
echo "1. Collecting the approved Tigrinya + Amharic recordings (and the news reader)..."
SW=$SW TR=$TR AFTER=$AFTER python3 - <<'PY'
import boto3, json, os
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P = "hehulab-voices-data", "studio/"
SW, TR, AFTER = os.environ["SW"], os.environ["TR"], os.environ["AFTER"]
s3 = boto3.client("s3")
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
rows, kw = [], {"FilterExpression": Attr("audioKey").exists() & Attr("lang").is_in(["ti", "am"])}
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        text = str(it.get("tigrinyaText") or "").strip()
        sec = float(it.get("durationSec") or 0)
        clip = float((it.get("quality") or {}).get("clipRatio") or 0)
        if it.get("status") in ("approved", "auto_approved") and text and 1.5 <= sec <= 15 and clip <= 0.001:
            rows.append({"audio": it["audioKey"], "text": text, "lang": it["lang"], "speaker": str(it.get("userId")), "sec": sec})
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
news = 0
try:
    for l in s3.get_object(Bucket=B, Key="training/v2/news_reader/manifest.jsonl")["Body"].read().decode().splitlines():
        if l.strip():
            m = json.loads(l)
            if 1.5 <= m["seconds"] <= 15:
                rows.append({"audio": m["audio"], "text": m["text"], "lang": "ti", "speaker": "news_reader",
                             "sec": m["seconds"], "ai_text": bool(m.get("ai_text"))}); news += 1
except Exception:
    pass
ti, am = sum(1 for r in rows if r["lang"] == "ti"), sum(1 for r in rows if r["lang"] == "am")
print(f"   ✓ Tigrinya {ti:,} (news reader {news}) · Amharic {am:,}")
s3.put_object(Bucket=B, Key="training/v3/multi/base_rows.jsonl", Body="\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode())
now = datetime.now(timezone.utc).isoformat()
free = {"owner": "admin", "email": "", "style": "voice", "created": now, "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
sw_job = {"id": SW, "kind": "dataset", "repo": "google/fleurs", "config": "sw_ke", "trust_remote_code": True,
          "text_col": "raw_transcription", "lang": "sw", "out": "training/v3/swahili/",
          "credit": "Swahili speech: Google FLEURS, sw_ke (CC BY 4.0)", "title": "📥 Free Swahili speech data (auto)", **free}
TESTS = ["ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም።", "ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ክህሉ እዩ።", "ሓድሽ ቤት ትምህርቲ ኣብ ከተማ ተኸፊቱ።",
         "ሓረስቶት ጽቡቕ ምህርቲ ይጽበዩ ኣለዉ።", "ኣብ ዝቕጽል ዜና ክንራኸብ ኢና።", "ቡን ኣብ ባህልና ዓቢ ቦታ ኣለዎ።",
         "ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ።", "እዚ ሓድሽ ድኳን ብዙሕ ኣቕሑ ኣለዎ።", "ማይ ምስታይ ንጥዕና ጠቓሚ እዩ።",
         "ሓደ ግዜ ኣብ ርሑቕ ዓዲ ሓደ ለባም ሓረስታይ ይነብር ነበረ።", "ጽባሕ ደበናን ቀሊል ንፋስን ክህሉ እዩ።", "የቐንየልና፡ ሰናይ መዓልቲ ይግበረልኩም።"]
LISTEN = [["Salaan, ku soo dhawoow wararka maanta.", "so"], ["Maanta cimiladu waa fiican tahay.", "so"],
          ["Carruurtu waxay ku ciyaarayaan dugsiga.", "so"], ["Mahadsanid, maalin wanaagsan.", "so"],
          ["Habari, karibu kwenye habari za leo.", "sw"], ["Leo hali ya hewa ni nzuri.", "sw"],
          ["Watoto wanacheza shuleni.", "sw"], ["Asante, uwe na siku njema.", "sw"]]
train = {"id": TR, "kind": "train", "data_key": "training/v3/multi/data.jsonl",
         "parts": [{"key": "training/v3/multi/base_rows.jsonl"},
                   {"key": "training/v3/somali/manifest.jsonl", "lang": "so", "optional": True},
                   {"key": "training/v3/swahili/manifest.jsonl", "lang": "sw", "optional": True}],
         "base": "training/v3/studio/model", "out": "training/v3/multi/model", "budget_min": 150, "card": "studio_same",
         "tests": TESTS, "listen": LISTEN, "repeat": {"news_reader": 5},
         "title": "🌍 Studio language model — learning Somali + Swahili (auto)", **free}
s3.put_object(Bucket=B, Key=f"{P}chain/{AFTER}.json", ContentType="application/json",
              Body=json.dumps({"after": AFTER, "fresh_gpu": True, "jobs": [sw_job, train]}, ensure_ascii=False).encode())
st = {}
try:
    st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{AFTER}/status.json")["Body"].read())
except Exception:
    print(f"   ⚠️ order {AFTER} not found — check the id")
print(f"2. ✓ Auto-start saved. Somali download right now: {st.get('status','?')} · {st.get('progress','')}% · {st.get('message','')}")
PY
echo
echo "✅ You can close this and leave. What happens by itself:"
echo "   Somali download finishes → GPU switches off (~15 min) → new GPU: Swahili download (~30 min) → training (~2.5 h)"
echo "   Total about 3.5-4 hours. Each step has its own order page:"
echo "   https://staging.hehulab.org/studio/video/?id=$SW"
echo "   https://staging.hehulab.org/studio/video/?id=$TR"
echo "   Or check later with: bash ~/job_check.sh $TR"
