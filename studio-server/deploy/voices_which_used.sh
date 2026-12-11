#!/bin/bash
# 🔍 Which of the 1000 new Tigrinya lines are already in Voices (any person)?  Read-only.
# Usage:  bash ~/voices_which_used.sh <commit>
C="${1:-main}"
curl -sL "https://raw.githubusercontent.com/Fikretekie/HehuLab/$C/studio-server/data/Tigrinya_1000.txt" -o /tmp/ti1000.txt
python3 - <<'PY'
import boto3, re
norm = lambda s: re.sub(r"\s+", " ", str(s)).strip()
lines = [l.split("|")[0].strip() for l in open("/tmp/ti1000.txt", encoding="utf-8") if l.strip()]
t = boto3.resource("dynamodb").Table("hehulab-voices")
have, kw = {}, {}
while True:
    r = t.scan(ProjectionExpression="tigrinyaText, #t, displayName", ExpressionAttributeNames={"#t": "text"}, **kw)
    for it in r["Items"]:
        for f in ("tigrinyaText", "text"):
            if it.get(f): have[norm(it[f])] = it.get("displayName", "?")
    if "LastEvaluatedKey" not in r: break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
used = [i + 1 for i, l in enumerate(lines) if norm(l) in have]
who = {}
for i in used: who[have[norm(lines[i - 1])]] = who.get(have[norm(lines[i - 1])], 0) + 1
print(f"Already in Voices: {len(used)} of {len(lines)} lines  ·  by person: {who}")
runs, s = [], None
for i in used:
    if s is None or i != p + 1:
        if s: runs.append(f"{s}-{p}" if s != p else str(s))
        s = i
    p = i
if s: runs.append(f"{s}-{p}" if s != p else str(s))
print("Line numbers already used:", ", ".join(runs) or "none")
print("✅ Check done — nothing was changed. Copy this and send it to Claude.")
PY
