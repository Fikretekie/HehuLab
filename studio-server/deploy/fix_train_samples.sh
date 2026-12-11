#!/bin/bash
# 🔧 Puts a finished training order's old/new samples into its own Studio folder,
#    so the "Download" buttons on its page work (the website may only read studio/…).
# Usage:  bash ~/fix_train_samples.sh 1211-033939-8551a0
set -e
JID="${1:-1211-033939-8551a0}"
B=hehulab-voices-data
echo "🔧 Order $JID"
for n in old new; do
  echo "   copying sample_${n}_model.mp3 ..."
  aws s3 cp "s3://$B/training/v3/studio/sample_${n}_model.mp3" "s3://$B/studio/jobs/$JID/out/sample_${n}_model.mp3" --only-show-errors
done
python3 - "$JID" <<'PY'
import json, sys, boto3
jid, b = sys.argv[1], "hehulab-voices-data"
s3, key = boto3.client("s3"), f"studio/jobs/{sys.argv[1]}/status.json"
st = json.loads(s3.get_object(Bucket=b, Key=key)["Body"].read())
st["outputs"] = [f"studio/jobs/{jid}/out/sample_old_model.mp3", f"studio/jobs/{jid}/out/sample_new_model.mp3"]
s3.put_object(Bucket=b, Key=key, Body=json.dumps(st, ensure_ascii=False).encode(), ContentType="application/json")
print("✅ Done. Open the order page again and press Ctrl + F5:")
print(f"   https://staging.hehulab.org/studio/video/?id={jid}")
PY
