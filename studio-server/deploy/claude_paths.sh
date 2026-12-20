#!/bin/bash
# 🔍 Dec 20: which ways to Claude work on this AWS account (Bedrock Sonnet/Haiku, Claude on AWS, Anthropic key).
# Makes 5 tiny test calls (a fraction of a cent). Changes nothing. Prints on screen.
R=us-east-1
echo "━━━ 1) Server settings ━━━"
aws lambda get-function-configuration --region $R --function-name hehulab-studio-api \
  --query 'Environment.Variables' --output json 2>/dev/null | grep -E "WRITER|CHAT|BEDROCK" || echo "   (defaults)"
echo "   Claude-on-AWS workspace saved: $(aws ssm get-parameter --region $R --name /hehulab/claude_workspace --query Parameter.Value --output text >/dev/null 2>&1 && echo yes || echo no)"
echo; echo "━━━ 2) Bedrock test calls ━━━"
for M in global.anthropic.claude-sonnet-5-5 us.anthropic.claude-sonnet-5-5 global.anthropic.claude-haiku-5-5 us.anthropic.claude-haiku-5-5; do
  OUT=$(aws bedrock-runtime invoke-model --region $R --model-id $M --cli-binary-format raw-in-base64-out \
    --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":10,"messages":[{"role":"user","content":"Say hi"}]}' /tmp/cp.json 2>&1)
  if [ $? -eq 0 ]; then echo "   ✅ $M works"; else echo "   ❌ $M — $(echo "$OUT" | tail -1 | cut -c1-160)"; fi
done
echo; echo "━━━ 3) Anthropic key (back-up) ━━━"
KEY=$(aws ssm get-parameter --region $R --name /hehulab/anthropic_key --with-decryption --query Parameter.Value --output text 2>/dev/null)
if [ -z "$KEY" ]; then echo "   no key saved"; else
  curl -s https://api.anthropic.com/v1/messages -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
    -d '{"model":"claude-sonnet-5-5","max_tokens":10,"messages":[{"role":"user","content":"Say hi"}]}' \
    | python3 -c 'import sys,json; d=json.load(sys.stdin); e=d.get("error"); print("   ❌ "+e.get("message","")[:160] if e else "   ✅ key works")'
fi
echo; echo "━━━ 4) Last AI errors in the server log (3 hours) ━━━"
aws logs filter-log-events --region $R --log-group-name /aws/lambda/hehulab-studio-api --start-time $(( ($(date +%s) - 10800) * 1000 )) \
  --filter-pattern '?"hehu:" ?"ERROR write"' --query 'events[-4:].message' --output text 2>&1 | tr '\t' '\n' | cut -c1-400 | tail -4
echo; echo "✅ Check done — nothing was changed. Send Claude a screenshot."
