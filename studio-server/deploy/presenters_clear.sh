#!/bin/bash
# 🎤 Clear presenter photos (Dec 15). The Studio still showed the old grainy photos of Dec 8 (versions 1/2).
# This switches every girl to the clean photos of Dec 14 (version 3). If those photos were never made,
# it asks the GPU to make them (about 60–90 min), then you run this again.
B=hehulab-voices-data
P=studio/
echo "━━━ 1/2 Which photos each girl has ━━━"
python3 - <<'PY'
import boto3, json
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
names = {"rodas": "Rodas", "bilen": "Lula", "tigre": "Amna", "kunama": "Nyra", "somali": "Hodan"}
def has(k):
    try: s3.head_object(Bucket=B, Key=k); return True
    except Exception: return False
try: cfg = json.loads(s3.get_object(Bucket=B, Key=P + "config/presenters.json")["Body"].read())
except Exception: cfg = {"presenters": []}
have = {x["id"]: x for x in cfg.get("presenters", [])}
missing = []
for pid, name in names.items():
    vers = [v for v in (1, 2, 3, 4) if has(f"{P}presenters/src/{pid}_{v}.jpg")]
    x = have.setdefault(pid, {"id": pid, "name": name, "active": True})
    old = x.get("version", 1)
    if 3 in vers:
        x["version"] = 3
        print(f"   ✅ {x.get('name', name)}: photos {vers} → now uses the clean photo 3 (was {old})")
    else:
        missing.append(pid)
        print(f"   ⏳ {x.get('name', name)}: photos {vers} — the clean photo is not made yet")
cfg["presenters"] = list(have.values())
s3.put_object(Bucket=B, Key=P + "config/presenters.json", Body=json.dumps(cfg, ensure_ascii=False).encode(), ContentType="application/json")
open("/tmp/presenters_missing", "w").write(" ".join(missing))
PY
MISSING=$(cat /tmp/presenters_missing)
echo
echo "━━━ 2/2 Making the missing clean photos ━━━"
if [ -z "$MISSING" ]; then
  echo "   ✓ nothing missing"
  echo
  echo "✅ Done. Refresh the Create page (Ctrl + F5). Want photo 4 instead? Owner page → 🎤 Presenters."
  exit 0
fi
python3 - "$MISSING" <<'PY'
import boto3, json, sys, secrets
from datetime import datetime, timezone
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
jid = datetime.now(timezone.utc).strftime("%m%d-%H%M%S") + "-" + secrets.token_hex(3)
put = lambda k, v: s3.put_object(Bucket=B, Key=k, Body=json.dumps(v).encode(), ContentType="application/json")
put(f"{P}jobs/{jid}/job.json", {"kind": "presenter_photos", "title": "🎤 Clean presenter photos", "names": sys.argv[1].split(),
    "id": jid, "created": datetime.now(timezone.utc).isoformat(), "owner": "admin", "email": "",
    "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}})
put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{jid}", Body=b"")
print("   ✓ queued:", sys.argv[1], f"({jid})")
PY
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ GPU asked to start"
echo
echo "⏳ In about 60–90 minutes run this same script again — it will switch them to the clean photos."
