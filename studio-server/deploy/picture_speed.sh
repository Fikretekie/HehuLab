#!/bin/bash
# 🔍 Dec 21: WHY did the storyboard pictures take so long? Reads only. Looks at the newest picture set:
# when each picture was started and finished, which failed, and what the server log says (Seedream slow / timeouts).
R=us-east-1
python3 - <<'PY'
import boto3, json, datetime
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3", region_name="us-east-1")
sets = {}
for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P + "previews/", Delimiter="/"):
    for c in pg.get("CommonPrefixes", []):
        sets[c["Prefix"]] = 1
newest = sorted(sets)[-1]
pid = newest.rstrip("/").split("/")[-1]
st = json.loads(s3.get_object(Bucket=B, Key=newest + "state.json")["Body"].read())
made = s3.head_object(Bucket=B, Key=newest + "state.json")["LastModified"]
print(f"━━━ Picture set {pid} · style {st.get('style')} · {len(st['plan']['scenes'])} scenes · approved {st.get('approved')}")
claims = {o["Key"].split("/")[-1]: o["LastModified"] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=newest + "claims/") for o in pg.get("Contents", [])}
items = {}
for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=newest + "items/"):
    for o in pg.get("Contents", []):
        it = json.loads(s3.get_object(Bucket=B, Key=o["Key"])["Body"].read())
        items[o["Key"].split("/")[-1][:-5]] = (it, o["LastModified"])
first = min(claims.values()) if claims else made
print(f"   plan ready → first picture started: {round((first - made).total_seconds())} s after the set was made")
rows = []
for name in sorted(set(list(items) + [c.split('-')[0] for c in claims]), key=lambda x: (x[:4], int(''.join(ch for ch in x if ch.isdigit()) or 0))):
    c = min([t for k, t in claims.items() if k.split("-")[0] == name] or [None], key=lambda t: t or first)
    it, done = items.get(name, ({}, None))
    took = round((done - c).total_seconds()) if done and c else None
    rows.append((name, it.get("status", "waiting"), took, (it.get("error") or "")[:90], c))
for name, status, took, err, c in rows:
    mark = "✅" if status == "done" else "❌" if status == "failed" else "⏳"
    print(f"   {mark} {name:8} {status:8} {('%4d s' % took) if took is not None else '   — '} {err}")
done = [r for r in rows if r[2] is not None and r[1] == "done"]
if done:
    print(f"\n   ⏱️ drawing time per picture: fastest {min(r[2] for r in done)} s · slowest {max(r[2] for r in done)} s · average {round(sum(r[2] for r in done)/len(done))} s")
print(f"   ✅ {sum(r[1]=='done' for r in rows)} done · ❌ {sum(r[1]=='failed' for r in rows)} failed · ⏳ {sum(r[1] not in ('done','failed') for r in rows)} still waiting")
PY
echo; echo "━━━ Server log, last 3 hours: Seedream problems, OpenAI back-ups, timeouts ━━━"
aws logs filter-log-events --region $R --log-group-name /aws/lambda/hehulab-studio-api \
  --start-time $(( ($(date +%s) - 10800) * 1000 )) \
  --filter-pattern '?"Seedream failed" ?"Task timed out" ?"ERROR preview" ?"check "' \
  --query 'events[].message' --output text 2>&1 | tr '\t' '\n' | cut -c1-220 | sort | uniq -c | sort -rn | head -15
echo; echo "✅ Check done — nothing was changed. Send Claude a screenshot of everything."
