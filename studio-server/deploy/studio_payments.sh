#!/bin/bash
# 💳 HehuLab Studio payments with Stripe.
#   bash ~/studio_payments.sh test   -> switch on TEST payments (fake card 4242 4242 4242 4242, no real money)
#   bash ~/studio_payments.sh live   -> switch on REAL payments (only when you are ready)
#   bash ~/studio_payments.sh off    -> switch payments off (only approved accounts can make videos)
# It asks for your Stripe secret key without showing it, checks it, keeps it safe in AWS (SSM), makes the
# Stripe webhook (Stripe tells us "paid") and tells the Studio server. Nothing is pasted in chat.
set -e
MODE=$1
FN=hehulab-studio-api
STAGE_BUCKET=hehulab-kids-staging-807954077262
case "$MODE" in test|live|off) ;; *) echo "Use: bash ~/studio_payments.sh test   (or live, or off)"; exit 1;; esac
API=$(aws s3 cp s3://$STAGE_BUCKET/studio-config.json - | python3 -c "import json,sys; print(json.load(sys.stdin)['api'])")
echo "💳 Studio payments → $MODE"

if [ "$MODE" != "off" ]; then
  echo "1. Your Stripe secret key"
  echo "   Stripe → Developers → API keys → Secret key (starts with sk_${MODE}_). Paste it and press Enter (it stays hidden):"
  read -rs SK; echo
  case "$SK" in sk_${MODE}_*|rk_${MODE}_*) ;; *) echo "   STOP: for $MODE the key must start with sk_${MODE}_"; exit 1;; esac
  OK=$(curl -s -o /dev/null -w "%{http_code}" https://api.stripe.com/v1/balance -u "$SK:")
  [ "$OK" = "200" ] || { echo "   STOP: Stripe did not accept this key (HTTP $OK)."; exit 1; }
  aws ssm put-parameter --name /hehulab/stripe_secret --type SecureString --value "$SK" --overwrite >/dev/null
  echo "   ✓ key checked and saved safely in AWS"

  echo "2. The Stripe webhook (Stripe tells the Studio when a video is paid)..."
  HOOK="$API/studio/stripe/webhook"
  # Stripe shows the webhook secret only when it is made, so an old one with the same address is replaced
  for OLD in $(curl -s "https://api.stripe.com/v1/webhook_endpoints?limit=100" -u "$SK:" | \
               python3 -c "import json,sys; [print(e['id']) for e in json.load(sys.stdin)['data'] if e['url']=='$HOOK']"); do
    curl -s -X DELETE "https://api.stripe.com/v1/webhook_endpoints/$OLD" -u "$SK:" >/dev/null && echo "   (old webhook removed)"
  done
  WH=$(curl -s https://api.stripe.com/v1/webhook_endpoints -u "$SK:" -d url="$HOOK" \
        -d "enabled_events[]=checkout.session.completed" -d "enabled_events[]=invoice.paid" \
        -d "enabled_events[]=customer.subscription.deleted" -d description="HehuLab Studio")
  WHSEC=$(echo "$WH" | python3 -c "import json,sys; print(json.load(sys.stdin).get('secret',''))")
  [ -n "$WHSEC" ] || { echo "   STOP: Stripe did not make the webhook: $WH" | cut -c1-300; exit 1; }
  aws ssm put-parameter --name /hehulab/stripe_webhook --type SecureString --value "$WHSEC" --overwrite >/dev/null
  echo "   ✓ $HOOK"
  unset SK WHSEC
fi

echo "3. Telling the Studio server..."
aws ssm put-parameter --name /hehulab/studio_payments --type String --value "$MODE" --overwrite >/dev/null
aws lambda get-function-configuration --function-name $FN --query Environment.Variables --output json > /tmp/env.json
python3 - "$MODE" <<'PY'
import json, sys
v = json.load(open("/tmp/env.json")); v["PAYMENTS"] = sys.argv[1]
json.dump({"Variables": v}, open("/tmp/env.json", "w"))
PY
aws lambda update-function-configuration --function-name $FN --environment file:///tmp/env.json >/dev/null
aws lambda wait function-updated --function-name $FN
rm -f /tmp/env.json
echo "   ✓ payments: $MODE"
echo
if [ "$MODE" = "test" ]; then
  echo "✅ Test payments are on. Make a video on staging, and at Stripe pay with the test card:"
  echo "   4242 4242 4242 4242 · any future date · any 3 numbers · any ZIP"
elif [ "$MODE" = "live" ]; then
  echo "✅ REAL payments are on. Every account now pays per video."
else
  echo "✅ Payments are off. Only accounts you approve (bash ~/studio_users.sh approve EMAIL) can make videos."
fi
