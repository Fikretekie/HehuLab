#!/bin/bash
# ✍️ AI writer through Amazon Bedrock (Dec 15): Claude paid on the AWS bill — no separate Anthropic credit.
# 1) one small test call to Claude on Bedrock  2) if it works: go.sh (gives the server the Bedrock permission + new code)
REGION=us-east-1
MODEL=global.anthropic.claude-sonnet-5-5
echo "━━━ 1/2 Test: Claude on Amazon Bedrock ($MODEL) ━━━"
T0=$(date +%s)
aws bedrock-runtime invoke-model --region $REGION --model-id $MODEL \
  --cli-binary-format raw-in-base64-out \
  --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":200,"messages":[{"role":"user","content":"Write one warm sentence in Tigrinya welcoming a child."}]}' \
  /tmp/bedrock_test.json > /tmp/bedrock_err.txt 2>&1
OK=$?
T1=$(date +%s)
if [ $OK -ne 0 ]; then
  echo "   ❌ Bedrock said no:"
  sed 's/^/      /' /tmp/bedrock_err.txt | head -5
  echo
  echo "   👉 Most likely Anthropic models are not switched on yet for this AWS account."
  echo "      AWS console → Amazon Bedrock → Model catalog → Claude Sonnet 5.5 → fill the short use-case form, then run this again."
  exit 1
fi
python3 -c "import json; d=json.load(open('/tmp/bedrock_test.json')); print('   ✅ answered in $(( T1 - T0 )) s:', ''.join(b.get('text','') for b in d.get('content',[])))"
echo
echo "━━━ 2/2 Updating the Studio server (permission + new code) ━━━"
bash ~/go.sh
echo
echo "✅ Done. Try ✍️ Write it on https://staging.hehulab.org/studio/create/ — if it still fails, the owner sees the real reason under the message."
