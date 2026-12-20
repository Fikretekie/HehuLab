#!/bin/bash
# 🔍 Dec 20: WHY Bedrock blocks Claude on this account. Reads only, changes nothing.
R=us-east-1
echo "━━━ 1) Amazon's own view of each model ━━━"
for ID in anthropic.claude-sonnet-5-5 anthropic.claude-haiku-5-5 anthropic.claude-sonnet-5; do
  echo "   $ID:"
  aws bedrock get-foundation-model-availability --region $R --model-id $ID --output json 2>&1 | grep -E "status|Status|Availability|rror" | sed 's/^/      /'
done
echo; echo "━━━ 2) Anthropic use case form (sent once per account) ━━━"
aws bedrock get-use-case-for-model-access --region $R --output text --query formData >/tmp/uc.txt 2>/tmp/uc.err \
  && echo "   ✅ form was sent: $(base64 -d /tmp/uc.txt 2>/dev/null | head -c 160)" || echo "   ❌ $(tail -1 /tmp/uc.err | cut -c1-200)"
echo; echo "━━━ 3) Is this account inside an AWS Organization (a company rule could block it)? ━━━"
aws organizations describe-organization --query 'Organization.[Id,MasterAccountId]' --output text 2>&1 | head -1 | cut -c1-160 | sed 's/^/   /'
echo; echo "━━━ 4) Does another (non-Claude) model work? ━━━"
aws bedrock-runtime converse --region $R --model-id us.amazon.nova-lite-v1:0 --messages '[{"role":"user","content":[{"text":"hi"}]}]' \
  --inference-config maxTokens=5 >/dev/null 2>/tmp/nv.err && echo "   ✅ Amazon Nova works (Bedrock itself is open)" || echo "   ❌ Nova: $(tail -1 /tmp/nv.err | cut -c1-200)"
echo; echo "✅ Done — nothing was changed. Send Claude a screenshot."
