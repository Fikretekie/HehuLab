#!/bin/bash
# 📀 HehuLab Studio — make the READY-MADE GPU machine (Dec 19, Fik approved).
#   bash ~/ami_build.sh
# 1) starts one GPU machine (name hehu-ami-builder) that installs every program + AI model once (about 30–50 min)
# 2) saves it as our machine image (AMI) and puts its ID in SSM /hehulab/worker_ami
# 3) switches the builder off. From then on every video machine starts ready in about 2 minutes.
# Costs: the builder ~$2–3 once; the saved image ~80 GB ≈ $4/month (pay as you go). Run it again only when a
# program changes (e.g. a new AI video version). The old image is kept once (to go back), older ones are deleted.
set -e
B=hehulab-voices-data; P=studio/; R=us-east-1
say() { echo "$(date +%H:%M:%S) $*"; }
say "📀 Step 1/5 · finding Amazon's GPU base image..."
BASE=$(aws ec2 describe-images --region $R --owners amazon \
  --filters "Name=name,Values=Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*" "Name=state,Values=available" \
  --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text)
say "   base image: $BASE"
aws s3 rm s3://$B/${P}worker/ami_ready.txt --only-show-errors 2>/dev/null || true
UD=$(printf '#!/bin/bash\nexec > /var/log/hehu-studio.log 2>&1\nshutdown -h +240\naws s3 cp s3://%s/%sworker/boot.sh /opt/boot.sh --only-show-errors\nbash /opt/boot.sh %s %s prepare\n' $B $P $B $P | base64 -w0)
say "📀 Step 2/5 · starting the builder machine (g6e.2xlarge)..."
IID=$(aws ec2 run-instances --region $R --image-id $BASE --instance-type g6e.2xlarge \
  --iam-instance-profile Name=hehu-gpu-profile --instance-initiated-shutdown-behavior stop \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=250,VolumeType=gp3,Throughput=500,Iops=6000,DeleteOnTermination=true}' \
  --user-data "$UD" --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=hehu-ami-builder}]' \
  --query 'Instances[0].InstanceId' --output text)
say "   builder: $IID — installing everything (about 30–50 minutes). Live log below, every minute:"
# 🛑 Dec 20: Ctrl+C (or a closed CloudShell tab) switches the builder OFF too — it never keeps running by itself
trap 'echo; say "🛑 stopped — switching the builder machine off ($IID)"; aws ec2 terminate-instances --instance-ids $IID >/dev/null; exit 1' INT TERM HUP
START=$(date +%s)
until aws s3 ls s3://$B/${P}worker/ami_ready.txt >/dev/null 2>&1; do
  sleep 60
  M=$(( ($(date +%s) - START) / 60 ))
  LAST=$(aws s3 cp s3://$B/${P}worker/ami_log.txt - 2>/dev/null | grep -E "📀|✅|⚠️|📦" | tail -2 | cut -c1-140)
  say "   [$M min] ${LAST//$'\n'/ | }"
  if [ $M -gt 150 ]; then say "⚠️ taking too long — stopping. Send Claude a screenshot."; aws ec2 terminate-instances --instance-ids $IID >/dev/null; exit 1; fi
done
say "📋 What was installed:"
aws s3 cp s3://$B/${P}worker/ami_prepare.json - | python3 -c "
import json,sys; r=json.load(sys.stdin)
for k,v in r['parts'].items(): print('   ', '✅' if v.get('ok') else '⚠️', k, v.get('min','') and f\"({v['min']} min)\", v.get('error','')[:120])
print('    LTX version:', r.get('ltx_version','?'))"
if aws s3 cp s3://$B/${P}worker/ami_prepare.json - | grep -q '"ok": false'; then
  say "⚠️ Something did not install (above). The image is still made — videos install the missing part themselves."
fi
say "📀 Step 3/5 · switching the builder off to save it..."
aws ec2 stop-instances --instance-ids $IID >/dev/null
aws ec2 wait instance-stopped --instance-ids $IID
NAME="hehu-worker-$(date +%Y%m%d-%H%M)"
AMI=$(aws ec2 create-image --instance-id $IID --name "$NAME" --description "HehuLab Studio ready-made GPU machine" \
  --query ImageId --output text)
say "📀 Step 4/5 · saving the image $AMI (about 10–25 minutes)..."
until [ "$(aws ec2 describe-images --image-ids $AMI --query 'Images[0].State' --output text)" = "available" ]; do
  sleep 45; say "   still saving... ($(aws ec2 describe-images --image-ids $AMI --query 'Images[0].State' --output text))"
done
OLD=$(aws ssm get-parameter --name /hehulab/worker_ami --query Parameter.Value --output text 2>/dev/null || echo "")
aws ssm put-parameter --name /hehulab/worker_ami --type String --value "$AMI" --overwrite >/dev/null
aws s3 cp s3://$B/${P}worker/ami_prepare.json s3://$B/${P}worker/ami_history/$NAME.json --only-show-errors
echo "{\"ami\":\"$AMI\",\"name\":\"$NAME\",\"previous\":\"$OLD\"}" | aws s3 cp - s3://$B/${P}worker/ami_history/$NAME.ids.json --only-show-errors
say "📀 Step 5/5 · cleaning up (builder off; keeping the previous image once, deleting older ones)..."
aws ec2 terminate-instances --instance-ids $IID >/dev/null
for IMG in $(aws ec2 describe-images --owners self --filters "Name=name,Values=hehu-worker-*" \
    --query 'sort_by(Images,&CreationDate)[].ImageId' --output text); do
  if [ "$IMG" != "$AMI" ] && [ "$IMG" != "$OLD" ]; then
    SNAPS=$(aws ec2 describe-images --image-ids $IMG --query 'Images[0].BlockDeviceMappings[].Ebs.SnapshotId' --output text)
    aws ec2 deregister-image --image-id $IMG && say "   🗑️ old image $IMG removed"
    for SN in $SNAPS; do aws ec2 delete-snapshot --snapshot-id $SN 2>/dev/null || true; done
  fi
done
say "✅ DONE — new video machines now start from $AMI (ready in about 2 minutes)."
say "   To go back to the previous one:  aws ssm put-parameter --name /hehulab/worker_ami --type String --overwrite --value $OLD"
