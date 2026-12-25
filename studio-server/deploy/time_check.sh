#!/bin/bash
# ⏱️ Where did the time go? Steps of the LAST video machine, minute by minute. Read-only, starts nothing, costs nothing.
#   bash ~/time_check.sh
B=hehulab-voices-data; P=studio/; R=us-east-1
echo "━━━ 📀 Ready-made machine ━━━"
AMI=$(aws ssm get-parameter --region $R --name /hehulab/worker_ami --query Parameter.Value --output text 2>/dev/null)
if [ -z "$AMI" ] || [ "$AMI" = "None" ]; then echo "  ❌ not made yet: every new machine installs everything again"
else echo "  $AMI · $(aws ec2 describe-images --region $R --image-ids "$AMI" --query 'Images[0].[State,Name,CreationDate]' --output text 2>&1 | tail -1 | cut -c1-120)"; fi
echo "━━━ 🖥️ GPU limit (vCPUs, 8 = one machine) ━━━"
echo "  $(aws service-quotas get-service-quota --region $R --service-code ec2 --quota-code L-DB2E81BA --query Quota.Value --output text 2>&1 | tail -1 | cut -c1-120)"
echo "━━━ ⚡ Bigger GPU (g7e.2xlarge, 96 GB): offered in ━━━"
echo "  $(aws ec2 describe-instance-type-offerings --region $R --location-type availability-zone --filters Name=instance-type,Values=g7e.2xlarge --query 'InstanceTypeOfferings[].Location' --output text 2>&1 | tail -1 | cut -c1-160)"
echo "━━━ ⏱️ Steps of the last video machine ━━━"
aws s3 cp "s3://$B/${P}worker/log.txt" - 2>/dev/null | python3 -c '
import re, sys
rows = []
for ln in sys.stdin.read().replace("\r", "\n").splitlines():
    m = re.match(r"\s*(\d\d):(\d\d):(\d\d)\s+(?:\[[^\]]*min\]\s*)?(.*)", ln)
    if m:
        rows.append([int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), m[4]])
if not rows:
    print("  ⚠️ no log found"); sys.exit()
day = 0
for i in range(1, len(rows)):          # past midnight
    if rows[i][0] + day < rows[i - 1][0] - 3600:
        day += 86400
    rows[i][0] += day
fold = lambda s: re.sub(r"\d+", "#", s)[:46]   # "scene 12 of 96" = the same step as "scene 13 of 96"
steps = []
for t, s in rows:
    if steps and fold(steps[-1][1]) == fold(s):
        steps[-1][2] += 1
        continue
    steps.append([t, s, 1])
t0, end = rows[0][0], rows[-1][0]
print("  minute | took  | step")
for i, (t, s, n) in enumerate(steps):
    took = (steps[i + 1][0] if i + 1 < len(steps) else end) - t
    if took >= 20 or i == 0:
        more = f"  (x{n})" if n > 1 else ""
        big = "  <<< long" if took >= 240 else ""
        print(f"  {(t - t0) / 60:6.1f} | {took / 60:5.1f} | {s[:88]}{more}{big}")
print(f"  whole time in this log: {(end - t0) / 60:.0f} minutes")
'
echo "━━━ 🎬 The newest order: files it saved, by time (UTC) ━━━"
JID=$(aws s3 ls "s3://$B/${P}jobs/" | awk '{print $2}' | tr -d / | sort | tail -1)
echo "  order $JID"
aws s3 ls "s3://$B/${P}jobs/$JID/" --recursive | python3 -c '
import re, sys
from datetime import datetime
rows = sorted((" ".join(x[:2]), x[3].split("/jobs/", 1)[-1].split("/", 1)[-1]) for x in (l.split(None, 3) for l in sys.stdin) if len(x) == 4)
kinds = {}
for at, name in rows:
    k = re.sub(r"[0-9]+", "#", name)
    k = "segs/ (finished scenes)" if k.startswith("segs/") and "index" not in k else k
    a = kinds.setdefault(k, [at, at, 0]); a[1] = at; a[2] += 1
T = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
for k, (a, b, n) in sorted(kinds.items(), key=lambda x: x[1][0])[:40]:
    print(f"  {a[11:]} -> {b[11:]}  {(T(b) - T(a)).seconds / 60:5.1f} min  x{n:<4}{k[:60]}")
'
echo; echo "✅ Done — nothing was changed. Copy everything from 📀 to here."
