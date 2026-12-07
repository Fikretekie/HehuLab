#!/bin/bash
# 📧 Make the account emails (the 6-number code, "forgot password") come from HehuLab <no-reply@hehulab.org>
# through Amazon SES, with a nicer HehuLab look — instead of Amazon's default sender (about 50 a day).
#   bash ~/studio_email.sh       Safe to run again. Needs: ses_hehulab.sh done (hehulab.org verified).
# Changing a Cognito user pool means sending ALL its settings back, so the script copies every current setting
# and changes only the email ones.
set -e
export AWS_DEFAULT_REGION=us-east-1
POOL_NAME=hehulab-users
ACC=$(aws sts get-caller-identity --query Account --output text)
echo "📧 Account emails from no-reply@hehulab.org"
V=$(aws sesv2 get-email-identity --email-identity hehulab.org --query VerifiedForSendingStatus --output text 2>/dev/null || echo False)
[ "$V" = "True" ] || { echo "   STOP: hehulab.org is not verified in SES yet. Run bash ~/ses_hehulab.sh first."; exit 1; }
POOL=$(aws cognito-idp list-user-pools --max-results 60 --query "UserPools[?Name=='$POOL_NAME'].Id | [0]" --output text)
[ "$POOL" = "None" ] && { echo "   STOP: run bash ~/studio_auth.sh first."; exit 1; }
echo "1. Letting Cognito use SES..."
aws iam create-service-linked-role --aws-service-name email.cognito-idp.amazonaws.com >/dev/null 2>&1 && echo "   ✓ made" || echo "   ✓ already allowed"
echo "2. Updating the user pool $POOL (all other settings are kept)..."
aws cognito-idp describe-user-pool --user-pool-id $POOL --output json > /tmp/pool.json
python3 - "$POOL" "$ACC" <<'PY'
import json, sys
pool, acc = sys.argv[1:3]
p = json.load(open("/tmp/pool.json"))["UserPool"]
keep = ["Policies", "DeletionProtection", "LambdaConfig", "AutoVerifiedAttributes", "SmsAuthenticationMessage",
        "UserAttributeUpdateSettings", "MfaConfiguration", "DeviceConfiguration", "SmsConfiguration", "UserPoolTags",
        "AdminCreateUserConfig", "UserPoolAddOns", "AccountRecoverySetting", "PoolName", "UserPoolTier"]
u = {k: p[k] for k in keep if k in p and p[k] not in (None, {}, [])}
u["UserPoolId"] = pool
u["EmailConfiguration"] = {"EmailSendingAccount": "DEVELOPER", "From": "HehuLab <no-reply@hehulab.org>",
                           "SourceArn": f"arn:aws:ses:us-east-1:{acc}:identity/hehulab.org"}
msg = ("<div style=\"font-family:Arial,sans-serif;color:#102542;max-width:520px;margin:auto;padding:24px\">"
       "<p style=\"font-size:22px;font-weight:800;color:#1760CF;margin:0 0 16px\">HehuLab</p>"
       "<p style=\"font-size:16px\">Selam! ሰላም! Your HehuLab code is:</p>"
       "<p style=\"font-size:32px;font-weight:800;letter-spacing:8px;margin:12px 0\">{####}</p>"
       "<p>Type it on the HehuLab page. It works for 24 hours.</p>"
       "<p style=\"color:#4D5E78;font-size:12px;margin-top:24px\">If you did not ask for this, you can ignore this email. · hehulab.org</p></div>")
u["VerificationMessageTemplate"] = {"DefaultEmailOption": "CONFIRM_WITH_CODE", "EmailSubject": "Your HehuLab code", "EmailMessage": msg}
json.dump(u, open("/tmp/pool_update.json", "w"))
print("   keeping: " + ", ".join(k for k in u if k not in ("UserPoolId", "EmailConfiguration", "VerificationMessageTemplate")))
PY
aws cognito-idp update-user-pool --cli-input-json file:///tmp/pool_update.json
rm -f /tmp/pool.json /tmp/pool_update.json
echo "   ✓ updated"
echo "3. Check..."
aws cognito-idp describe-user-pool --user-pool-id $POOL --query 'UserPool.{sender:EmailConfiguration.From, how:EmailConfiguration.EmailSendingAccount, subject:VerificationMessageTemplate.EmailSubject, users:EstimatedNumberOfUsers}' --output table
echo
echo "✅ Done. Test: on https://staging.hehulab.org/studio/login/ press “Forgot password?” — the code now comes from HehuLab."
