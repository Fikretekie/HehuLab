#!/bin/bash
# 👨 HehuLab — who recorded Tigrinya in the Voices app (to find MEN for a new invented man's voice). Reads only.
# Run:  bash ~/speakers_list.sh
echo "👥 Tigrinya speakers in the Voices app (name · recordings) — tell Claude which ones are MEN"
python3 - <<'PY'
import boto3
from collections import Counter
from boto3.dynamodb.conditions import Attr
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
kw = {"FilterExpression": Attr("audioKey").exists() & Attr("lang").eq("ti")}
n = Counter()
while True:
    r = t.scan(**kw)
    for it in r.get("Items", []):
        if str(it.get("status", "")) in ("approved", "auto_approved"):
            n[str(it.get("displayName") or "(no name)").strip()] += 1
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
for i, (who, c) in enumerate(n.most_common(40), 1):
    print(f"  {i:2}. {who:<28} {c:>5} recordings")
print(f"\n  {len(n)} speakers in total.")
PY
echo "✅ Done — nothing was changed. Copy the list to Claude and mark the men."
