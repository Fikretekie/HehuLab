#!/bin/bash
# 📷 Is the "Sample pictures" update live? Checks only — it changes nothing and draws nothing.
STAGE=hehulab-kids-staging-807954077262; B=hehulab-voices-data; FN=hehulab-studio-api
T=$(mktemp -d); BAD=0
ok()  { echo "   ✅ $1"; }
bad() { echo "   ❌ $1"; BAD=$((BAD+1)); }
echo "📷 Checking the Sample pictures update..."

echo "1/5 Website"
aws s3 cp s3://$STAGE/studio/create/index.html $T/i.html --quiet
for f in $(grep -oE '_next/static/chunks/[^"\\]+\.js' $T/i.html | sort -u); do aws s3 cp "s3://$STAGE/$f" $T/js/ --quiet; done
grep -rq "Find it on Google" $T/js 2>/dev/null && ok "the new card is on the website" || bad "the website still has the old page"

echo "2/5 Server program"
aws lambda get-function --function-name $FN --output json > $T/fn.json 2>/dev/null
S=$(python3 -c "import json;print(json.load(open('$T/fn.json'))['Configuration'].get('LastUpdateStatus'))" 2>/dev/null)
curl -fsS "$(python3 -c "import json;print(json.load(open('$T/fn.json'))['Code']['Location'])" 2>/dev/null)" -o $T/fn.zip 2>/dev/null
if [ "$S" = "Successful" ] && unzip -p $T/fn.zip 2>/dev/null | grep -aq "def guides_find"; then ok "the new server program is running"; else bad "the server still has the old program (status: ${S:-unknown})"; fi

echo "3/5 Video machine program"
aws s3 cp s3://$B/studio/worker/worker.py $T/worker.py --quiet
grep -q 'startswith("real-")' $T/worker.py 2>/dev/null && ok "real photos stay as they are" || bad "the video machine still has the old program"

API=$(aws s3 cp s3://$STAGE/studio-config.json - 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin).get('api',''))" 2>/dev/null)
aws ssm get-parameter --name /hehulab/studio_key --with-decryption --query Parameter.Value --output text > $T/k 2>/dev/null
ask() { printf 'header = "x-studio-key: %s"\n' "$(cat $T/k)" | curl -sS -m 40 -K - -H "content-type: application/json" -d "$2" "$API$1" 2>/dev/null; }

echo "4/5 The AI reads a story (up to 30 seconds)"
ask /studio/guides '{"title":"RSF check","lang":"en","kind":"docu","scenes":["Darfur, western Sudan.","The Rapid Support Forces (RSF) fighters drive through the desert.","Their commander is Mohamed Hamdan Dagalo, known as Hemedti."]}' > $T/a.json
python3 - $T/a.json <<'PY' && ok "it knows what to ask" || bad "the AI did not answer"
import json, sys
try: d = json.load(open(sys.argv[1]))
except Exception: d = {}
for x in d.get("items") or []: print("      •", x.get("q") or x.get("name"))
if d.get("error"): print("     ", d["error"][:160])
sys.exit(0 if d.get("items") else 1)
PY

echo "5/5 Real Wikimedia search for Darfur (up to 30 seconds)"
ask /studio/guides/find '{"name":"Darfur","type":"place","search":"Darfur Sudan village","about":"Darfur Sudan"}' > $T/f.json
python3 - $T/f.json <<'PY' && ok "Wikimedia search works" || bad "Wikimedia gave no pictures (busy? run this check again in 2 minutes)"
import json, sys
try: d = json.load(open(sys.argv[1]))
except Exception: d = {}
for x in d.get("pics") or []: print("      •", x["title"][5:75])
if d.get("error"): print("     ", d["error"][:160])
sys.exit(0 if d.get("pics") else 1)
PY
rm -rf $T
echo
if [ $BAD = 0 ]; then echo "🎉 DONE — everything is live. You can test your RSF story now."
else echo "🔴 FAIL — $BAD of 5 did not pass. Copy everything above and paste it to Claude."; fi
