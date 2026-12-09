#!/bin/bash
# 🔑 Switch on "Continue with Google" (or Facebook, or Apple) for HehuLab accounts.
#   bash ~/studio_social.sh google      bash ~/studio_social.sh facebook      bash ~/studio_social.sh apple
# Before: make the login key at Google (or Facebook) with this redirect URI (studio_auth.sh printed it):
#   https://hehulab.auth.us-east-1.amazoncognito.com/oauth2/idpresponse
# The script asks for the Client ID and the Client secret (the secret stays hidden), adds them to Cognito,
# switches the button on and tells staging.hehulab.org. Safe to run again (it updates).
set -e
export AWS_DEFAULT_REGION=us-east-1
POOL_NAME=hehulab-users
CLIENT_NAME=hehulab-web
STAGE_BUCKET=hehulab-kids-staging-807954077262
CF=E3JRTINVL61F2X
case "$1" in
  google) PROV=Google; TYPE=Google; SCOPES="openid email profile";;
  facebook) PROV=Facebook; TYPE=Facebook; SCOPES="public_profile,email";;
  apple) PROV=SignInWithApple; TYPE=SignInWithApple; SCOPES="name email";;
  *) echo "Use: bash ~/studio_social.sh google   (or facebook, or apple)"; exit 1;;
esac
POOL=$(aws cognito-idp list-user-pools --max-results 60 --query "UserPools[?Name=='$POOL_NAME'].Id | [0]" --output text)
[ "$POOL" = "None" ] && { echo "STOP: run bash ~/studio_auth.sh first."; exit 1; }
CLIENT=$(aws cognito-idp list-user-pool-clients --user-pool-id $POOL --max-results 60 \
  --query "UserPoolClients[?ClientName=='$CLIENT_NAME'].ClientId | [0]" --output text)
DOMAIN=$(aws cognito-idp describe-user-pool --user-pool-id $POOL --query UserPool.Domain --output text)
echo "🔑 $PROV login for HehuLab"
echo "   (redirect URI to put at $PROV: https://$DOMAIN.auth.us-east-1.amazoncognito.com/oauth2/idpresponse)"
echo
if [ "$PROV" = "SignInWithApple" ]; then
  # Apple: Services ID + Team ID + Key ID + the private key (.p8 file, pasted; it stays on this screen only)
  read -rp "1. Paste the Apple Services ID (e.g. org.hehulab.signin) and press Enter: " CID
  read -rp "2. Paste your Apple Team ID (10 letters/numbers, top right in Apple Developer) and press Enter: " TEAM
  read -rp "3. Paste the Key ID of the Sign in with Apple key and press Enter: " KEYID
  echo "4. Open the .p8 key file in Notepad, copy ALL of it (from -----BEGIN to END PRIVATE KEY-----), paste here:"
  CSEC=""
  while IFS= read -r line; do CSEC="$CSEC$line"$'\n'; [[ "$line" == *"END PRIVATE KEY"* ]] && break; done
  [ -n "$CID" ] && [ -n "$TEAM" ] && [ -n "$KEYID" ] && [[ "$CSEC" == *"BEGIN PRIVATE KEY"* ]] || { echo "STOP: all 4 are needed."; exit 1; }
  clear  # the key leaves the screen
  echo "   ✓ got the Services ID, Team ID, Key ID and the key"
else
  read -rp "1. Paste the $PROV Client ID (App ID) and press Enter: " CID
  read -rsp "2. Paste the $PROV Client secret (App secret, stays hidden) and press Enter: " CSEC; echo
  [ -n "$CID" ] && [ -n "$CSEC" ] || { echo "STOP: both are needed."; exit 1; }
  TEAM=""; KEYID=""
fi

python3 - "$POOL" "$CLIENT" "$PROV" "$TYPE" "$SCOPES" "$CID" "$CSEC" "$TEAM" "$KEYID" <<'PY'
import json, subprocess, sys
pool, client, prov, typ, scopes, cid, csec, team, keyid = sys.argv[1:10]
def aws(*a, ok=False):
    r = subprocess.run(["aws", *a], capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit("   STOP: " + r.stderr.strip()[-300:])
    return r
if typ == "SignInWithApple":
    details = json.dumps({"client_id": cid, "team_id": team, "key_id": keyid, "private_key": csec.strip(), "authorize_scopes": scopes})
    mapping = json.dumps({"email": "email", "name": "firstName", "username": "sub"})
else:
    details = json.dumps({"client_id": cid, "client_secret": csec, "authorize_scopes": scopes})
    mapping = json.dumps({"email": "email", "name": "name", "username": "sub" if typ == "Google" else "id"})
if aws("cognito-idp", "describe-identity-provider", "--user-pool-id", pool, "--provider-name", prov, ok=True).returncode:
    aws("cognito-idp", "create-identity-provider", "--user-pool-id", pool, "--provider-name", prov, "--provider-type", typ,
        "--provider-details", details, "--attribute-mapping", mapping)
    print(f"   ✓ {prov} added to the accounts")
else:
    aws("cognito-idp", "update-identity-provider", "--user-pool-id", pool, "--provider-name", prov,
        "--provider-details", details, "--attribute-mapping", mapping)
    print(f"   ✓ {prov} updated")
# switch it on for the website (an update must repeat every setting, so we copy them all)
c = json.loads(aws("cognito-idp", "describe-user-pool-client", "--user-pool-id", pool, "--client-id", client).stdout)["UserPoolClient"]
keep = ["UserPoolId", "ClientId", "ClientName", "RefreshTokenValidity", "AccessTokenValidity", "IdTokenValidity",
        "TokenValidityUnits", "ReadAttributes", "WriteAttributes", "ExplicitAuthFlows", "SupportedIdentityProviders",
        "CallbackURLs", "LogoutURLs", "DefaultRedirectURI", "AllowedOAuthFlows", "AllowedOAuthScopes",
        "AllowedOAuthFlowsUserPoolClient", "PreventUserExistenceErrors", "EnableTokenRevocation", "AuthSessionValidity"]
upd = {k: c[k] for k in keep if k in c}
idps = set(upd.get("SupportedIdentityProviders", [])) | {"COGNITO", prov}
upd["SupportedIdentityProviders"] = sorted(idps)
json.dump(upd, open("/tmp/client.json", "w"))
aws("cognito-idp", "update-user-pool-client", "--cli-input-json", "file:///tmp/client.json")
print("   ✓ the website may use: " + ", ".join(sorted(idps)))
PY
rm -f /tmp/client.json; unset CSEC TEAM KEYID

aws s3 cp s3://$STAGE_BUCKET/studio-config.json /tmp/studio-config.json --only-show-errors
python3 - "$PROV" <<'PY'
import json, sys
f = "/tmp/studio-config.json"; c = json.load(open(f))
p = set(c.setdefault("auth", {}).get("providers", [])); p.add(sys.argv[1]); c["auth"]["providers"] = sorted(p)
json.dump(c, open(f, "w")); print("   ✓ buttons switched on: " + ", ".join(c["auth"]["providers"]))
PY
aws s3 cp /tmp/studio-config.json s3://$STAGE_BUCKET/studio-config.json --content-type application/json \
  --cache-control "max-age=60" --only-show-errors
aws cloudfront create-invalidation --distribution-id $CF --paths "/studio-config.json" >/dev/null
echo
echo "✅ Done. Open https://staging.hehulab.org/studio/login/ and press “Continue with ${1^}”."
