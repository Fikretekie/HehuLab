#!/bin/bash
# 👩 HehuLab — Hana, Zuri, Ayana in every STYLE (Fik, Dec 21). Run ONCE after the deploy.
# Keeps each girl's approved SOUND and makes her news + lively cards from the journalist's news / lively clips
# (the clearest clip is picked automatically) + her story card. Also reads one line in English, Amharic,
# Swahili and Somali with each girl. At the end: a listening page. ~10–15 minutes.
# Run:  bash ~/style_cards.sh
set -e
B=hehulab-voices-data
P=studio/
SRC=1222-002350-315d3b
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "👩 Hana, Zuri, Ayana in every style (order $JID)"
echo "1. Checking the 3 approved voices..."
for c in jb_story1_mix jb_story1_girl2deep jb_story1_girl3thin; do
  aws s3 ls s3://$B/training/v2/cards2/cards/$c.pt >/dev/null && echo "   ✓ $c" || { echo "   STOP: $c is missing. Send Claude a screenshot."; exit 1; }
done
JID=$JID SRC=$SRC python3 - <<'PY'
import boto3, json, os
from datetime import datetime, timezone
B, P, JID, SRC = "hehulab-voices-data", "studio/", os.environ["JID"], os.environ["SRC"]
s3 = boto3.client("s3")
clip = lambda st: [f"{P}jobs/{SRC}/out/her_{st}_{n}.mp3" for n in (1, 2, 3, 4)]
job = {"id": JID, "kind": "stylecards", "owner": "admin", "email": "", "style": "voice", "title": "👩 Hana, Zuri, Ayana — styles",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0},
       "girls": {"hana": "jb_story1_mix", "zuri": "jb_story1_girl2deep", "ayana": "jb_story1_girl3thin"},
       "clips": {"news": clip("news"), "lively": clip("lively")},
       "lines": {"story": "ቅድሚ ብዙሕ ዓመታት፡ ኣብ ሓንቲ ንእሽቶ ዓዲ ኣብ ከበሳ ኤርትራ፡ ሓደ ለባም ሰብኣይ ይነብር ነበረ። ንሱ ንኹሉ ሰብ ብፍቕሪ ይሰምዖ ነበረ።",
                 "news": "ሎሚ ኣብ ኣስመራ ሓድሽ ቤት ትምህርቲ ተኸፊቱ። ብዙሓት ስድራቤታት ኣብቲ ስነ-ስርዓት ተሳቲፎም።",
                 "lively": "ሓድሽ ነገር መጺኡ! ሀሁላብ ስቱድዮ፡ ቪድዮኹም ብቋንቋኹም ብቐሊሉ ስርሑ!"},
       "langs": {"en": "Welcome to HehuLab. Today we tell you a beautiful story.",
                 "am": "እንኳን ወደ ሀሁላብ በደህና መጡ። ዛሬ አንድ ቆንጆ ታሪክ እንነግራችኋለን።",
                 "sw": "Karibu HehuLab. Leo tunawaletea hadithi nzuri.",
                 "so": "Ku soo dhowow HehuLab. Maanta waxaan idiin sheegaynaa sheeko qurux badan."}}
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
for s,v in r.get('styles',{}).items(): print(f\"   🎙️ {s}: picked {v['clip']} ({v['clear_pct']}% clear)\")
for x in r.get('tries',[]): print(f\"   {x['name']}: AI {x['clear_pct']}% clear\")"
  SITE=hehulab-kids-staging-807954077262
  mkdir -p /tmp/styles_$JID && cd /tmp/styles_$JID
  aws s3 cp s3://$B/${P}jobs/$JID/out/ . --recursive --exclude "*" --include "*.mp3" --only-show-errors
  python3 - <<'PY2'
import os
G = {"hana": "Hana (warm)", "zuri": "Zuri (deep)", "ayana": "Ayana (soft)"}
S = [("news", "📰 News"), ("story", "📖 Story · documentary · movie"), ("lively", "📢 Ad · 🎨 animation"),
     ("en", "🇬🇧 English"), ("am", "አማርኛ Amharic"), ("sw", "Kiswahili"), ("so", "Soomaali")]
rows = ""
for s, label in S:
    rows += f"<h2>{label}</h2>"
    for g, gn in G.items():
        f = f"{s}_{g}.mp3"
        if os.path.exists(f):
            rows += f'<div class="r"><b>👩 {gn}</b><audio controls preload="none" src="{f}"></audio></div>'
open("index.html", "w").write(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hana, Zuri, Ayana</title><style>body{{font-family:sans-serif;background:#0b1a33;color:#fff;max-width:720px;margin:30px auto;padding:0 16px}}
.r{{background:#13284d;border-radius:14px;padding:14px;margin:10px 0}}audio{{width:100%;margin-top:8px}}h2{{margin-top:28px}}</style>
<h1>👩 Hana, Zuri, Ayana — every style</h1><p>The kind of video picks the style by itself.</p>{rows}""")
PY2
  aws s3 cp . s3://$SITE/listen/$JID/ --recursive --exclude "*" --include "*.mp3" --content-type audio/mpeg --only-show-errors
  aws s3 cp index.html s3://$SITE/listen/$JID/index.html --content-type "text/html; charset=utf-8" --only-show-errors
  cd ~
  echo
  echo "🎧 Open this page and press ▶️:"
  echo "   https://staging.hehulab.org/listen/$JID/index.html"
  echo
  echo "✅ Done. Tell Claude what you think."
else
  echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"
fi
