#!/bin/bash
# ⚡ More GPUs (Dec 17). Asks AWS to let the account run up to 4 GPU machines at the same time
# (for the coming 🚀 Fast = 2 GPUs and ⚡ Fastest = 4 GPUs). It is only PERMISSION: it costs nothing.
# A GPU still starts only when an order needs it and turns off when idle.
# Our GPU machine is g6e.2xlarge = 8 vCPUs, so 4 machines = 32 vCPUs of "Running On-Demand G and VT instances".
R=us-east-1
CODE=L-DB2E81BA   # AWS's code for "Running On-Demand G and VT instances"
WANT=32
echo "━━━ 1/3 Your limit now ━━━"
NOW=$(aws service-quotas get-service-quota --region $R --service-code ec2 --quota-code $CODE \
  --query "Quota.Value" --output text 2>&1)
echo "   GPU limit now: $NOW vCPUs  (= $(python3 -c "print(int(float('$NOW'))//8)" 2>/dev/null || echo '?') GPU machine(s))"
echo
echo "━━━ 2/3 Requests already open ━━━"
aws service-quotas list-requested-service-quota-change-history-by-quota --region $R --service-code ec2 --quota-code $CODE \
  --query "RequestedQuotas[].[Created,DesiredValue,Status]" --output table 2>&1 | tail -n +1
echo
echo "━━━ 3/3 Asking AWS for $WANT vCPUs (4 GPU machines) ━━━"
if python3 -c "import sys; sys.exit(0 if float('$NOW') >= $WANT else 1)" 2>/dev/null; then
  echo "✅ You already have $NOW — nothing to ask."
  exit 0
fi
aws service-quotas request-service-quota-increase --region $R --service-code ec2 --quota-code $CODE \
  --desired-value $WANT --query "RequestedQuota.[Id,Status,DesiredValue]" --output table 2>&1
echo
echo "✅ Sent. AWS usually answers by email in 1–3 days (Support case in the AWS console)."
echo "   If it says a request is already PENDING, just wait for that one."
echo "   Run this script again any time to see the status."
