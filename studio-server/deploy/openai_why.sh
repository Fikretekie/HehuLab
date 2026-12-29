#!/bin/bash
# 💰 Dec 28 (Fik: OpenAI $13.94 in a day): why does the Studio use OpenAI? Read-only: starts nothing, changes nothing, costs nothing.
#   bash ~/openai_why.sh [order] [hours]
export BUCKET=${BUCKET:-hehulab-voices-data} AWS_REGION=us-east-1
python3 - "${1:-1229-030930-0ad54b}" "${2:-24}" <<'PY'
import json, os, re, sys, time
from collections import Counter
import boto3
B, P, jid, hours = os.environ["BUCKET"], "studio/", sys.argv[1], float(sys.argv[2])
s3, logs = boto3.client("s3", region_name="us-east-1"), boto3.client("logs", region_name="us-east-1")
def get(key):
    try:
        return json.loads(s3.get_object(Bucket=B, Key=key)["Body"].read())
    except Exception:
        return {}
print("1) Switch: the Studio asks first:", get(P + "config/text_ai.json").get("ai") or "qwen (never switched)",
      "| painter:", get(P + "config/painter.json").get("painter") or "lite")
print(f"2) Reading the Studio's log of the last {hours:g} hours, please wait...", flush=True)
seen, n = Counter(), Counter()
WHAT = (("OpenAI draws", "PICTURE drawn by OpenAI"), ("OpenAI does this job", "TEXT job done by OpenAI"),
        ("OpenAI starts too", "SMALL TEXT, OpenAI helped"), ("OpenAI found", "GRAPHICS read again by OpenAI"))
try:
    for page in logs.get_paginator("filter_log_events").paginate(
            logGroupName="/aws/lambda/hehulab-studio-api", startTime=int((time.time() - hours * 3600) * 1000),
            filterPattern=" ".join(f'?"{a}"' for a, _ in WHAT)):
        for e in page["events"]:
            m = e["message"]
            what = next((b for a, b in WHAT if a in m), None)
            if what:
                n[what] += 1
                why = re.sub(r"^.*?(failed|Qwen:|graphics:)", "", m.strip(), flags=re.S)
                seen[(what, re.sub(r"[0-9a-f-]{16,}|\d+", "#", why)[:150])] += 1
        print(".", end="", flush=True)
except Exception as e:
    print("\n   could not read the log:", str(e)[:200])
print()
for what, k in n.most_common():
    print(f"   {k:4d} x {what}")
    for (w, why), c in seen.most_common():
        if w == what and c >= max(1, k // 20):
            print(f"          {c:4d} x {why}")
if not n:
    print("   nothing: no job fell back to OpenAI")
j, bills = get(f"{P}jobs/{jid}/job.json"), []
for pid in j.get("pv_ids") or []:
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}previews/{pid}/spent/"):
        bills += [int(o["Key"].rsplit("/", 1)[-1].split("-")[0]) / 1e6 for o in page.get("Contents", [])]
oai = [v for v in bills if abs(v - .15) < 1e-6]
sd = [v for v in bills if abs(v - .018) < 1e-6 or abs(v - .035) < 1e-6]
print(f"3) This film {jid}: pictures + text cost us ${sum(bills):.2f} so far" if bills else f"3) Film {jid}: no bills noted")
if bills:
    print(f"   Seedream pictures: {len(sd)} = ${sum(sd):.2f} | OpenAI pictures: {len(oai)} = about ${sum(oai):.2f} | "
          f"text and other: {len(bills) - len(sd) - len(oai)} = ${sum(bills) - sum(sd) - sum(oai):.2f}")
print("✅ Done. Copy everything above into the chat.")
PY
