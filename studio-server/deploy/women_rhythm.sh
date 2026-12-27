#!/bin/bash
# 🎵 HehuLab — the womanly voices with the speed and rhythm of the reading Fik liked most (Dec 27: "18 is good, but not as good as the earlier one, the mixed one; that one is
# better in speed and rhythm" = Woman 13). Only 13's WAY of reading is used, none of her sound. The old voice cards stay; nothing in your films changes. About $1 of GPU.
#   bash ~/women_rhythm.sh                -> starts it
#   bash ~/women_rhythm.sh page <order>   -> the result again (starts nothing)
#   LIMIT=86 bash ~/women_rhythm.sh page <order>   -> also the ones that did not pass, marked ⚠️
set -o pipefail
export LIMIT=${LIMIT:-79} B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 FIRST=1227-030504-14ec4f OLD=1227-032412-675228
CODE=${CODE:-studio-v1}; W=${2:-}
if [ "${1:-start}" = "start" ]; then
  echo "1. Putting the new voice maker on our server (only this one file)..."
  curl -fsSL "https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server/worker/blend_try.py" -o /tmp/blend_try.py && grep -q 'o.get("tempo")' /tmp/blend_try.py || { echo "   STOP: GitHub gave the old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  aws s3 cp /tmp/blend_try.py s3://$B/${P}worker/blend_try.py --only-show-errors && echo "   ✓ done" || { echo "   STOP: the file could not be saved. Nothing was started."; exit 1; }
  W=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "2. The order for 5 women with the rhythm you liked ($W)..."
  W=$W python3 - <<'PY' || exit 1
import boto3, json, os
from datetime import datetime, timezone
B, P, W, FIRST = (os.environ[k] for k in ("B", "P", "W", "FIRST"))
s3 = boto3.client("s3")
job = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{FIRST}/job.json")["Body"].read())
for k in ("variants", "pool", "calibrate"):
    job.pop(k, None)
BRAIN = "training/v4/1227-030505-021544/model"
s3.head_object(Bucket=B, Key=f"{BRAIN}/t3_hehu.pt")
T = {"card": "jb_story1_woman13_own", "clip": f"{P}jobs/1227-121354-19dc9f/out/own_woman13.mp3"}
s3.head_object(Bucket=B, Key=f"training/v2/cards2/cards/{T['card']}.pt")
voices = [{"tag": f"woman{n}_{k}", "card": f"jb_story1_woman{n}_{k}", "clip": T["clip"], "tempo": T, "save_as": f"jb_story1_woman{n}_{k}r"} for n in (18, 17, 14, 20, 11) for k in "ab"]
for v in voices:
    s3.head_object(Bucket=B, Key=f"training/v2/cards2/cards/{v['card']}.pt")
    s3.head_object(Bucket=B, Key=v["clip"])
job.update(id=W, title="🎵 Women, the rhythm of 13", created=datetime.now(timezone.utc).isoformat(), own_melody=voices, brain_path=BRAIN, takes=3,
           line2="እቲ ሳልሳይ እቲ ዝኸፍአ እዩ። ክሳብ ሕጂ ግና፡ ክልቲኡ ሰራዊት ብቐጥታ ከም ዝተዋግአ ዘርኢ ጸብጻብ ኣይረኸብናን።")
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{W}/job.json", job)
put(f"{P}jobs/{W}/status.json", {"id": W, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{W}", Body=b"")
print("   ✓ saved")
PY
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' /tmp/wake.json >/dev/null && echo "   ✓ the GPU machine: $(cat /tmp/wake.json)"
  echo "3. Live progress. If this window closes:  bash ~/women_rhythm.sh page $W"
fi
[ -n "$W" ] || { echo "Which order? For example: bash ~/women_rhythm.sh page 1227-..."; exit 1; }
LAST=""; LINE=""
for i in $(seq 1 240); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(TZ=America/New_York date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep ${NAP:-20}
done
[[ "$LINE" == done* ]] || { echo "   Not ready. Send Claude the lines above."; exit 1; }
W=$W python3 - <<'PY'
import boto3, json, os
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/status.json")["Body"].read())
tries = (st.get("report") or {}).get("tries") or []
print("\n━━━ Lines for Claude (only copy them) ━━━")
for x in tries:
    print(x["name"] + " " + ",".join(f"{n[:2]}{v}" for n, v in x["like"].items()) + f" c{x['clear_pct']} hz{x.get('hz')} s{x.get('sec')}/{x.get('want')}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
have, box = {k.rsplit("/", 1)[-1]: k for k in st.get("outputs") or []}, {"w": "", "m": ""}
for x in tries:
    f, woman = f"own_{x['name']}.mp3", x["name"].startswith("woman")
    if f not in have or (woman and max(x["like"].values()) > int(os.environ.get("LIMIT") or 79)):  # (79 = as close as real strangers come, measured last night)
        continue
    s3.copy_object(CopySource={"Bucket": B, "Key": have[f]}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
    box["w" if woman else "m"] += f'<div class="r"><b>{"👩" if woman else "👨"} {x["name"].replace("woman", "Woman ").replace("_a", " · a little brighter").replace("_b", " · brighter")}{" ✅" if max(x["like"].values()) <= 79 else " ⚠️ not passed: listen for Aki and Ruth"}</b><audio controls preload="none" src="{f}"></audio></div>'
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab: the rhythm you liked</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}audio{{width:100%;margin-top:8px}}b{{font-size:21px}}</style>
<h1>🎵 The women with the rhythm of Woman 13</h1><p>Each woman twice. Is the speed and the rhythm right now? Does she still sound like a real woman?</p>{box["w"] or "<p>No woman passed this time.</p>"}"""
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n👂 {box['w'].count('<audio')} readings. Listen:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
