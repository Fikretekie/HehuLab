#!/bin/bash
# 🌍 Jan 1: which finished Studio films can be used as an example and translated? Only reads, changes nothing, costs nothing.
#   bash ~/examples_find.sh
export AWS_DEFAULT_REGION=us-east-1 B=${B:-hehulab-voices-data} P=${P:-studio/}
python3 - <<'PY'
import boto3, json, os
from concurrent.futures import ThreadPoolExecutor
B, P = os.environ["B"], os.environ["P"]
s3 = boto3.client("s3")
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=P + k)["Body"].read())
    except Exception: return {}
ids = [c["Prefix"].rstrip("/").rsplit("/", 1)[-1] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P + "jobs/", Delimiter="/") for c in pg.get("CommonPrefixes", [])]
print(f"Looking at {len(ids)} orders…", flush=True)
def look(j):
    job = get(f"jobs/{j}/job.json")
    if job.get("kind") != "video" or job.get("pro_ad"): return None
    if get(f"jobs/{j}/status.json").get("status") != "done" or not get(f"jobs/{j}/segs/index.json"): return None
    sc = job.get("scenes") or []
    return job.get("style"), j, job.get("lang"), len(sc), sum(float(x.get("seconds") or 5) for x in sc), (job.get("title") or (sc[0].get("text") if sc else "") or "(no title)")[:60]
with ThreadPoolExecutor(16) as ex: good = [x for x in ex.map(look, ids) if x]
print("━━━ Copy everything from here for Claude ━━━")
for kind, name in (("anim", "ANIMATION"), ("docu", "DOCUMENTARY"), ("movie", "SHORT MOVIE"), ("news", "NEWS"), ("series", "SERIES")):
    l = sorted((x for x in good if x[0] == kind), key=lambda x: (x[1][:4] < "0601", x[1]), reverse=True)
    print(f"{name}: {len(l)} films that can be translated")
    for _, j, lang, n, sec, title in l[:8]: print(f"   {j} · {lang} · {n} scenes, about {round(sec)} s · {title}")
print("━━━ until here ━━━")
PY
