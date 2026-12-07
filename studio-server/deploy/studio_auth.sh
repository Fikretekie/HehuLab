#!/bin/bash
# 🔐 HehuLab — real accounts with AWS Cognito (email + password now, Google / Facebook / Apple later).
# Run:  bash ~/studio_auth.sh      Safe to run again: it finds what already exists and only adds what is missing.
# It makes: 1 user pool "hehulab-users" (the list of accounts), 2 a login domain, 3 a website app client,
#           4 tells staging.hehulab.org the login settings (in /studio-config.json), 5 prints the Google redirect URI.
set -e
REGION=us-east-1
POOL_NAME=hehulab-users
CLIENT_NAME=hehulab-web
STAGE_BUCKET=hehulab-kids-staging-807954077262
CF=E3JRTINVL61F2X
CALLBACKS="https://staging.hehulab.org/studio/login/ https://hehulab.org/studio/login/ https://www.hehulab.org/studio/login/ http://localhost:3000/studio/login/"
export AWS_DEFAULT_REGION=$REGION

echo "🔐 HehuLab accounts (AWS Cognito)"
echo "1. The user pool (the list of accounts)..."
POOL=$(aws cognito-idp list-user-pools --max-results 60 --query "UserPools[?Name=='$POOL_NAME'].Id | [0]" --output text)
if [ "$POOL" = "None" ] || [ -z "$POOL" ]; then
  POOL=$(aws cognito-idp create-user-pool --pool-name $POOL_NAME \
    --username-attributes email --auto-verified-attributes email \
    --policies 'PasswordPolicy={MinimumLength=8,RequireUppercase=false,RequireLowercase=true,RequireNumbers=true,RequireSymbols=false}' \
    --schema Name=name,AttributeDataType=String,Mutable=true,Required=false \
    --account-recovery-setting 'RecoveryMechanisms=[{Priority=1,Name=verified_email}]' \
    --verification-message-template 'DefaultEmailOption=CONFIRM_WITH_CODE,EmailSubject=Your HehuLab code,EmailMessage=Your HehuLab code is {####}' \
    --deletion-protection ACTIVE \
    --query UserPool.Id --output text)
  echo "   ✓ made $POOL"
else
  echo "   ✓ already there: $POOL"
fi

echo "2. The login domain (Google will send people back here)..."
DOMAIN=$(aws cognito-idp describe-user-pool --user-pool-id $POOL --query UserPool.Domain --output text)
if [ "$DOMAIN" = "None" ] || [ -z "$DOMAIN" ]; then
  for TRY in hehulab hehulab-login hehulab-login-$(aws sts get-caller-identity --query Account --output text | cut -c1-4); do
    if aws cognito-idp create-user-pool-domain --user-pool-id $POOL --domain $TRY >/dev/null 2>&1; then DOMAIN=$TRY; break; fi
  done
  [ -z "$DOMAIN" ] || [ "$DOMAIN" = "None" ] && { echo "   STOP: no login domain could be made. Send Claude a screenshot."; exit 1; }
  echo "   ✓ made $DOMAIN"
else
  echo "   ✓ already there: $DOMAIN"
fi
HOST="$DOMAIN.auth.$REGION.amazoncognito.com"

echo "3. The website app client..."
CLIENT=$(aws cognito-idp list-user-pool-clients --user-pool-id $POOL --max-results 60 \
  --query "UserPoolClients[?ClientName=='$CLIENT_NAME'].ClientId | [0]" --output text)
COMMON=(--explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_USER_SRP_AUTH ALLOW_REFRESH_TOKEN_AUTH
  --supported-identity-providers COGNITO --callback-urls $CALLBACKS --logout-urls $CALLBACKS
  --allowed-o-auth-flows code --allowed-o-auth-scopes openid email profile --allowed-o-auth-flows-user-pool-client
  --prevent-user-existence-errors ENABLED --refresh-token-validity 30)
if [ "$CLIENT" = "None" ] || [ -z "$CLIENT" ]; then
  CLIENT=$(aws cognito-idp create-user-pool-client --user-pool-id $POOL --client-name $CLIENT_NAME --no-generate-secret \
    "${COMMON[@]}" --query UserPoolClient.ClientId --output text)
  echo "   ✓ made $CLIENT"
else
  # keep the login buttons already switched on (Google later), only refresh the rest
  IDPS=$(aws cognito-idp describe-user-pool-client --user-pool-id $POOL --client-id $CLIENT \
    --query "UserPoolClient.SupportedIdentityProviders" --output text)
  aws cognito-idp update-user-pool-client --user-pool-id $POOL --client-id $CLIENT --client-name $CLIENT_NAME \
    --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_USER_SRP_AUTH ALLOW_REFRESH_TOKEN_AUTH \
    --supported-identity-providers $IDPS --callback-urls $CALLBACKS --logout-urls $CALLBACKS \
    --allowed-o-auth-flows code --allowed-o-auth-scopes openid email profile --allowed-o-auth-flows-user-pool-client \
    --prevent-user-existence-errors ENABLED --refresh-token-validity 30 >/dev/null
  echo "   ✓ already there: $CLIENT (settings refreshed)"
fi

echo "4. Telling staging.hehulab.org the login settings..."
aws s3 cp s3://$STAGE_BUCKET/studio-config.json /tmp/studio-config.json --only-show-errors 2>/dev/null || echo "{}" > /tmp/studio-config.json
python3 - "$POOL" "$CLIENT" "$HOST" "$REGION" <<'PY'
import json, sys
f = "/tmp/studio-config.json"
try:
    c = json.load(open(f))
except Exception:
    c = {}
c["auth"] = {"userPoolId": sys.argv[1], "clientId": sys.argv[2], "domain": sys.argv[3], "region": sys.argv[4]}
json.dump(c, open(f, "w"))
print("   " + json.dumps(c))
PY
aws s3 cp /tmp/studio-config.json s3://$STAGE_BUCKET/studio-config.json --content-type application/json \
  --cache-control "max-age=60" --only-show-errors
aws cloudfront create-invalidation --distribution-id $CF --paths "/studio-config.json" >/dev/null
echo "   ✓ staging.hehulab.org/studio-config.json"

echo "5. Quick test..."
COUNT=$(aws cognito-idp describe-user-pool --user-pool-id $POOL --query UserPool.EstimatedNumberOfUsers --output text)
echo "   accounts so far: $COUNT"
echo "   login page answers: HTTP $(curl -s -o /dev/null -w '%{http_code}' "https://$HOST/login?client_id=$CLIENT&response_type=code&scope=openid&redirect_uri=https://staging.hehulab.org/studio/login/") (should be 200)"

echo
echo "✅ Accounts are ready. Open https://staging.hehulab.org/studio/signup/ and make your own account."
echo "   📌 For Google later, this is the redirect URI (keep it):"
echo "      https://$HOST/oauth2/idpresponse"
