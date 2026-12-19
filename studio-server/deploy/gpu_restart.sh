#!/bin/bash
# 🔁 Dec 19: switch the GPU machine off so the NEXT video starts a fresh machine with the newest worker code
# (a running machine keeps the code it started with). Only do this when no video is being made.
IDS=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=hehu-studio-worker" "Name=instance-state-name,Values=pending,running" \
  --query 'Reservations[].Instances[].InstanceId' --output text)
if [ -z "$IDS" ]; then
  echo "✅ The GPU machine is already off — the next video starts with the newest code."
  exit 0
fi
echo "🖥️  GPU machine(s) on: $IDS"
echo "⏹️  Switching off (the next video starts a fresh one, about 10 minutes)..."
aws ec2 terminate-instances --instance-ids $IDS --query 'TerminatingInstances[].[InstanceId,CurrentState.Name]' --output text
echo "✅ Done. Now press 🔁 Try again on the video."
