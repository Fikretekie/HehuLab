#!/bin/bash
# 🎨 Picture check (Dec 18): where the newest picture sets are — how many done / drawing / failed / not started,
# and the last picture errors from the server. Reads only; changes nothing. Prints on screen.
B=hehulab-voices-data
P=studio
python3 - <<'PY'
import boto3, json, datetime
s3 = boto3.client("s3"); B = "hehulab-voices-data"; P = "studio/previews/"
pages = s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P, Delimiter="/")
ids = sorted((c["Prefix"][len(P):].rstrip("/") for pg in pages for c in pg.get("CommonPrefixes", [])), reverse=True)
ids = [i for i in ids if i[:1].isdigit()][:3]
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
for pid in ids:
    try:
        st = json.loads(s3.get_object(Bucket=B, Key=f"{P}{pid}/state.json")["Body"].read())
    except Exception:
        continue
    plan = st.get("plan") or {}
    want = [f"char_{i}" for i in range(len(plan.get("characters", [])))] + [f"pic_{i}" for i, sc in enumerate(plan.get("scenes", [])) if sc.get("draw")]
    items = {}
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}{pid}/items/"):
        for o in pg.get("Contents", []):
            items[o["Key"].rsplit("/", 1)[-1][:-5]] = json.loads(s3.get_object(Bucket=B, Key=o["Key"])["Body"].read())
    count = {}
    for w in want:
        s = items.get(w, {}).get("status", "not started")
        count[s] = count.get(s, 0) + 1
    print(f"\n🎨 {pid} · {st.get('story', {}).get('title', '')} · stage {st.get('stage')} · style {st.get('style')}")
    print("   " + " · ".join(f"{k}: {v}" for k, v in sorted(count.items())))
    old = [(k, v.get("started", "")[11:19]) for k, v in items.items() if v.get("status") == "drawing"][:8]
    if old: print("   still drawing (started at, UTC):", old)
    errs = [(k, v.get("error", "")[:120]) for k, v in items.items() if v.get("status") == "failed"][:5]
    for k, e in errs: print(f"   ❌ {k}: {e}")
PY
echo
echo "🧾 Last picture errors on the server (15 minutes):"
aws logs filter-log-events --log-group-name /aws/lambda/hehulab-studio-api --start-time $(( ($(date +%s) - 900) * 1000 )) \
  --filter-pattern '?ERROR ?Task ?timed' --query 'events[-8:].message' --output text 2>/dev/null | cut -c1-220 || echo "   (none)"
