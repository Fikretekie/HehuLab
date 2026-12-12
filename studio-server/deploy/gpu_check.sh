#!/bin/bash
# 🔍 Why does the Studio GPU not start? Read-only: shows the machines, the last start error and the GPU quota.
B=hehulab-voices-data
echo "━━━ GPU machines (tag hehu-studio-worker) ━━━"
aws ec2 describe-instances --filters "Name=tag:Name,Values=hehu-studio-worker" \
  --query "Reservations[].Instances[].[InstanceId,InstanceType,State.Name,LaunchTime,StateReason.Message]" --output table | tail -n +1 | head -30
echo; echo "━━━ Last start attempt (studio/worker/started.json) ━━━"
aws s3 cp "s3://$B/studio/worker/started.json" - 2>/dev/null; echo
echo; echo "━━━ Studio server errors about the GPU (last 2 hours) ━━━"
aws logs filter-log-events --log-group-name /aws/lambda/hehulab-studio-api --start-time $(( ($(date +%s) - 7200) * 1000 )) \
  --filter-pattern '?"could not start" ?InsufficientInstanceCapacity ?VcpuLimitExceeded ?Unsupported ?"not authorized"' \
  --query "events[-8:].message" --output text 2>/dev/null | cut -c1-400
echo; echo "━━━ GPU quota (G and VT instances, vCPUs) ━━━"
aws service-quotas get-service-quota --service-code ec2 --quota-code L-DB2E81BA --query "Quota.Value" --output text 2>/dev/null
echo; echo "✅ Check done — nothing was changed. Copy everything above and send it to Claude."
