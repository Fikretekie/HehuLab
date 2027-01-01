#!/bin/bash
# 🎬 HehuLab Studio — set up (or update) the Studio server on AWS. Safe to run again any time.
#   bash ~/studio_deploy.sh              (uses the GitHub branch "studio-v1")
#   bash ~/studio_deploy.sh main         (after the branch is merged)
#   bash ~/studio_deploy.sh main --new-token    (paste a new Hugging Face token)
# What it does, with live progress:
#   1 downloads the Studio code from GitHub      5 the Studio API (Lambda) + its web address (API Gateway)
#   2 copies the GPU worker programs to S3       6 lets websites upload pictures to the bucket (CORS, merged)
#   3 Hugging Face token + Studio beta key       7 tells staging.hehulab.org where the API is
#   4 permissions (API + GPU machine)            8 a quick test
# Nothing here starts a GPU: the first Studio job does (and it switches itself off after 10 idle minutes).
set -e
BRANCH=${1:-studio-v1}
NEWTOKEN=${2:-}
B=hehulab-voices-data
P=studio/
STAGE_BUCKET=hehulab-kids-staging-807954077262
CF=E3JRTINVL61F2X
FN=hehulab-studio-api
ROLE=hehu-studio-api-role
REGION=$(aws configure get region 2>/dev/null || echo us-east-1); REGION=${REGION:-us-east-1}
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
W=/tmp/studio-deploy
echo "🎬 HehuLab Studio server — branch $BRANCH · account $ACCOUNT · $REGION"

echo "1. Downloading the Studio code from GitHub..."
rm -rf $W && git clone -q --depth 1 --branch "$BRANCH" https://github.com/Fikretekie/HehuLab.git $W
cd $W/studio-server
echo "   ✓ $(git log -1 --format='%h · %s' | cut -c1-80)"

echo "2. Copying the GPU worker programs to S3..."
for f in worker/boot.sh worker/worker.py worker/voice_job.py worker/voice_card.py worker/align_job.py worker/train_studio.py worker/ltx_batch.py worker/dataset_job.py worker/music_job.py worker/up_job.py worker/presenter_photos.py worker/img_job.py worker/music_feel.py worker/style_clips.py worker/blend_try.py worker/voice_learn.py worker/style_cards.py worker/promo.py worker/gfx_motion.py worker/share.py worker/avatar_job.py worker/avatar_run.py worker/ad_film.py worker/ad_page.py worker/world_map.py worker/map_water.py worker/map_names.py worker/scene3d_job.py worker/scene3d_scene.py worker/scene3d_map.py worker/scene3d_world.py worker/scene3d_flags.py worker/scene3d_truck.py worker/scene3d_battle.py worker/scene3d_land.py worker/scene3d_city.py api/city_data.py worker/battle_sound.py; do
  aws s3 cp $f s3://$B/${P}worker/$(basename $f) --only-show-errors && echo "   ⬆️  $(basename $f)"
done

echo "3. Hugging Face token (for AI video) and the Studio beta key..."
if [ "$NEWTOKEN" = "--new-token" ] || ! aws ssm get-parameter --name /hehulab/hf_token >/dev/null 2>&1; then
  read -rsp "   Paste your Hugging Face token (hf_..., it does not show): " HFT; echo
  [ -n "$HFT" ] || { echo "   STOP: no token."; exit 1; }
  aws ssm put-parameter --name /hehulab/hf_token --type SecureString --value "$HFT" --overwrite >/dev/null
  unset HFT
  echo "   ✓ token saved (encrypted, only the GPU machine can read it)"
else
  echo "   ✓ token already saved"
fi
# 🔒 Dec 18 (Fik): the old key was printed in chats → change it once (round 2). Bump KEY_ROUND to change it again.
KEY_ROUND=2
ROUND_NOW=$(aws ssm get-parameter --name /hehulab/studio_key_round --query Parameter.Value --output text 2>/dev/null || echo 1)
if aws ssm get-parameter --name /hehulab/studio_key >/dev/null 2>&1 && [ "$ROUND_NOW" = "$KEY_ROUND" ]; then
  KEY=$(aws ssm get-parameter --name /hehulab/studio_key --with-decryption --query Parameter.Value --output text)
  echo "   ✓ beta key already made"
