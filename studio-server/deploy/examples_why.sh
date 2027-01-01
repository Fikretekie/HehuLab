#!/bin/bash
# 🌍 Jan 1: why did "Make it in Swahili / Somali" fail? Owner page → Examples. Only reads, changes nothing, costs nothing.
#   bash ~/examples_why.sh
export AWS_DEFAULT_REGION=us-east-1 B=${B:-hehulab-voices-data} P=${P:-studio/} FN=${FN:-hehulab-studio-api}
python3 - <<'PY'
import boto3, json, os, re, time
B, P, FN = os.environ["B"], os.environ["P"], os.environ["FN"]
s3 = boto3.client("s3")
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=P + k)["Body"].read())
    except Exception: return None
def there(k):
    try: s3.head_object(Bucket=B, Key=P + k); return True
    except Exception: return False
def keys(p): return [o["Key"][len(P):] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P + p) for o in pg.get("Contents", [])]
def film(j):
    job, st = get(f"jobs/{j}/job.json"), get(f"jobs/{j}/status.json") or {}
    if not job: return f"{j}: the order is GONE"
    ss = job.get("scenes") or []
    return (f"{j}: {job.get('kind')} / {job.get('style')} / {job.get('lang')} · {len(ss)} scenes · voice {job.get('voice')} · {st.get('status')} · scenes kept: {'yes' if there(f'jobs/{j}/segs/index.json') else 'NO'}"
            f" · ad maker: {'yes' if job.get('pro_ad') else 'no'} · empty scenes: {sum(not (x.get('text') or '').strip() for x in ss)}")
print("━━━ Copy everything from here for Claude ━━━")
print("1. What failed")
made = keys("samples_making/")
for k in made or []:
    x = get(k) or {}
    print("  ", k.split("/")[-1][:-5], "·", x.get("status"), "·", x.get("at", "")[:19], "·", x.get("error", ""))
    if x.get("job"):
        st = get(f"jobs/{x['job']}/status.json") or {}
        print("      film:", film(x["job"])); print("      message:", st.get("message"), "| owner_error:", st.get("owner_error"))
if not made: print("   nothing is written there")
print("2. The examples we translate from")
for k in sorted(keys("samples/")):
    if k.endswith(".json"):
        m = get(k) or {}
        print("  ", k.split("/")[-1][:-5], "·", m.get("title"), "·", film(m["job"]) if m.get("job") else "UPLOADED FILE (no story to translate)")
    elif not there(k.rsplit(".", 1)[0] + ".json"): print("  ", k.split("/")[-1], "· a file without notes (no story to translate)")
print("3. The voices that are open:", json.dumps({k: v.get("langs") if isinstance(v, dict) else v for k, v in (get("config/new_voices.json") or {}).items()}, ensure_ascii=False)[:600])
print("4. What the server wrote in the last 2 hours")
try:
    ev = boto3.client("logs").filter_log_events(logGroupName=f"/aws/lambda/{FN}", startTime=int((time.time() - 7200) * 1000), filterPattern='?ERROR ?Error ?error ?Qwen ?sample ?"timed out" ?Traceback', limit=300)["events"]
    for e in ev[-25:]: print("  ", time.strftime("%H:%M:%S", time.gmtime(e["timestamp"] / 1000)), re.sub(r"(sk-|Bearer )[\w-]+", "•••", e["message"].strip())[:260])
    if not ev: print("   no errors")
except Exception as e: print("   the server notes could not be read:", str(e)[:150])
print("━━━ until here ━━━")
PY
