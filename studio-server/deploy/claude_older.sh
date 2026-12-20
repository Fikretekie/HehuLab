#!/bin/bash
# 🔍 Dec 20: which Claude models on Bedrock answer on this account (tests every Anthropic text model, tiny calls ~1 cent total).
R=us-east-1
echo "━━━ Testing every Claude model on Bedrock ━━━"
for ID in $(aws bedrock list-foundation-models --region $R --by-provider anthropic --by-output-modality TEXT \
            --query 'modelSummaries[].modelId' --output text); do
  ok=""
  for M in "global.$ID" "us.$ID" "$ID"; do
    aws bedrock-runtime invoke-model --region $R --model-id "$M" --cli-binary-format raw-in-base64-out \
      --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":5,"messages":[{"role":"user","content":"hi"}]}' /tmp/co.json >/dev/null 2>&1 \
      && { ok="$M"; break; }
  done
  if [ -n "$ok" ]; then echo "   ✅ $ok"; else echo "   ❌ $ID"; fi
done
echo; echo "✅ Done — nothing was changed. Send Claude a screenshot."
