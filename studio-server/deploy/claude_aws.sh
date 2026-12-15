#!/bin/bash
# ✍️ AI writer through "Claude Platform on AWS" (Dec 15): Anthropic's own API, paid on the AWS bill, no key.
# Before: AWS console → Claude Platform on AWS → Get started (activate) → Workspaces → copy the workspace ID.
# Does: 1) saves the workspace ID in SSM  2) one small test call  3) go.sh (server permission + new code)
REGION=us-east-1
echo "━━━ 1/3 Workspace ID ━━━"
read -r -p "   Paste the workspace ID (from Claude Platform on AWS → Workspaces), then Enter: " WS </dev/tty
WS=$(echo "$WS" | tr -d '[:space:]')
[ -z "$WS" ] && { echo "   ❌ nothing pasted"; exit 1; }
aws ssm put-parameter --region $REGION --name /hehulab/claude_workspace --type SecureString --value "$WS" --overwrite >/dev/null \
  && echo "   ✓ saved in /hehulab/claude_workspace"
echo
echo "━━━ 2/3 Test: one small question to Claude on AWS ━━━"
python3 - "$WS" <<'PY'
import json, sys, time, urllib.request, urllib.error
import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
ws, region = sys.argv[1], "us-east-1"
url = f"https://aws-external-anthropic.{region}.api.aws/v1/messages"
body = json.dumps({"model": "claude-sonnet-5-5", "max_tokens": 200,
                   "messages": [{"role": "user", "content": "Write one warm sentence in Tigrinya welcoming a child."}]})
rq = AWSRequest(method="POST", url=url, data=body, headers={"content-type": "application/json",
                "anthropic-version": "2023-06-01", "anthropic-workspace-id": ws})
SigV4Auth(boto3.Session().get_credentials().get_frozen_credentials(), "aws-external-anthropic", region).add_auth(rq)
t = time.time()
try:
    with urllib.request.urlopen(urllib.request.Request(url, data=body.encode(), method="POST", headers=dict(rq.headers.items())), timeout=40) as r:
        out = json.load(r)
    print(f"   ✅ answered in {time.time() - t:.0f} s:", "".join(b.get("text", "") for b in out.get("content", [])))
except urllib.error.HTTPError as e:
    print("   ❌", e.code, e.read().decode(errors="ignore")[:300]); sys.exit(1)
except Exception as e:
    print("   ❌", str(e)[:300]); sys.exit(1)
PY
[ $? -ne 0 ] && { echo; echo "📸 Send Claude a screenshot of this."; exit 1; }
echo
echo "━━━ 3/3 Updating the Studio server (permission + new code) ━━━"
bash ~/go.sh
echo
echo "✅ Done. Try ✍️ Write it on https://staging.hehulab.org/studio/create/"
