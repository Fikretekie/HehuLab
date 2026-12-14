#!/bin/bash
# 🎤📺 HehuLab — one batch (Dec 14, 2026): new clean presenter photos + presenter cut out like TV + 4K for every video.
# Does: 1) bash ~/go.sh  2) queues: new photos of Rodas, Lula, Amna, Nyra, Hodan (versions 3 + 4)
#       3) a short TEST news video in 4K with Rodas (new photo) cut out in the corner
# Run tonight/now:   bash ~/presenters_4k.sh          (you can close it; the GPU keeps working, ~60-90 min)
# Check later:       bash ~/presenters_4k.sh check
B=hehulab-voices-data
P=studio/
LIST=${P}tests/presenters_4k.json
if [ "$1" = "check" ]; then
  aws s3 cp s3://$B/$LIST - 2>/dev/null | python3 -c "
import json, sys, subprocess
for t in json.load(sys.stdin):
    st = json.loads(subprocess.run(['aws','s3','cp','s3://$B/${P}jobs/'+t['id']+'/status.json','-'], capture_output=True, text=True).stdout or '{}')
    s = st.get('status', '?')
    print({'done':'✅','failed':'❌'}.get(s,'⏳'), t['name'] + ':', s, '·', st.get('message','')[:160])
    print('     https://staging.hehulab.org/studio/video/?id=' + t['id'])
" || echo "⚠️ nothing queued yet — run: bash ~/presenters_4k.sh"
  exit 0
fi
set -e
echo "━━━ 1/2 Updating the server + website (go.sh) ━━━"
bash ~/go.sh
echo; echo "━━━ 2/2 Queuing the work ━━━"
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
queue("🎤 New presenter photos (versions 3 + 4)", {"kind": "presenter_photos", "title": "🎤 New presenter photos",
      "names": ["rodas", "bilen", "tigre", "kunama", "somali"]})
base = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/1212-182531-2458c6/job.json")["Body"].read())
scenes = [sc for sc in base.get("scenes", []) if not sc.get("card")][:3]
job = {"kind": "video", "style": "news", "voice": base.get("voice", "studio_same"), "logo": base.get("logo"),
       "scenes": scenes, "subtitles": True, "lang": "ti", "speed": 1.0, "quality": "4k", "delivery": "standard",
       "title": "📺 Test: 4K news with Rodas cut out",
       "presenter": {"id": "rodas", "name": "Rodas", "mode": "corner", "photo": f"{P}presenters/src/rodas_3.jpg"}}
queue("📺 4K news test, Rodas cut out in the corner", job)
put(f"{P}tests/presenters_4k.json", tests)
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo
echo "✅ Queued. You can close this. In about 60-90 minutes run:  bash ~/presenters_4k.sh check"
echo "   Then: Owner page → 🎤 Presenters → pick version 3 or 4 for each girl (the cleaner new photos)."
