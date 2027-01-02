#!/bin/bash
# 🔎 HehuLab — why did an order fail? Only looks: no cost, no change.   bash ~/why.sh <order>
export AWS_DEFAULT_REGION=us-east-1 J=${1:?which order?}
python3 - <<'PY'
import boto3, json, os, re
B, P, J = "hehulab-voices-data", "studio/", os.environ["J"]
s3 = boto3.client("s3")
hide = lambda x: re.sub(r"(AKIA|ASIA)\w+|sk-[\w-]+|hf_\w{10,}|Bearer \S+|X-Amz-\S+", "•••", str(x))
def text(k):
    try:
        return s3.get_object(Bucket=B, Key=k)["Body"].read().decode("utf8", "replace")
    except Exception:
        return ""
# harmless warnings hide the real reason: left out
noise = re.compile(r"FutureWarning|DeprecationWarning|UserWarning|amp\.autocast|^\s*warnings\.warn|^\s*$")
def clean(t): return [hide(x)[:260] for x in str(t).splitlines() if not noise.search(x)]
st = json.loads(text(f"{P}jobs/{J}/status.json") or "{}")
print("━━━ Lines for Claude (copy all) ━━━")
print("status:", st.get("status"), "· made in", st.get("made_in") or "virginia", "· seconds", st.get("took_seconds"))
print("reason:", "\n   ".join(clean(st.get("owner_error") or "no reason saved")) or "only harmless warnings")
for w in st.get("warnings") or []: print("warning:", hide(w)[:260].replace("\n", " "))
print("── machines (size · memory of the machine)")
for r in ("us-east-1", "us-west-2"):
    try:
        for x in boto3.client("ec2", region_name=r).describe_instances(Filters=[{"Name": "tag:Name", "Values": ["hehu-studio-worker*", "hehu*"]}])["Reservations"]:
            for i in x["Instances"]:
                print("  ", r, i["InstanceType"], {"g6e.xlarge": "32 GB", "g6e.2xlarge": "64 GB"}.get(i["InstanceType"], ""), i["State"]["Name"], i.get("PrivateDnsName") or i["InstanceId"], i["LaunchTime"].strftime("%b %d %H:%M"))
    except Exception as e:
        print("  ", r, "could not be read:", str(e)[:120])
logs = sorted((o for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}worker/logs/") for o in p.get("Contents", [])), key=lambda o: o["LastModified"], reverse=True)[:20]
hit = False
for o in logs:
    t = text(o["Key"])
    if J in t:
        ls = clean(t[t.rindex("\n", 0, t.index(J)) + 1 if "\n" in t[:t.index(J)] else 0:])
        print("── log", o["Key"].rsplit("/", 1)[-1], o["LastModified"].strftime("%b %d %H:%M"))
        print("\n".join(ls if len(ls) <= 70 else ls[:12] + ["   …"] + ls[-58:])); hit = True
        break
if not hit:
    print("no machine log with this order")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
PY
