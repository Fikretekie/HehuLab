#!/bin/bash
# ✨ HehuLab — the Dec 15 update in one go: English · AI writes the script · AI draws missing pictures ·
#    two pages (hehulab.org/education + /studio, front door at /) · "Made with AI" label · tests.
# BEFORE: save the Anthropic key once:  bash ~/writer_key.sh   (needed only for "✍️ Write it")
# Run:    bash ~/ai_update.sh          (deploy + queue tests; you can close it after "Queued")
# Later:  bash ~/ai_update.sh check
B=hehulab-voices-data
P=studio/
LIST=${P}tests/ai_update.json
if [ "$1" = "check" ]; then
  aws s3 cp s3://$B/$LIST - 2>/dev/null | python3 -c "
import json, sys, subprocess
for t in json.load(sys.stdin):
    st = json.loads(subprocess.run(['aws','s3','cp','s3://$B/${P}jobs/'+t['id']+'/status.json','-'], capture_output=True, text=True).stdout or '{}')
    s = st.get('status', '?')
    print({'done':'✅','failed':'❌'}.get(s,'⏳'), t['name'] + ':', s, '·', st.get('message','')[:170])
    print('     https://staging.hehulab.org/studio/video/?id=' + t['id'])
" || echo "⚠️ nothing queued yet — run: bash ~/ai_update.sh"
  exit 0
fi
set -e
echo "━━━ 1/3 Updating the server + website (go.sh) ━━━"
bash ~/go.sh
echo; echo "━━━ 2/3 Is the AI writer key saved? ━━━"
if aws ssm get-parameter --name /hehulab/anthropic_key >/dev/null 2>&1; then echo "   ✅ yes"; else
  echo "   ⚠️ not yet — '✍️ Write it' answers 'busy' until you run: bash ~/writer_key.sh  (everything else works)"; fi
echo; echo "━━━ 3/3 Queuing the tests ━━━"
python3 - <<'PY'
import boto3, json, time, secrets
from datetime import datetime, timezone
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v, ensure_ascii=False).encode(), ContentType="application/json")
free = {"owner": "admin", "email": "", "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
tests = []
def queue(name, job):
    time.sleep(1.1)
    jid = datetime.now(timezone.utc).strftime("%m%d-%H%M%S") + "-" + secrets.token_hex(3)
    put(f"{P}jobs/{jid}/job.json", {**job, "id": jid, "created": datetime.now(timezone.utc).isoformat(), **free})
    put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
    s3.put_object(Bucket=B, Key=f"{P}queue/{jid}", Body=b"")
    tests.append({"id": jid, "name": name})
    print(f"   ✓ {name}  ({jid})")
HAB = "East African Habesha (Eritrean) "
queue("🧪 AI faces test (10 pictures)", {"kind": "draw_test", "title": "🧪 Habesha faces test", "prompts": [
    HAB + "grandmother in a white zuria with a colorful tilet border, roasting coffee beans at home, warm light",
    HAB + "young woman with braided hair in a white netela, smiling at the market in Asmara",
    HAB + "farmer man with a wooden plough and two oxen in green highland fields at sunrise",
    HAB + "father and his little son walking on a palm-lined avenue in Asmara, evening",
    HAB + "three school children in uniforms laughing in a school yard",
    HAB + "elderly man with a white gabi shawl and a wooden stick, sitting under a big tree",
    HAB + "young man news presenter in a dark suit in a modern TV studio",
    HAB + "mother and daughter in matching white dresses at a church holiday, candles",
    HAB + "boy herding goats on a rocky hill, the Red Sea far away",
    HAB + "family sharing injera from one big mesob basket, smiling, cozy room"]})
queue("🇬🇧 English voice test", {"kind": "voice", "voice": "studio_same", "style": "news", "lang": "en",
    "title": "🇬🇧 English voice test",
    "text": "Hello, and welcome to today's news. The weather in Asmara is sunny and warm. Children are playing at school. Thank you, and have a good day."})
draws = ["a clever little goat standing on a green hill at sunrise", "a hyena hiding behind a big rock, sneaky but funny",
         "the little goat talking bravely to the hyena", "the goat running home to her happy family in a small village"]
texts = ["ሓንቲ ጥበበኛ ጤል ኣብ ጎቦ ነበረት።", "ሓደ መዓልቲ ዝብኢ ተሓቢኡ ይጽበያ ነበረ።", "ጤል ግን ብጥበብ ተዛሪባቶ።", "ብደሓን ናብ ስድራኣ ተመልሰት።"]
queue("🎨 Cartoon with AI-drawn pictures (no photos)", {"kind": "video", "style": "anim", "anim_type": "story",
    "voice": "studio_same", "lang": "ti", "subtitles": True, "speed": 1.0, "quality": "hd",
    "title": "🎨 ጥበበኛ ጤል (AI-drawn test)",
    "scenes": [{"text": t, "draw": d, "motion": True, "seconds": 5, "prompt": ""} for t, d in zip(texts, draws)]})
put(f"{P}tests/ai_update.json", tests)
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo
echo "✅ Queued. You can close this. In about 45-60 minutes:  bash ~/ai_update.sh check"
echo "   Now try the new pages:  https://staging.hehulab.org/   ·   /education/   ·   /studio/create/?kind=movie (✍️ Write it)"
