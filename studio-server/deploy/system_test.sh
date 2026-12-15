#!/bin/bash
# 🩺 HehuLab — deep system test after every update (Dec 15, 2026). Checks the whole chain, fixes what it safely can,
# then tests again and prints one clear report. Changes nothing else.
#   website pages · Studio server answers · prices + plans · presenters · voices · AI writer key · Stripe webhook events
#   · GPU start setting · queue not stuck · kids' voices on the website · worker programs on S3
# Auto-fixes: website files missing → redeploy the site · server code old/broken → redeploy the server ·
#   stuck queue with no GPU → ask for a GPU · webhook missing plan events → add them.
# Run: bash ~/system_test.sh
B=hehulab-voices-data
SITE=https://staging.hehulab.org
FN=hehulab-studio-api
PASS=0; FAIL=0; FIXED=0; REPORT=()
ok()   { PASS=$((PASS+1)); REPORT+=("✅ $1"); echo "   ✅ $1"; }
bad()  { FAIL=$((FAIL+1)); REPORT+=("❌ $1"); echo "   ❌ $1"; }
fixd() { FIXED=$((FIXED+1)); REPORT+=("🔧 $1"); echo "   🔧 $1"; }
BRANCH=studio-v1   # ⚠️ every fix deploys THIS branch (Dec 15: a fix without it put the old main site + server back)
SBUCKET=hehulab-kids-staging-807954077262
# staging is behind a password (401 for robots), so files are checked in the bucket, not through the web
API=$(aws s3 cp s3://$SBUCKET/studio-config.json - 2>/dev/null | python3 -c "import json,sys; print(json.load(sys.stdin).get('api',''))" 2>/dev/null)
API=${API%/}

pages() {
  echo "━━━ 1. Website pages ━━━"
  local missing=0
  for p in / /education/ /studio/ /studio/create/ /studio/info/ /studio/try/ /account/ /app/ /app/path/ /app/lesson/ \
           /app/stories/ /app/games/ /app/homework/ /signup/ /login/ /studio/video/ /studio/my/ /admin/; do
    k="${p#/}index.html"; [ "$p" = "/" ] && k="index.html"
    if aws s3 ls "s3://$SBUCKET/$k" >/dev/null 2>&1; then ok "page $p"; else bad "page $p missing on the website"; missing=1; fi
  done
  return $missing
}

server() {
  echo "━━━ 2. Studio server ━━━"
  local broken=0
  [ -n "$API" ] && ok "server address found" || { bad "no server address"; return 1; }
  h=$(curl -s "$API/studio/health"); echo "$h" | grep -q '"ok"' && ok "health answers" || { bad "health: ${h:0:120}"; broken=1; }
  pr=$(curl -s "$API/studio/prices")
  echo "$pr" | python3 -c "import json,sys; d=json.load(sys.stdin); assert 'anim' in d['prices'] and 'plans' in d and 'uhd_extra' in d" 2>/dev/null \
    && ok "prices include Animation, 4K and plans (new code is live)" || { bad "prices are from OLD code (no plans/4K/Animation)"; broken=1; }
  q=$(curl -s -X POST "$API/studio/quote" -H 'content-type: application/json' \
      -d '{"kind":"video","style":"movie","quality":"4k","scenes":[{"text":"ሰላም ሰላም ሰላም","draw":"a camel","seconds":10}]}')
  echo "$q" | grep -q '"price_usd"' && ok "price check for a 4K movie with an AI picture" || { bad "quote: ${q:0:150}"; broken=1; }
  pz=$(curl -s "$API/studio/presenters")
  for n in Rodas Lula Amna Nyra Hodan; do echo "$pz" | grep -q "\"$n\"" && ok "presenter $n" || bad "presenter $n missing"; done
  v=$(curl -s "$API/studio/voices"); echo "$v" | grep -q studio_same && ok "voices list" || bad "voices list"
  return $broken
}

echo "🩺 HehuLab system test · $(date)"
echo "━━━ 0. Is the website the NEW one ($BRANCH)? ━━━"
if aws s3 ls "s3://$SBUCKET/account/index.html" >/dev/null 2>&1 && aws s3 ls "s3://$SBUCKET/education/index.html" >/dev/null 2>&1; then
  M=$(aws s3 ls "s3://$SBUCKET/index.html" | awk '{print $1" "$2}'); A=$(aws s3 ls "s3://$SBUCKET/app/index.html" | awk '{print $1" "$2}')
  ok "new pages are there (home $M · kids app $A)"
fi
pages; P1=$?
if [ $P1 != 0 ]; then
  echo "   → fixing: redeploying the website ($BRANCH)..."; bash ~/deploy_staging.sh $BRANCH >/tmp/st_site.log 2>&1 && fixd "website redeployed" || bad "website redeploy failed (see /tmp/st_site.log)"
  sleep 30; pages
fi
server; S1=$?
if [ $S1 != 0 ]; then
  echo "   → fixing: redeploying the Studio server ($BRANCH)..."; bash ~/studio_deploy.sh $BRANCH >/tmp/st_api.log 2>&1 && fixd "server redeployed" || bad "server redeploy failed (see /tmp/st_api.log)"
  sleep 15; server
fi

echo "━━━ 3. Secrets and payments (values are never shown) ━━━"
for n in hf_token stripe_secret stripe_webhook anthropic_key; do
  aws ssm get-parameter --name /hehulab/$n >/dev/null 2>&1 && ok "key $n saved" || bad "key $n missing$([ $n = anthropic_key ] && echo ' → run: bash ~/writer_key.sh')"
done
echo "   payments mode: $(aws ssm get-parameter --name /hehulab/studio_payments --query Parameter.Value --output text 2>/dev/null)"
SK=$(aws ssm get-parameter --name /hehulab/stripe_secret --with-decryption --query Parameter.Value --output text 2>/dev/null)
if [ -n "$SK" ]; then
  EV=$(curl -s "https://api.stripe.com/v1/webhook_endpoints?limit=100" -u "$SK:" | python3 -c "
import json,sys
for e in json.load(sys.stdin).get('data',[]):
    if e['url'].endswith('/studio/stripe/webhook'): print(' '.join(e['enabled_events']))")
  if echo "$EV" | grep -q invoice.paid; then ok "Stripe tells us about plans"; else
    bash ~/plan_events.sh >/dev/null 2>&1 && fixd "Stripe plan events added" || bad "Stripe webhook events"
  fi
fi
unset SK

echo "━━━ 4. GPU and queue ━━━"
Q=$(aws s3 ls s3://$B/studio/queue/ | wc -l)
RUN=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=hehu-studio-worker" "Name=instance-state-name,Values=pending,running" --query 'length(Reservations[].Instances[])' --output text)
echo "   orders waiting: $Q · GPU machines on: $RUN"
if [ "$Q" -gt 0 ] && [ "$RUN" = "0" ]; then
  aws lambda invoke --function-name $FN --cli-binary-format raw-in-base64-out --payload '{"hehu_watch": true}' /tmp/st_w.json >/dev/null \
    && fixd "orders were waiting with no GPU → GPU asked to start" || bad "could not ask for a GPU"
else ok "queue and GPU match"; fi
QUOTA=$(aws service-quotas get-service-quota --service-code ec2 --quota-code L-DB2E81BA --query Quota.Value --output text 2>/dev/null)
[ "${QUOTA%.*}" -ge 16 ] 2>/dev/null && ok "GPU quota $QUOTA" || REPORT+=("⚠️ GPU quota is ${QUOTA:-?} (only one GPU at a time; ask AWS for 16 before going live)")

echo "━━━ 5. GPU programs on S3 (a new GPU loads these) ━━━"
for f in worker.py voice_job.py music_job.py up_job.py img_job.py presenter_photos.py dataset_job.py ltx_batch.py train_studio.py; do
  aws s3 ls s3://$B/studio/worker/$f >/dev/null && ok "worker/$f" || bad "worker/$f missing → run: bash ~/studio_deploy.sh"
done

echo "━━━ 6. Kids' voices on the website ━━━"
for L in so sw; do
  n=$(aws s3 cp "s3://$SBUCKET/voices/ai/$L.json" - 2>/dev/null | python3 -c "import json,sys; print(len(json.load(sys.stdin)))" 2>/dev/null)
  [ "${n:-0}" -gt 100 ] && ok "$L kids' voice: $n lines" || bad "$L kids' voice missing → run: bash ~/edu_voices.sh publish"
done

echo
echo "━━━━━━━━━━ REPORT ━━━━━━━━━━"
printf '%s\n' "${REPORT[@]}" | grep -v "^✅"
echo "✅ $PASS passed · 🔧 $FIXED fixed by itself · ❌ $FAIL problems"
[ $FAIL = 0 ] && echo "🎉 Everything works." || echo "Send the lines with ❌ to Claude."
