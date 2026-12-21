#!/bin/bash
# 🔑 Dec 21: save the OpenRouter key (Seedream pictures) safely in AWS — SSM /hehulab/openrouter_key (encrypted).
# The key is typed hidden (nothing shows on screen) and never printed. Then a free check: is the key alive, how much credit.
R=us-east-1
echo "Paste your OpenRouter key (starts with sk-or-) and press Enter. Nothing will show while you paste — that's normal."
read -rs -p "Key: " KEY </dev/tty; echo
case "$KEY" in sk-or-*) ;; *) echo "❌ That doesn't look like an OpenRouter key (it must start with sk-or-). Nothing saved."; exit 1;; esac
aws ssm put-parameter --region $R --name /hehulab/openrouter_key --type SecureString --value "$KEY" --overwrite >/dev/null \
  && echo "✅ Saved in AWS (encrypted) as /hehulab/openrouter_key" || { echo "❌ Could not save"; exit 1; }
echo; echo "━━━ Free check: is the key alive? ━━━"
curl -s https://openrouter.ai/api/v1/key -H "Authorization: Bearer $KEY" | python3 -c '
import sys, json
d = json.load(sys.stdin).get("data") or {}
if not d: print("   ❌ OpenRouter did not accept the key"); sys.exit()
print("   ✅ key works ·", "label:", d.get("label"), "· limit: $", d.get("limit"), "· used so far: $", round(d.get("usage") or 0, 4))'
curl -s https://openrouter.ai/api/v1/credits -H "Authorization: Bearer $KEY" | python3 -c '
import sys, json
d = json.load(sys.stdin).get("data") or {}
if d: print("   💰 credits: $", round((d.get("total_credits") or 0) - (d.get("total_usage") or 0), 2), "left")'
unset KEY
echo; echo "✅ Done. Send Claude a screenshot (the key itself is never shown)."
