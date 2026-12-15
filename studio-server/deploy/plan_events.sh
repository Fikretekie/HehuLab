#!/bin/bash
# ⭐ HehuLab — let Stripe also tell the Studio about monthly plans (bought · paid every month · cancelled).
# Uses the Stripe key already saved in AWS (it is never shown). Keeps the same webhook and its secret.
# Run: bash ~/plan_events.sh
SK=$(aws ssm get-parameter --name /hehulab/stripe_secret --with-decryption --query Parameter.Value --output text 2>/dev/null)
[ -n "$SK" ] || { echo "STOP: no Stripe key saved yet (run studio_payments.sh test first)"; exit 1; }
for ID in $(curl -s "https://api.stripe.com/v1/webhook_endpoints?limit=100" -u "$SK:" | \
            python3 -c "import json,sys; [print(e['id']) for e in json.load(sys.stdin)['data'] if e['url'].endswith('/studio/stripe/webhook')]"); do
  curl -s "https://api.stripe.com/v1/webhook_endpoints/$ID" -u "$SK:" -d "enabled_events[]=checkout.session.completed" \
    -d "enabled_events[]=invoice.paid" -d "enabled_events[]=customer.subscription.deleted" | \
    python3 -c "import json,sys; e=json.load(sys.stdin); print('   ✅', e.get('url'), '→', ', '.join(e.get('enabled_events', [])) or e)"
done
unset SK