elif aws ssm get-parameter --name /hehulab/studio_key >/dev/null 2>&1; then
  KEY="hehu-$(openssl rand -hex 12)"
  aws ssm put-parameter --name /hehulab/studio_key --type SecureString --value "$KEY" --overwrite >/dev/null
  aws ssm put-parameter --name /hehulab/studio_key_round --type String --value "$KEY_ROUND" --overwrite >/dev/null
  echo "   ✓ beta key CHANGED (the old one stops working now; sign-in is not affected)"
else
  KEY="hehu-$(openssl rand -hex 12)"
  aws ssm put-parameter --name /hehulab/studio_key --type SecureString --value "$KEY" >/dev/null
  aws ssm put-parameter --name /hehulab/studio_key_round --type String --value "$KEY_ROUND" --overwrite >/dev/null
  echo "   ✓ new beta key made"
fi

echo "4. Permissions..."
python3 - "$B" "$P" "$ACCOUNT" "$ROLE" <<'PYEOF'
import json, subprocess, sys, time
B, P, ACC, ROLE = sys.argv[1:5]
def aws(*a, ok=False):
    r = subprocess.run(["aws", *a], capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit(f"   STOP: aws {' '.join(a[:2])}: {r.stderr[-300:]}")
    return r
def doc(stmts): return json.dumps({"Version": "2012-10-17", "Statement": stmts})
# the API's own role
if aws("iam", "get-role", "--role-name", ROLE, ok=True).returncode:
    aws("iam", "create-role", "--role-name", ROLE, "--assume-role-policy-document",
        doc([{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"}, "Action": "sts:AssumeRole"}]))
    print("   ✓ API role made (waiting 10 seconds for AWS)"); time.sleep(10)
aws("iam", "put-role-policy", "--role-name", ROLE, "--policy-name", "hehu-studio-api", "--policy-document", doc([
    {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], "Resource": "*"},
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": f"arn:aws:s3:::{B}/{P}*"},
    {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": f"arn:aws:s3:::{B}", "Condition": {"StringLike": {"s3:prefix": [f"{P}*"]}}},
    {"Effect": "Allow", "Action": ["ec2:RunInstances", "ec2:CreateTags", "ec2:DescribeInstances", "ec2:DescribeImages", "ec2:DescribeSubnets", "ec2:DescribeSpotPriceHistory"], "Resource": "*"},
    {"Effect": "Allow", "Action": "iam:PassRole", "Resource": f"arn:aws:iam::{ACC}:role/hehu-gpu-role"},
    {"Effect": "Allow", "Action": "ssm:GetParameter", "Resource": [f"arn:aws:ssm:*:{ACC}:parameter/hehulab/stripe_secret",
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/stripe_webhook",
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/anthropic_key",
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/claude_workspace",
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/openai_key",
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/openrouter_key",  # 🎨 Dec 21 Seedream
                                                                  *[f"arn:aws:ssm:*:{ACC}:parameter/hehulab/{k}_key" for k in ("pixabay", "pexels", "dvids")],  # 🎞️ Dec 27 free real clips
                                                                  f"arn:aws:ssm:*:{ACC}:parameter/hehulab/worker_ami", f"arn:aws:ssm:*:{ACC}:parameter/hehulab/worker_ami_oregon"]},  # 📀 Dec 19
    # 🎨 Dec 17: picture previews — each picture is its own background run of this same Lambda
    {"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": f"arn:aws:lambda:*:{ACC}:function:hehulab-studio-api"},
    {"Effect": "Allow", "Action": "kms:Decrypt", "Resource": "*", "Condition": {"StringLike": {"kms:ViaService": "ssm.*.amazonaws.com"}}},
    {"Effect": "Allow", "Action": ["cognito-idp:ListUsers", "cognito-idp:DescribeUserPool"], "Resource": f"arn:aws:cognito-idp:*:{ACC}:userpool/*"},
    {"Effect": "Allow", "Action": ["ses:SendEmail", "ses:SendRawEmail"], "Resource": f"arn:aws:ses:*:{ACC}:identity/*"},
    {"Effect": "Allow", "Action": ["ses:GetAccount", "cloudwatch:GetMetricStatistics"], "Resource": "*"},
    # ✍️ the AI writer uses Claude through Amazon Bedrock (Dec 15) — paid on the AWS bill, no separate credit
    {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"], "Resource": "*"},
    {"Effect": "Allow", "Action": "aws-external-anthropic:*", "Resource": "*"},  # Claude Platform on AWS
    {"Effect": "Allow", "Action": ["aws-marketplace:ViewSubscriptions", "aws-marketplace:Subscribe"], "Resource": "*"},
    {"Effect": "Allow", "Action": "logs:FilterLogEvents", "Resource": f"arn:aws:logs:*:{ACC}:log-group:/aws/lambda/hehulab-studio-api:*"}]))
print("   ✓ API: studio files, GPU worker, Stripe keys, count accounts, send email, read its own health")
# the GPU machine's role (already used by the AI voice runs) + the Studio extras, in their own policy
if aws("iam", "get-role", "--role-name", "hehu-gpu-role", ok=True).returncode:
    aws("iam", "create-role", "--role-name", "hehu-gpu-role", "--assume-role-policy-document",
        doc([{"Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]))
    aws("iam", "put-role-policy", "--role-name", "hehu-gpu-role", "--policy-name", "hehu-bucket", "--policy-document", doc([
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"], "Resource": [f"arn:aws:s3:::{B}", f"arn:aws:s3:::{B}/*"]}]))
if aws("iam", "get-instance-profile", "--instance-profile-name", "hehu-gpu-profile", ok=True).returncode:
    aws("iam", "create-instance-profile", "--instance-profile-name", "hehu-gpu-profile")
    aws("iam", "add-role-to-instance-profile", "--instance-profile-name", "hehu-gpu-profile", "--role-name", "hehu-gpu-role")
    print("   (new GPU permission, waiting 15 seconds)"); time.sleep(15)
aws("iam", "put-role-policy", "--role-name", "hehu-gpu-role", "--policy-name", "hehu-studio", "--policy-document", doc([
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": f"arn:aws:s3:::{B}/{P}*"},
    {"Effect": "Allow", "Action": "ssm:GetParameter", "Resource": [f"arn:aws:ssm:*:{ACC}:parameter/hehulab/hf_token",
        f"arn:aws:ssm:*:{ACC}:parameter/hehulab/openai_key", f"arn:aws:ssm:*:{ACC}:parameter/hehulab/openai_image_model",
        f"arn:aws:ssm:*:{ACC}:parameter/hehulab/openrouter_key"]},  # 🎨 Dec 21 Seedream
    {"Effect": "Allow", "Action": "kms:Decrypt", "Resource": "*", "Condition": {"StringLike": {"kms:ViaService": "ssm.*.amazonaws.com"}}}]))
print("   ✓ GPU machine: studio jobs + the Hugging Face token + the OpenAI key (drawings)")
PYEOF

echo "5. The Studio API..."
cd $W/studio-server/api && rm -f /tmp/studio_api.zip && zip -q /tmp/studio_api.zip studio_api.py city_data.py places.txt.gz world.json.gz && cd - >/dev/null
ROLE_ARN=arn:aws:iam::$ACCOUNT:role/$ROLE
# the login settings (from studio_auth.sh) and the payment switch (from studio_payments.sh), if they exist yet
AUTHCFG=$(aws s3 cp s3://$STAGE_BUCKET/studio-config.json - 2>/dev/null || echo "{}")
POOL_ID=$(echo "$AUTHCFG" | python3 -c "import json,sys; print((json.load(sys.stdin).get('auth') or {}).get('userPoolId',''))" 2>/dev/null)
CLIENT_ID=$(echo "$AUTHCFG" | python3 -c "import json,sys; print((json.load(sys.stdin).get('auth') or {}).get('clientId',''))" 2>/dev/null)
PAYMENTS=$(aws ssm get-parameter --name /hehulab/studio_payments --query Parameter.Value --output text 2>/dev/null || echo off)
echo "   logins: ${POOL_ID:-not switched on yet (run studio_auth.sh)} · payments: $PAYMENTS"
ENVV="Variables={BUCKET=$B,PREFIX=$P,STUDIO_KEY=$KEY,MAX_JOBS_PER_DAY=30,USER_POOL_ID=$POOL_ID,CLIENT_ID=$CLIENT_ID,PAYMENTS=$PAYMENTS}"
if aws lambda get-function --function-name $FN >/dev/null 2>&1; then
  aws lambda update-function-code --function-name $FN --zip-file fileb:///tmp/studio_api.zip >/dev/null
  aws lambda wait function-updated --function-name $FN
  aws lambda update-function-configuration --function-name $FN --environment "$ENVV" --timeout 240 --memory-size 1024 >/dev/null  # 🎨 a high-quality OpenAI picture can take ~1-2 minutes
  aws lambda wait function-updated --function-name $FN
  echo "   ✓ API updated"
else
  for i in 1 2 3 4 5 6; do
    if aws lambda create-function --function-name $FN --runtime python3.12 --handler studio_api.handler \
         --role $ROLE_ARN --zip-file fileb:///tmp/studio_api.zip --timeout 30 --memory-size 1024 \
         --environment "$ENVV" >/dev/null 2>/tmp/lambda_err.txt; then break; fi
    grep -q "cannot be assumed" /tmp/lambda_err.txt && { echo "   (waiting for the new role...)"; sleep 10; continue; }
    cat /tmp/lambda_err.txt; exit 1
  done
  aws lambda wait function-active --function-name $FN
  echo "   ✓ API made"
fi
FN_ARN=$(aws lambda get-function --function-name $FN --query Configuration.FunctionArn --output text)
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='hehulab-studio'].ApiId | [0]" --output text)
CORS='{"AllowOrigins":["https://staging.hehulab.org","https://hehulab.org","https://www.hehulab.org","http://localhost:3000"],"AllowMethods":["GET","POST","OPTIONS"],"AllowHeaders":["content-type","x-studio-key","authorization"],"MaxAge":600}'
if [ "$API_ID" = "None" ] || [ -z "$API_ID" ]; then
  API_ID=$(aws apigatewayv2 create-api --name hehulab-studio --protocol-type HTTP --target $FN_ARN \
            --cors-configuration "$CORS" --query ApiId --output text)
  aws lambda add-permission --function-name $FN --statement-id apigw-studio --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com --source-arn "arn:aws:execute-api:$REGION:$ACCOUNT:$API_ID/*" >/dev/null
  echo "   ✓ web address made"
else
  aws apigatewayv2 update-api --api-id $API_ID --cors-configuration "$CORS" >/dev/null
  echo "   ✓ web address kept"
fi
API=$(aws apigatewayv2 get-api --api-id $API_ID --query ApiEndpoint --output text)
echo "   🌐 $API"

echo "   ⏰ the health watch (new sign-ups, alerts, daily summary, Monday promo reports) every 5 minutes (and the \"your video is ready\" emails)..."
RULE_ARN=$(aws events put-rule --name hehulab-studio-watch --schedule-expression "rate(5 minutes)" \
  --description "HehuLab: sign-up emails, early warnings, daily summary, promo reports" --query RuleArn --output text)
aws lambda add-permission --function-name $FN --statement-id events-watch --action lambda:InvokeFunction \
  --principal events.amazonaws.com --source-arn "$RULE_ARN" >/dev/null 2>&1 || true
aws events put-targets --rule hehulab-studio-watch --targets "[{\"Id\":\"studio\",\"Arn\":\"$FN_ARN\",\"Input\":\"{\\\"hehu_watch\\\": true}\"}]" >/dev/null
echo "   ✓ every 5 minutes"

echo "   🎤 the AI presenter photos (from the GPU test of Dec 8)..."
SRC=s3://$B/training/v2/presenters_1208_1725/photos
for ID in rodas bilen tigre kunama somali; do
  for V in 1 2; do
    if ! aws s3 ls s3://$B/${P}presenters/src/${ID}_$V.jpg >/dev/null 2>&1; then
      aws s3 cp $SRC/${ID}_news_$V.jpg s3://$B/${P}presenters/src/${ID}_$V.jpg --only-show-errors 2>/dev/null && printf " ✓ ${ID}_$V" || printf " ✗ ${ID}_$V"
    fi
  done
done
echo; echo "   ✓ presenters ready (names and versions: Owner page → 🎤 Presenters)"

echo "   ⭐ first examples for the Studio home page (from our GPU tests; change them on the Owner page)..."
seed() {  # seed KIND S3KEY TITLE — only when the home page has no example of that kind yet
  if [ -n "$2" ] && ! aws s3 ls s3://$B/${P}samples/$1.mp4 >/dev/null 2>&1; then
    aws s3 cp "s3://$B/$2" s3://$B/${P}samples/$1.mp4 --only-show-errors && \
      echo "{\"title\":\"$3\"}" | aws s3 cp - s3://$B/${P}samples/$1.json --only-show-errors && printf " ✓ $1"
  fi
}
LTX=$(aws s3 ls s3://$B/training/v2/ --recursive | grep -E "ltx_test_.*\.mp4$" | awk '{print $4}')
seed movie "$(echo "$LTX" | grep -iE "camel" | head -1)" "A camel walking"
seed docu "$(echo "$LTX" | grep -iE "coffee|jebena" | head -1)" "The coffee ceremony"
seed news "$(aws s3 ls s3://$B/training/v2/ --recursive | grep -E "lipsync_test_.*rodas_.*talking\.mp4$" | sort | tail -1 | awk '{print $4}')" "Rodas reads the news"
echo; echo "   ✓ examples ready"

echo "6. Letting the website upload pictures (bucket CORS, your existing rules are kept)..."
python3 - "$B" <<'PYEOF'
import json, subprocess, sys
B = sys.argv[1]
r = subprocess.run(["aws", "s3api", "get-bucket-cors", "--bucket", B], capture_output=True, text=True)
rules = json.loads(r.stdout)["CORSRules"] if r.returncode == 0 and r.stdout.strip() else []
if any(x.get("ID") == "hehulab-studio" for x in rules):
    print("   ✓ already set")
else:
    rules.append({"ID": "hehulab-studio", "AllowedOrigins": ["https://staging.hehulab.org", "https://hehulab.org",
                  "https://www.hehulab.org", "http://localhost:3000"], "AllowedMethods": ["PUT", "GET"],
                  "AllowedHeaders": ["content-type"], "MaxAgeSeconds": 3000})
    subprocess.run(["aws", "s3api", "put-bucket-cors", "--bucket", B, "--cors-configuration",
                    json.dumps({"CORSRules": rules})], check=True)
    print(f"   ✓ added (kept {len(rules) - 1} existing rule(s))")
PYEOF

echo "7. Telling staging.hehulab.org where the Studio API is..."
# keep what is already in the file (for example the login settings from studio_auth.sh), only set "api"
aws s3 cp s3://$STAGE_BUCKET/studio-config.json /tmp/studio-config.json --only-show-errors 2>/dev/null || echo "{}" > /tmp/studio-config.json
python3 -c "import json,sys; f='/tmp/studio-config.json'; c=json.load(open(f)) if open(f).read().strip() else {}; c['api']=sys.argv[1]; json.dump(c,open(f,'w'))" "$API"
aws s3 cp /tmp/studio-config.json s3://$STAGE_BUCKET/studio-config.json --content-type application/json \
  --cache-control "max-age=60" --only-show-errors
aws cloudfront create-invalidation --distribution-id $CF --paths "/studio-config.json" >/dev/null
echo "   ✓ staging.hehulab.org/studio-config.json"

echo "8. Quick test..."
sleep 3
H=$(curl -s "$API/studio/health"); echo "   health: $H"
Q=$(curl -s -X POST "$API/studio/quote" -H "content-type: application/json" \
     -d '{"kind":"video","style":"movie","scenes":[{"text":"ሰላም","prompt":"a camel walking","seconds":60}]}')
echo "   price of a 1-minute movie: $Q" | cut -c1-160
A=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$API/studio/jobs" -H "content-type: application/json" -d '{}')
echo "   a job without the key is refused: HTTP $A (should be 401)"
rm -rf $W

echo
echo "✅ Studio server ready."
# 🔒 Dec 18 (Fik): never print the beta key — it ended up in chats every deploy. Only its last 4 letters show.
echo "   🔑 Studio beta key: saved in AWS (/hehulab/studio_key), ends in …${KEY: -4} (hidden on purpose)"
echo "   Next: bash ~/deploy_staging.sh   (puts the new Studio pages on staging), then open"
echo "         https://staging.hehulab.org/studio/create/"
