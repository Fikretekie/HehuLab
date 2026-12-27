#!/bin/bash
# 👩 HehuLab — the new women, 2nd way (Dec 26, all 9 of the first way were a little like Aki). Every woman = only 2 STRANGERS (not an average of 4), chosen from a much
# bigger library, farthest from Aki, Adiam, Ruth and the journalist, nobody used twice; half of them take the rhythm from Liban, not from the journalist.
# 3 ordinary strangers go through the same machine as the ruler (measured only, never shown). About 20 to 25 minutes, about $1 of GPU. No film changes, the training is not touched.
#   bash ~/women_again.sh                -> starts it
#   bash ~/women_again.sh page <order>   -> the result again (starts nothing)
set -o pipefail
export B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 FIRST=1227-030504-14ec4f TRAIN=1227-030505-021544
CODE=${CODE:-studio-v1}; W=${2:-}
if [ "${1:-start}" = "start" ]; then
  echo "1. Putting the new voice maker on our server (only this one file)..."
  curl -fsSL "https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server/worker/blend_try.py" -o /tmp/blend_try.py && grep -q "def far_pairs" /tmp/blend_try.py || { echo "   STOP: GitHub gave the old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  aws s3 cp /tmp/blend_try.py s3://$B/${P}worker/blend_try.py --only-show-errors && echo "   ✓ done" || { echo "   STOP: the file could not be saved. Nothing was started."; exit 1; }
  W=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "2. The order for 12 new women ($W)..."
  W=$W python3 - <<'PY' || exit 1
import boto3, json, os
from datetime import datetime, timezone
B, P, W, FIRST = (os.environ[k] for k in ("B", "P", "W", "FIRST"))
s3 = boto3.client("s3")
job = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{FIRST}/job.json")["Body"].read())
MAN = f"{P}jobs/1223-163623-eef48a/out/blend_story1_manp.mp3"
s3.head_object(Bucket=B, Key=MAN)
women, n = [], 9
for lo, hi in ((160, 190), (190, 210), (210, 270)):
    for k in range(4):
        n += 1
        women.append({"tag": f"woman{n}", "pair": [lo, hi], **({"rhythm": MAN} if k % 2 else {})})
job.update(id=W, title="👩 New women, 2 strangers each", created=datetime.now(timezone.utc).isoformat(), variants=women + [{"tag": f"stranger{i + 1}", "control": q} for i, q in enumerate((0.15, 0.5, 0.85))],
           pool={"repo": "mythicinfinity/libritts_r", "splits": ["dev.clean", "test.clean", "train.clean.100"], "sex": "women", "tidy": True})
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{W}/job.json", job)
put(f"{P}jobs/{W}/status.json", {"id": W, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{W}", Body=b"")
print("   ✓ saved")
PY
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' /tmp/watch.json >/dev/null && echo "   ✓ the GPU machine is asked (a few minutes to start)"
  echo "3. Live progress. If this window closes:  bash ~/women_again.sh page $W"
fi
[ -n "$W" ] || { echo "Which order? For example: bash ~/women_again.sh page 1227-..."; exit 1; }
say() { aws s3 cp s3://$B/${P}jobs/$1/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null; }
echo "   🏋️ The training: $(say $TRAIN)"
LAST=""; LINE=""
for i in $(seq 1 240); do
  LINE=$(say $W)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(TZ=America/New_York date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep ${NAP:-20}
done
[[ "$LINE" == done* ]] || { echo "   Not ready. Send Claude the lines above."; exit 1; }
W=$W python3 - <<'PY'
import boto3, json, os, statistics
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/status.json")["Body"].read())
r = st.get("report") or {}
top = lambda x: max((x.get("like") or {"?": 100}).values())
short = lambda x: x["name"].replace("story1_", "") + " " + ",".join(f"{n[:2]}{v}" for n, v in (x.get("like") or {}).items()) + f" c{x.get('clear_pct', '')}"
rulers = [top(x) for x in r.get("controls") or []]
limit = max([r.get("stranger") or 75] + ([statistics.median(rulers)] if rulers else []))  # a real total stranger, measured both ways
good = sorted((x for x in r.get("tries") or [] if top(x) <= limit), key=top)[:8]
print("\n━━━ Lines for Claude (only copy them) ━━━")
print("limit", limit, "stranger", r.get("stranger"))
for x in (r.get("controls") or []) + (r.get("tries") or []):
    print(short(x))
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
if not good:
    raise SystemExit("\n❌ No woman passed. Send Claude the lines above.")
have, rows = {k.rsplit("/", 1)[-1]: k for k in st.get("outputs") or []}, ""
for x in good:
    f = f"blend_{x['name']}.mp3"
    if f in have:
        s3.copy_object(CopySource={"Bucket": B, "Key": have[f]}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
        rows += f'<div class="r"><b>👩 {x["name"].replace("story1_", "").replace("woman", "Woman ")}</b><audio controls preload="none" src="{f}"></audio></div>'
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab new women</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}audio{{width:100%;margin-top:8px}}b{{font-size:21px}}</style>
<h1>👩 {len(good)} new women</h1><p>Each one is made from 2 strangers. Keep the ones you like. If you hear Aki, Adiam, Ruth or the journalist in one of them, she goes.</p>{rows}"""
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n👂 {len(good)} new women passed. Listen:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
