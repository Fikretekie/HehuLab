#!/bin/bash
# ✍️ Why does the AI writer say "busy"? Shows the real error from the Studio server log,
# then makes one small test call to Claude (the key is read from SSM and never printed).
REGION=us-east-1
echo "━━━ 1/2 The last AI-writer errors in the server log (last 3 hours) ━━━"
START=$(( ($(date +%s) - 10800) * 1000 ))
aws logs filter-log-events --region $REGION --log-group-name /aws/lambda/hehulab-studio-api \
  --start-time $START --filter-pattern '"ERROR write"' --query 'events[-5:].message' --output text 2>&1 | tr '\t' '\n' | tail -5
aws logs filter-log-events --region $REGION --log-group-name /aws/lambda/hehulab-studio-api \
  --start-time $START --filter-pattern '"Task timed out"' --query 'length(events)' --output text 2>/dev/null \
  | sed 's/^/   server time-outs: /'

echo
echo "━━━ 2/2 One small test call to Claude ━━━"
MODEL=$(aws lambda get-function-configuration --region $REGION --function-name hehulab-studio-api \
  --query 'Environment.Variables.STUDIO_WRITER_MODEL' --output text 2>/dev/null)
[ -z "$MODEL" ] || [ "$MODEL" = "None" ] && MODEL=claude-sonnet-5-5
echo "   model: $MODEL"
KEY=$(aws ssm get-parameter --region $REGION --name /hehulab/anthropic_key --with-decryption --query Parameter.Value --output text 2>/dev/null)
if [ -z "$KEY" ]; then echo "   ❌ no key in /hehulab/anthropic_key — run: bash ~/writer_key.sh"; exit; fi
echo "   key: saved (starts ${KEY:0:7}…, ${#KEY} letters)"
for TOK in 50 1500; do
  T0=$(date +%s)
  OUT=$(curl -s -w '\nHTTP %{http_code}' https://api.anthropic.com/v1/messages \
    -H "x-api-key: $KEY" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
    -d "{\"model\":\"$MODEL\",\"max_tokens\":$TOK,\"messages\":[{\"role\":\"user\",\"content\":\"Write a short children's story in Tigrinya, about $(( TOK / 4 )) words.\"}]}")
  T1=$(date +%s)
  CODE=$(echo "$OUT" | tail -1)
  ERR=$(echo "$OUT" | head -n -1 | python3 -c 'import sys,json
try:
  d=json.load(sys.stdin); e=d.get("error")
  print(("❌ "+e.get("type","")+": "+e.get("message","")) if e else "✅ answered, "+str(d.get("usage",{}).get("output_tokens"))+" tokens")
except Exception as x: print("?", x)')
  echo "   test up to $TOK tokens: $CODE · $(( T1 - T0 )) seconds · $ERR"
done
echo
echo "📸 Send Claude a screenshot of this."
