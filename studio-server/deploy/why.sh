#!/bin/bash
# 🔎 HehuLab — why did an order fail? Only looks: no cost, no change.   bash ~/why.sh <order>
export AWS_DEFAULT_REGION=us-east-1 J=${1:?which order?}
python3 - <<'PY'
import boto3, json, os, re
B, P, J = "hehulab-voices-data", "studio/", os.environ["J"]
s3 = boto3.client("s3")
def text(k):
    try:
        return s3.get_object(Bucket=B, Key=k)["Body"].read().decode("utf8", "replace")
    except Exception as e:
        return ""
st = json.loads(text(f"{P}jobs/{J}/status.json") or "{}")
print("━━━ Lines for Claude (copy all) ━━━")
print("status:", st.get("status"), "·", (st.get("owner_error") or "no reason saved")[-900:])
logs = sorted(s3.list_objects_v2(Bucket=B, Prefix=f"{P}worker/logs/").get("Contents", []), key=lambda o: o["LastModified"], reverse=True)[:12]
hit = False
for o in logs:
    t = text(o["Key"])
    if J in t:
        ls = [re.sub(r"(AKIA|ASIA)\w+|sk-[\w-]+|hf_\w+|Bearer \S+", "•••", x)[:220] for x in t[t.index(J):].splitlines() if x.strip()]
        bad = [i for i, x in enumerate(ls) if "Traceback" in x or "Error" in x]
        a = max(0, bad[0] - 6) if bad else max(0, len(ls) - 30)
        print("log", o["Key"].rsplit("/", 1)[-1], o["LastModified"]); print("\n".join(ls[a:a + 40])); hit = True
        break
if not hit:
    print("no machine log with this order")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
PY
