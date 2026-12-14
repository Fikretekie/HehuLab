#!/bin/bash
# 🌙 HehuLab — the overnight run (Dec 13, 2026). One script for everything built tonight:
#   🎨 Animation · 🖼️ 4 thumbnails per video · 🎼 AI music (jazz, country, slow rock…) · 🎚️ voice speed + pauses
#   🌍 Amharic / Somali / Swahili in the Studio · 🌐 Education screens in the child's language
# Run tonight:        bash ~/overnight.sh          (deploys + queues the tests, shows progress ~30 min; you can close it)
# Check tomorrow:     bash ~/overnight.sh check    (status of every test + the order pages to open)
B=hehulab-voices-data
P=studio/
LIST=${P}tests/overnight.json

if [ "$1" = "check" ]; then
  echo "🌙 Overnight tests — results"
  aws s3 cp s3://$B/$LIST - 2>/dev/null | python3 -c "
import json, sys, subprocess
tests = json.load(sys.stdin)
for t in tests:
    try:
        st = json.loads(subprocess.run(['aws','s3','cp','s3://$B/${P}jobs/'+t['id']+'/status.json','-'], capture_output=True, text=True).stdout)
    except Exception:
        st = {}
    s = st.get('status', '?')
    icon = {'done': '✅', 'failed': '❌', 'running': '⏳', 'queued': '⏳'}.get(s, '❔')
    outs = ', '.join(o.rsplit('/', 1)[-1] for o in st.get('outputs', []))
    print(f\"{icon} {t['name']}: {s} · {st.get('message', '')[:120]}\")
    if outs: print(f'     made: {outs}')
    print(f\"     https://staging.hehulab.org/studio/video/?id={t['id']}\")
" || echo "   ⚠️ no test list yet — run: bash ~/overnight.sh"
  exit 0
fi

set -e
echo "━━━ 1/3 Updating the server + website (go.sh) ━━━"
bash ~/go.sh
echo
echo "━━━ 2/3 Using the new 4-language voice model ━━━"
curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/531db72/studio-server/deploy/model_switch.sh -o ~/model_switch.sh
bash ~/model_switch.sh
echo
echo "━━━ 3/3 Queuing the tests ━━━"
python3 - <<'PY'
import boto3, json, os, time, secrets
from datetime import datetime, timezone
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
now = lambda: datetime.now(timezone.utc).isoformat()
def new_id():
    time.sleep(1.1)
    return datetime.now(timezone.utc).strftime("%m%d-%H%M%S") + "-" + secrets.token_hex(3)
def put(k, v):
    s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
free = {"owner": "admin", "email": "", "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
tests = []
def queue(name, job):
    jid = new_id()
    job = {**job, "id": jid, "created": now(), **free}
    put(f"{P}jobs/{jid}/job.json", job)
    put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
    s3.put_object(Bucket=B, Key=f"{P}queue/{jid}", Body=b"")
    tests.append({"id": jid, "name": name})
    print(f"   ✓ {name}  ({jid})")

TI = ("ሰላም፡ እንቋዕ ናብ ዕለታዊ ዜና ብደሓን መጻእኩም። ሎሚ ኣብ ኣስመራ፣ ኣብ ምጽዋዕን ኣብ ከረንን ጽቡቕ ኣየር ክህሉ እዩ። "
      "ሓረስቶት ኣብ ቆላን ደጋን፣ ጽቡቕ ምህርቲ ይጽበዩ ኣለዉ። ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ። የቐንየልና፡ ሰናይ መዓልቲ ይግበረልኩም።")
# 🎧 commas: which way sounds best? (1 pieces · 2 whole sentence · 3 whole + pause hint) — all at the new faster pace
for mode, n in (("split", "1 comma pieces"), ("whole", "2 whole sentence"), ("hint", "3 whole + pause hint")):
    queue(f"🎧 Tigrinya voice {n}", {"kind": "voice", "text": TI, "voice": "studio_same", "style": "news", "lang": "ti",
                                    "comma_mode": mode, "title": f"🎧 Voice try {n}"})
# 🌍 the new languages
for lang, name, text in (
    ("am", "Amharic", "ሰላም፣ እንኳን ወደ ዛሬው ዜና በደህና መጡ። ዛሬ በአዲስ አበባ ጥሩ የአየር ሁኔታ ይኖራል። ልጆች በትምህርት ቤት ይጫወታሉ። መልካም ቀን ይሁንላችሁ።"),
    ("so", "Somali", "Salaan, ku soo dhawoow wararka maanta. Maanta cimiladu waa fiican tahay, carruurtuna waxay ku ciyaarayaan dugsiga. Mahadsanid, maalin wanaagsan."),
    ("sw", "Swahili", "Habari, karibu kwenye habari za leo. Leo hali ya hewa ni nzuri, na watoto wanacheza shuleni. Asante, uwe na siku njema.")):
    queue(f"🌍 {name} voice", {"kind": "voice", "text": text, "voice": "studio_same", "style": "news", "lang": lang,
                               "title": f"🌍 {name} voice test"})
# 🎨 an Animation with 🎼 AI music + 🖼️ thumbnails, from the pictures of the goat & girl story (Dec 12)
base = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/1212-182531-2458c6/job.json")["Body"].read())
scenes = [{**sc, "motion": bool(sc.get("image") or sc.get("prompt"))} for sc in base.get("scenes", [])]
n = len(scenes)
for genre, idea in (("kids", "playful little goat and a kind girl, happy morning"), ("jazz", "warm and gentle evening")):
    song = {"id": "ai", "key": "@ai", "title": f"AI music · {genre}"}
    job = {k: v for k, v in base.items() if k not in ("id", "created", "owner", "email", "quote", "presenter")}
    job.update({"kind": "video", "style": "anim", "anim_type": "story", "scenes": scenes, "speed": 1.0, "lang": "ti",
                "title": f"🎨 ሰናይትን ኣድጋን — cartoon ({genre} music)",
                "music": {"ai": {"genre": genre, "idea": idea}, "intro": song if (job.get("intro") or job.get("outro")) else None,
                          "sections": [{"from": 0, "to": n - 1, "mood": "", **song}], "volume": "low"}})
    queue(f"🎨 Animation + 🎼 AI {genre} music + 🖼️ 4 thumbnails", job)
put(f"{P}tests/overnight.json", tests)
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo
echo "⏳ Progress for about 30 minutes (you can close this any time — the GPU keeps working):"
LAST=""
for i in $(seq 1 90); do
  LINE=$(bash ~/overnight.sh check 2>/dev/null | grep -E "^(✅|❌|⏳|❔)" | cut -c1-2 | tr -d '\n')
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST="$LINE"
  case "$LINE" in *⏳*|*❔*) ;; *) break;; esac
  sleep 20
done
echo
bash ~/overnight.sh check
echo
echo "🌙 Tomorrow: bash ~/overnight.sh check   (then open each link). Also look at Education → Start, pick Swahili."
