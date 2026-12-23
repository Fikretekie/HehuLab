#!/bin/bash
# 👨 HehuLab — who recorded in the Voices app, counted by status and language (Dec 23: Fik recorded 1000+ but the first
# list showed 150 — it counted only APPROVED Tigrinya recordings). Reads only.
# Run:  bash ~/speakers_list.sh
echo "👥 Recordings in the Voices app — every status, every language"
python3 - <<'PY'
import boto3
from collections import Counter, defaultdict
from boto3.dynamodb.conditions import Attr
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
kw = {"FilterExpression": Attr("audioKey").exists()}
by = defaultdict(Counter)
while True:
    r = t.scan(**kw)
    for it in r.get("Items", []):
        who = str(it.get("displayName") or it.get("email") or it.get("userId") or "(no name)").strip()
        st = str(it.get("status") or "none")
        lang = str(it.get("lang") or "?")
        by[who][f"{lang}:{'ok' if st in ('approved', 'auto_approved') else st}"] += 1
        by[who]["total"] += 1
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
for who, c in sorted(by.items(), key=lambda x: -x[1]["total"])[:30]:
    parts = ", ".join(f"{k} {v}" for k, v in sorted(c.items()) if k != "total")
    print(f"  {who:<28} {c['total']:>5} in all  ·  {parts}")
print("\n  (ti:ok = approved Tigrinya · ti:pending = waiting for approval · other words = other statuses)")
PY
echo "✅ Done — nothing was changed. Copy the list to Claude."
