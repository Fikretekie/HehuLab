#!/bin/bash
# 🏔️ HehuLab Studio — cheap Spot GPUs in Oregon. Oregon is first; Virginia is the back-up (and helps when a film has much 3D).
#   bash ~/oregon.sh          -> only looks: limit, price, machines, what is switched on (changes nothing)
#   bash ~/oregon.sh test     -> only the OWNER's own videos are made in Oregon (customers and prices: no change)
#   bash ~/oregon.sh on       -> EVERY film, also of customers, is made in Oregon first (🐢 No hurry films get the cheaper price)
#   bash ~/oregon.sh off      -> everything in Virginia again (a film that is being made in Oregon is finished there)
#   bash ~/oregon.sh log      -> the last lines of the Oregon machine
# Your account does not move: the website, the files and the keys stay in Virginia. Only the GPU is rented in Oregon.
set -e
B=hehulab-voices-data; P=studio/; W=us-west-2; MODE=${1:-check}
get() { aws s3 cp "s3://$B/$P$1" - 2>/dev/null || echo "{}"; }
if [ "$MODE" = "log" ]; then
  aws s3 cp s3://$B/${P}worker/log_oregon.txt - 2>/dev/null | tail -40 || echo "No Oregon machine has worked yet."
  exit 0
fi
case "$MODE" in check|test|on|off) ;; *) echo "Use: bash ~/oregon.sh   (or test, on, off, log)"; exit 1;; esac
echo "🏔️ Oregon"
echo "1. Your AWS limit for cheap GPUs"
Q=$(aws service-quotas get-service-quota --service-code ec2 --quota-code L-3819A6DF --region $W --query Quota.Value --output text 2>/dev/null || echo 0)
echo "   $Q vCPUs = $(python3 -c "print(int(float('$Q')//8))") machine(s) at the same time"
echo "2. The price now (g6e.2xlarge, \$ an hour; Virginia is 2.24)"
aws ec2 describe-spot-price-history --region $W --instance-types g6e.2xlarge --product-descriptions "Linux/UNIX" --start-time "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --query "SpotPriceHistory[].[AvailabilityZone,SpotPrice]" --output text | sort -k2 -n | sed 's/^/   /'
echo "3. A place for the machine"
N=$(aws ec2 describe-subnets --region $W --filters Name=default-for-az,Values=true --query "length(Subnets)" --output text)
echo "   $N data centers ready"
if [ "$MODE" = "test" ] || [ "$MODE" = "on" ]; then
  python3 -c "import sys; sys.exit(0 if float('$Q') >= 8 else 1)" || { echo "   STOP: the new limit is not active yet (AWS said: up to 30 minutes). Try again later. Nothing was changed."; exit 1; }
  [ "$N" -gt 0 ] || { echo "   STOP: Oregon has no default network in your account. Send Claude this line. Nothing was changed."; exit 1; }
  # AWS needs this permission once per account before the first Spot machine
  aws iam get-role --role-name AWSServiceRoleForEC2Spot >/dev/null 2>&1 || { aws iam create-service-linked-role --aws-service-name spot.amazonaws.com >/dev/null && echo "   ✓ Spot switched on for your account (once)"; }
fi
if [ "$MODE" != "check" ]; then
  echo "{\"mode\":\"$MODE\",\"at\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" | aws s3 cp - s3://$B/${P}config/oregon.json --content-type application/json --only-show-errors
  if [ "$MODE" != "off" ]; then  # an old "rest for 30 minutes" note does not count any more
    get worker/oregon.json | python3 -c "import json,sys; x=json.load(sys.stdin); x.pop('rest_until',None); x['error']=None; print(json.dumps(x))" > /tmp/oregon_note.json
    aws s3 cp /tmp/oregon_note.json s3://$B/${P}worker/oregon.json --content-type application/json --only-show-errors
  fi
fi
echo "4. Now"
get config/oregon.json | python3 -c "
import json,sys; m=json.load(sys.stdin).get('mode','off')
print('   switch:', {'off':'OFF — everything is made in Virginia','test':'TEST — only your own (owner) videos are made in Oregon','on':'ON — every film is made in Oregon first'}.get(m,m))"
get worker/oregon.json | python3 -c "
import json,sys; x=json.load(sys.stdin)
if x.get('error'): print('   last problem:', x['error'][:200])"
echo "   machines on in Oregon: $(aws ec2 describe-instances --region $W --filters Name=tag:Name,Values=hehu-studio-worker Name=instance-state-name,Values=pending,running --query "length(Reservations[].Instances[])" --output text)"
echo "   films waiting for Oregon: $(aws s3 ls s3://$B/${P}queue_oregon/ 2>/dev/null | wc -l)"
[ "$MODE" = "check" ] || echo "✅ Done (the server sees it within a minute)."
