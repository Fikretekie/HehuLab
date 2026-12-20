#!/bin/bash
# ✅ Dec 20: accept the AWS Marketplace agreement (Anthropic's terms) for Claude Sonnet 5.5 + Haiku 5.5 on Bedrock.
# No monthly fee: you pay per use on the AWS bill. Asks yes first.
R=us-east-1
MODELS="anthropic.claude-sonnet-5-5 anthropic.claude-haiku-5-5"
echo "This accepts Anthropic's model terms on AWS Marketplace for: $MODELS"
echo "Cost: nothing now; you pay only per use, on your AWS bill."
read -r -p "Type yes to accept: " A </dev/tty
[ "$A" = "yes" ] || { echo "Stopped, nothing changed."; exit; }
for ID in $MODELS; do
  echo "━━━ $ID ━━━"
  TOK=$(aws bedrock list-foundation-model-agreement-offers --region $R --model-id $ID --query 'offers[0].offerToken' --output text 2>/tmp/ag.err)
  if [ -z "$TOK" ] || [ "$TOK" = "None" ]; then echo "   ❌ no offer: $(tail -1 /tmp/ag.err | cut -c1-200)"; continue; fi
  aws bedrock create-foundation-model-agreement --region $R --model-id $ID --offer-token "$TOK" --output text 2>/tmp/ag.err \
    && echo "   ✅ agreement asked" || echo "   ❌ $(tail -1 /tmp/ag.err | cut -c1-250)"
done
echo; echo "⏳ Waiting 60 s for Amazon to switch them on..."; sleep 60
for ID in $MODELS; do
  S=$(aws bedrock get-foundation-model-availability --region $R --model-id $ID --query 'agreementAvailability.status' --output text 2>&1)
  aws bedrock-runtime invoke-model --region $R --model-id global.$ID --cli-binary-format raw-in-base64-out \
    --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":5,"messages":[{"role":"user","content":"hi"}]}' /tmp/ag.json >/dev/null 2>&1 \
    && echo "   ✅ $ID works (agreement: $S)" || echo "   ⏳ $ID not yet (agreement: $S) — run again in 5 minutes"
done
echo; echo "Send Claude a screenshot."
