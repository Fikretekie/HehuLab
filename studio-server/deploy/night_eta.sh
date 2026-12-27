#!/bin/bash
# ⏰ HehuLab — how far are the new women and the training? Only looks, changes nothing, costs nothing.   bash ~/night_eta.sh
export AWS_DEFAULT_REGION=us-east-1
python3 - <<'PY'
import boto3, json
from datetime import datetime, timedelta, timezone
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
def get(k):
    try:
        o = s3.get_object(Bucket=B, Key=k); return json.loads(o["Body"].read()), o["LastModified"]
    except Exception:
        return {}, None
now, found = datetime.now(timezone.utc), {}
for day in {f"{now - timedelta(days=d):%m%d}" for d in (0, 1)}:
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}jobs/{day}-", Delimiter="/"):
        for c in pg.get("CommonPrefixes", []):
            jid = c["Prefix"].rstrip("/").rsplit("/", 1)[-1]
            job, _ = get(c["Prefix"] + "job.json")
            if job.get("kind") in ("blendtry", "train") and job.get("created", "") > found.get(job["kind"], ({},))[0].get("created", ""):
                found[job["kind"]] = (job, jid)
for kind, name, usual, cmd in (("blendtry", "👩 The new women", 30, "bash ~/voice_night.sh women {}"), ("train", "🏋️ The training", 180, "bash ~/voice_learn.sh page {}")):
    if kind not in found:
        print(f"\n{name}: ❌ no order found"); continue
    job, jid = found[kind]
    st, at = get(f"{P}jobs/{jid}/status.json")
    start = datetime.fromisoformat(job["created"])
    print(f"\n{name}  (order {jid})")
    print(f"   {st.get('status', '?')} · {st.get('progress', 0)}% · {st.get('message', '')}")
    print(f"   started {int((now - start).total_seconds() / 60)} min ago" + (f" · last news {int((now - at).total_seconds() / 60)} min ago" if at else ""))
    if st.get("status") == "done":
        print("   ✅ READY. Run:  " + cmd.format(jid))
    elif st.get("status") == "failed":
        print("   ❌ It stopped. Send Claude these lines.")
    else:
        left = int(usual - (now - start).total_seconds() / 60)
        print(f"   ⏳ about {left} min left (a guess)" if left > 0 else "   ⏳ later than my guess. Send Claude these lines.")
PY
