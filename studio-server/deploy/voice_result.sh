#!/bin/bash
# 🎧 HehuLab — the result of the LATEST voice test (Dec 23: when CloudShell stops in the middle of a test).
# Finds the newest voice-test order, shows its status, how clear each voice is and how much it sounds like each real
# person (🚫 rule: under 75% for everyone = a new person), and makes the listening page. Reads only.
# Run:  bash ~/voice_result.sh            (or: bash ~/voice_result.sh <order number>)
B=hehulab-voices-data
JOB=$1
if [ -z "$JOB" ]; then
  JOB=$(python3 - <<'PY'
import boto3, json
s3 = boto3.client("s3")
B, P = "hehulab-voices-data", "studio/jobs/"
ids = sorted({o["Key"].split("/")[2] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P, Delimiter="/")
              for o in [{"Key": c["Prefix"]} for c in pg.get("CommonPrefixes", [])]}, reverse=True)[:40]
for i in ids:
    try:
        j = json.loads(s3.get_object(Bucket=B, Key=f"{P}{i}/job.json")["Body"].read())
    except Exception:
        continue
    if j.get("kind") in ("blendtry", "stylecards", "styleclips"):
        print(i); break
PY
)
fi
[ -z "$JOB" ] && { echo "No voice test found. Send Claude a screenshot."; exit 1; }
echo "🎧 Voice test $JOB"
aws s3 cp s3://$B/studio/jobs/$JOB/status.json - 2>/dev/null | python3 -c "
import json,sys
s=json.load(sys.stdin); print('   status:', s.get('status'), '·', s.get('message',''))
r=s.get('report') or {}
for x in r.get('tries',[]):
    lk = x.get('like') or {}
    top = max(lk.values()) if lk else 0
    flag = '✅ a new person' if top and top < 75 else ('⚠️ still sounds like ' + max(lk, key=lk.get) if lk else '')
    print(f\"   {x['name']}: AI {x.get('clear_pct')}% clear · sounds like: \" + ', '.join(f'{k} {v}%' for k, v in lk.items()) + f'  {flag}')
"
curl -sL https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server/deploy/listen_page.sh -o ~/listen_page.sh && bash ~/listen_page.sh $JOB
