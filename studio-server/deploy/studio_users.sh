#!/bin/bash
# 👥 HehuLab Studio accounts — see who signed up, and approve (or block) them. Prints on screen only.
#   bash ~/studio_users.sh                          -> the list of accounts
#   bash ~/studio_users.sh approve name@email.com   -> this account can make videos (before payments are on)
#   bash ~/studio_users.sh block name@email.com     -> this account cannot make videos
#   bash ~/studio_users.sh waiting name@email.com   -> back to the waiting list
set -e
STAGE_BUCKET=hehulab-kids-staging-807954077262
API=$(aws s3 cp s3://$STAGE_BUCKET/studio-config.json - | python3 -c "import json,sys; print(json.load(sys.stdin)['api'])")
KEY=$(aws ssm get-parameter --name /hehulab/studio_key --with-decryption --query Parameter.Value --output text)
ACTION=$1; EMAIL=$2
if [ -n "$ACTION" ]; then
  case "$ACTION" in approve) ST=approved;; block) ST=blocked;; waiting) ST=waiting;;
    *) echo "Use: approve, block or waiting"; exit 1;; esac
  [ -z "$EMAIL" ] && { echo "Please add the email, for example: bash ~/studio_users.sh approve name@email.com"; exit 1; }
  OUT=$(curl -s -X POST "$API/studio/admin/users" -H "x-studio-key: $KEY" -H "content-type: application/json" \
        -d "{\"email\":\"$EMAIL\",\"status\":\"$ST\"}")
else
  OUT=$(curl -s "$API/studio/admin/users" -H "x-studio-key: $KEY")
fi
echo "$OUT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
if 'error' in d: print('   ⚠️ ', d['error']); sys.exit()
if d.get('changed'): print('   ✓ ' + d['changed']['email'] + ' is now ' + d['changed']['status']); print()
icon = {'approved': '✅', 'waiting': '⏳', 'blocked': '⛔'}
print('👥 Studio accounts (%d)' % len(d['users']))
for u in d['users']:
    print('   %s %-10s %-32s %-20s %s' % (icon.get(u['status'], '?'), u['status'], u['email'], (u.get('name') or '')[:20], (u.get('created') or '')[:10]))
"
