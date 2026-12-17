#!/bin/bash
# 🎨 OpenAI key for the Studio drawings (Dec 17). Saves the key ENCRYPTED in AWS (SSM /hehulab/openai_key) — it is
# never shown on screen, never saved in a file and never sent anywhere else. Then it checks the key with OpenAI and
# shows which image models this account may use. Run it again any time to change the key.
R=us-east-1
echo "━━━ 1/2 Your OpenAI key ━━━"
echo "   (platform.openai.com → API keys → Create new secret key; it starts with sk-)"
read -rsp "   Paste the key here (it does not show while you paste), then press Enter: " K; echo
case "$K" in sk-*) ;; *) echo "   STOP: that does not look like an OpenAI key (it should start with sk-)."; exit 1;; esac
aws ssm put-parameter --region $R --name /hehulab/openai_key --type SecureString --value "$K" --overwrite >/dev/null \
  && echo "   ✓ saved (encrypted; only the GPU machine can read it)" || { echo "   STOP: could not save it"; exit 1; }
echo
echo "━━━ 2/2 Checking the key with OpenAI ━━━"
OUT=$(curl -s -w "\n%{http_code}" https://api.openai.com/v1/models -H "Authorization: Bearer $K")
unset K
CODE=$(echo "$OUT" | tail -1)
if [ "$CODE" = "200" ]; then
  echo "   ✓ the key works. Image models this account can use:"
  echo "$OUT" | sed '$d' | python3 -c "import json,sys; [print('     •', m['id']) for m in json.load(sys.stdin)['data'] if 'image' in m['id']]"
else
  echo "   ⚠️ OpenAI answered $CODE:"
  echo "$OUT" | sed '$d' | head -c 400; echo
  echo "   (401 = wrong key · 429 = no credit yet: add some under Settings → Billing)"
fi
echo
echo "✅ Done. Now run:  bash ~/go.sh   (so the GPU machine may read the key)"
