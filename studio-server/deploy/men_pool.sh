#!/bin/bash
# 👨 Dec 23 try 5: the VoicePrivacy pseudo-speaker — a clean pool of men (LibriTTS-R, CC BY 4.0), the ones FARTHEST from
# Fik/Tesfit, averaged. Rule for a man: under 65–70% like Fik (two different men usually score 60–70%).
# 👨 Dec 23 try 3 (Fik: "all sound like me"): the sound comes from 5 STRANGERS (CMU ARCTIC, free to use); Fik + Tesfit
# are loaded only so the test can show how much the new man sounds like them (rule: under 75%).
# 👨 HehuLab — a new man mixed from 4 real men (Fik, Dec 23: Hana-made-deeper sounded "static"). Before:
# 👩 HehuLab — TWO MORE new women (Fik, Dec 21: "Mix 1 is good — make two more girls, different pitch, ~30 years old,
# completely separate from the family voices"). Same journalist narration (story clip 1) + the 3-girl mix fingerprint;
# each new woman takes her sound from a different girl's clip moved to a lower pitch, and only 20% of the journalist.
# 2 test files + cards jb_story1_girl2 / jb_story1_girl3; at the end a listening page link (Mix 1 included). ~10 minutes.
# Try 2 (Fik: girl 3 still sounded like Adiam): the sound clip is made of short pieces of ALL girls + a formant shift.
# Run:  bash ~/new_girls.sh
set -e
B=hehulab-voices-data
P=studio/
SRC=1222-002350-315d3b
SHARE=0.2
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "👨 A man who doesn't exist (VoicePrivacy method: the men farthest from Fik, averaged) (order $JID)"
echo "1. Collecting the Tigrinya men's recordings (Fik, Tesfit)..."
JID=$JID SRC=$SRC SHARE=$SHARE python3 - <<'PY'
import boto3, json, os, random
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, JID, SRC = "hehulab-voices-data", "studio/", os.environ["JID"], os.environ["SRC"]
s3 = boto3.client("s3")
random.seed(3)
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
WANT = {"Fik": "fik", "Tesfit": "tesfit", "Ruth": "ruth", "Adiam": "adiam", "Aki": "aki"}  # girls only for the Hana calibration  # 👨 Dec 23 (Fik): only the Tigrinya men — Mo and Alazar speak another dialect  # 👨 Dec 23: the men (any language — the
# SOUND of a voice works across languages; the storytelling rhythm still comes from the journalist)
found = {n: [] for n in WANT}
kw = {"FilterExpression": Attr("audioKey").exists()}
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        who = str(it.get("displayName", "")).lower()
        if it.get("status") not in ("approved", "auto_approved"):
            continue
        for n, w in WANT.items():
            if (who == w or who.startswith(w + " ") or (w in ("ruth", "adiam", "aki") and who.startswith(w))) and (w not in ("ruth", "adiam", "aki") or it.get("lang") == "ti"):
                found[n].append(it["audioKey"])
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
girls = []
for n, keys in found.items():
    random.shuffle(keys)
    print(f"   👨 {n}: {len(keys)} recordings")
    if len(keys) >= 3:
        girls.append({"name": n, "keys": keys[:40]})
if not girls:
    raise SystemExit("   STOP: no men's recordings found. Send Claude a screenshot.")
job = {"id": JID, "kind": "blendtry", "owner": "admin", "email": "", "style": "voice", "title": "👨 New man from 4 men",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0},
       "style_keys": {"story1": f"{P}jobs/{SRC}/out/her_story_1.mp3", "story2": f"{P}jobs/{SRC}/out/her_story_2.mp3"},
       "girls": girls, "her_share": float(os.environ["SHARE"]), "card_prefix": "jb_", "only_styles": ["story1"],
       "pool": {"repo": "mythicinfinity/libritts_r", "splits": ["dev.clean", "test.clean"]},
       "calibrate": {"Hana (approved)": "studio/jobs/1222-005151-b1bc6b/out/blend_story1_mix.mp3",
                     "Zuri (approved)": "studio/jobs/1222-021805-e3b61c/out/blend_story1_girl2deep.mp3",
                     "Ayana (approved)": "studio/jobs/1222-021805-e3b61c/out/blend_story1_girl3thin.mp3"},
       "variants": [{"tag": "manp", "pseudo": {"avoid": ["Fik", "Tesfit"], "far": 16, "take": 8, "seed": 1}},
                    {"tag": "manq", "pseudo": {"avoid": ["Fik", "Tesfit"], "far": 16, "take": 8, "seed": 2}},
                    {"tag": "manr", "pseudo": {"avoid": ["Fik", "Tesfit"], "far": 6, "take": 6, "seed": 3}}],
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
print(f\"\n🎙️ Narration = 100% the journalist · sound = mixed from the men (no woman)\")
for x in r.get('calib',[]):
    lk = x.get('like') or {}
    print(f\"   📏 {x['name']}: sounds like \" + ', '.join(f'{k} {v}%' for k, v in lk.items() if k in ('Ruth','Adiam','Aki')))
for x in r.get('tries',[]):
    lk = x.get('like') or {}
    top = max(lk.values()) if lk else 0
    flag = '✅ a new person' if top and top < 68 else ('⚠️ still sounds like ' + max(lk, key=lk.get) if lk else '')
    print(f\"   {x['name']}: AI {x['clear_pct']}% clear · sounds like: \" + ', '.join(f'{k} {v}%' for k, v in lk.items()) + f'  {flag}')"
  echo
  SITE=hehulab-kids-staging-807954077262
  mkdir -p /tmp/girls_$JID && cd /tmp/girls_$JID
  aws s3 cp s3://$B/${P}jobs/$JID/out/ . --recursive --exclude "*" --include "*.mp3" --only-show-errors
  python3 - "$JID" <<'PY2'
import os, sys
files = sorted(f for f in os.listdir(".") if f.endswith(".mp3"))
name = {"blend_story1_manp.mp3": "👨 Man P — a man who doesn't exist (8 of the 16 men least like Fik)",
        "blend_story1_manq.mp3": "👨 Man Q — another one (a different 8)", "blend_story1_manr.mp3": "👨 Man R — the 6 men LEAST like Fik"}
rows = "\n".join(f'<div class="r"><b>{name.get(f, f)}</b><audio controls preload="none" src="{f}"></audio></div>' for f in files)
open("index.html", "w").write(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HehuLab new voices</title><style>body{{font-family:sans-serif;background:#0b1a33;color:#fff;max-width:720px;margin:30px auto;padding:0 16px}}
.r{{background:#13284d;border-radius:14px;padding:14px;margin:10px 0}}audio{{width:100%;margin-top:8px}}</style>
<h1>👨 HehuLab — a new man from strangers</h1><p>Storyteller style from the journalist, sound = a pseudo-speaker from a clean pool of men (LibriTTS-R) (no voice stretching).</p>{rows}""")
PY2
  aws s3 cp . s3://$SITE/listen/$JID/ --recursive --exclude "*" --include "*.mp3" --content-type audio/mpeg --only-show-errors
  aws s3 cp index.html s3://$SITE/listen/$JID/index.html --content-type "text/html; charset=utf-8" --only-show-errors
  cd ~
  echo
  echo "🎧 Open this page and press ▶️ (Man P, Q, R):"
  echo "   https://staging.hehulab.org/listen/$JID/index.html"
  echo
  echo "✅ Done. Tell Claude which man is clearest."
else
  echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"
fi
