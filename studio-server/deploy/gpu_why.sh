#!/bin/bash
# 🔎 HehuLab — why doesn't the GPU start? Asks the Studio server to try NOW and shows its own log. Changes nothing
# except that one start attempt (the same thing the server does every 15 minutes by itself).
# Run: bash ~/gpu_why.sh
B=hehulab-voices-data
F=hehulab-studio-api
echo "━━━ 1. Orders waiting in the queue ━━━"
aws s3 ls s3://$B/studio/queue/ | awk '{print "   " $4}'
echo; echo "━━━ 2. Asking the server to start the GPU now... ━━━"
aws lambda invoke --function-name $F --cli-binary-format raw-in-base64-out --payload '{"hehu_watch": true}' \
  --cli-read-timeout 900 /tmp/w.json >/tmp/w_meta.json 2>&1
echo "   answer: $(cat /tmp/w.json 2>/dev/null | cut -c1-300)"
grep -q FunctionError /tmp/w_meta.json && echo "   ⚠️ the server crashed: $(cat /tmp/w_meta.json | tr -d '\n' | cut -c1-200)"
echo "   last start note: $(aws s3 cp s3://$B/studio/worker/started.json - 2>/dev/null)"
echo; echo "━━━ 3. The server's own log about the GPU (last 60 minutes) ━━━"
G=/aws/lambda/$F
for S in $(aws logs describe-log-streams --log-group-name $G --order-by LastEventTime --descending --max-items 6 \
           --query 'logStreams[].logStreamName' --output text 2>/dev/null); do
  aws logs get-log-events --log-group-name $G --log-stream-name "$S" --start-time $(( ($(date +%s) - 3600) * 1000 )) \
    --query 'events[].message' --output text 2>/dev/null | tr '\t' '\n' \
    | grep -iE "watch|GPU|worker|Task timed out|Error|capacity|Vcpu|Insufficient" | sed 's/^/   /'
done | tail -25
echo; echo "━━━ 4. GPU machines now ━━━"
aws ec2 describe-instances --filters "Name=tag:Name,Values=hehu-studio-worker" \
  --query 'Reservations[].Instances[].[InstanceId,InstanceType,State.Name,LaunchTime,StateReason.Message]' --output table
echo; echo "✅ Done. Copy everything above and send it to Claude."
