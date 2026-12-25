#!/bin/bash
# 🎨 Dec 25: what did Seedream really cost, how much credit is left, and who drew the pictures of today's film?
# Checks only: it draws nothing, changes nothing and costs nothing.
R=us-east-1; export B=${B:-hehulab-voices-data}
KEY=$(aws ssm get-parameter --region $R --name /hehulab/openrouter_key --with-decryption --query Parameter.Value --output text 2>/dev/null)
[ -n "$KEY" ] || { echo "❌ No Seedream (OpenRouter) key found"; exit 1; }
T=$(mktemp -d)
echo "1/2 Asking OpenRouter for the real bill..."
curl -s -m 30 https://openrouter.ai/api/v1/key -H "Authorization: Bearer $KEY" -o $T/key.json
curl -s -m 30 https://openrouter.ai/api/v1/credits -H "Authorization: Bearer $KEY" -o $T/cr.json
export T; python3 - <<'PY'
import json, os
def rd(f):
    try: return json.load(open(os.environ["T"] + "/" + f)).get("data") or {}
    except Exception: return {}
k, c = rd("key.json"), rd("cr.json")
m = lambda v: f"${float(v):.2f}" if isinstance(v, (int, float)) else "OpenRouter did not say"
print("   💵 spent today (since 7 PM yesterday, Eastern):", m(k.get("usage_daily")))
print("   💵 spent this week:", m(k.get("usage_weekly")), "· since the start:", m(k.get("usage")))
if isinstance(c.get("total_credits"), (int, float)):
    left = c["total_credits"] - (c.get("total_usage") or 0)
    print("   💰 credit left:", m(left), "⚠️ low: add some before the next long film" if left < 4 else "✅ enough")
else:
    print("   💰 credit left: look at https://openrouter.ai/settings/credits")
PY
echo "2/2 Who drew the pictures of your newest films? (looks at each picture, about 20 seconds)"
python3 - <<'PY'
import boto3, collections, datetime as dt, os, re
from concurrent.futures import ThreadPoolExecutor
s3, B = boto3.client("s3", region_name="us-east-1"), os.environ["B"]
sets = collections.defaultdict(list)
now = dt.datetime.now(dt.timezone.utc)
for day in (now - dt.timedelta(days=1), now):
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"studio/uploads/prev-{day:%m%d}-"):
        for o in pg.get("Contents", []):
            x = re.match(r"studio/uploads/prev-(\d{4}-\d{6}-\w{6})-", o["Key"])
            if x: sets[x[1]].append(o["Key"])
if not sets: print("   no pictures drawn since yesterday")
who = lambda k: "Seedream" if s3.get_object(Bucket=B, Key=k, Range="bytes=0-2")["Body"].read() == b"\xff\xd8\xff" else "OpenAI"
for pid in sorted(sets)[-3:]:
    with ThreadPoolExecutor(16) as ex: n = collections.Counter(ex.map(who, sets[pid]))
    print(f"   🎨 film {pid}: {len(sets[pid])} pictures · Seedream {n['Seedream']} (about ${n['Seedream'] * .035:.2f}) · OpenAI {n['OpenAI']} (about ${n['OpenAI'] * .15:.2f})")
PY
echo "✅ Done. Nothing was changed."
