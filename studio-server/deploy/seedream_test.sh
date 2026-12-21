#!/bin/bash
# 🎨 Dec 21: draw ONE test picture with Seedream (about 5 cents) to prove the key, the model names and the settings work.
# Prints the model, the cost and a link to look at the picture (valid 1 hour). Changes nothing else.
R=us-east-1; B=hehulab-voices-data
KEY=$(aws ssm get-parameter --region $R --name /hehulab/openrouter_key --with-decryption --query Parameter.Value --output text 2>/dev/null)
[ -n "$KEY" ] || { echo "❌ No key in /hehulab/openrouter_key — run openrouter_key.sh first"; exit 1; }
echo "━━━ Credits ━━━"
curl -s https://openrouter.ai/api/v1/credits -H "Authorization: Bearer $KEY" | python3 -c '
import sys, json; d = json.load(sys.stdin).get("data") or {}
print("   💰 $", round((d.get("total_credits") or 0) - (d.get("total_usage") or 0), 2), "left")'
for M in bytedance-seed/seedream-5-0-pro bytedance-seed/seedream-5-0-lite; do
  echo; echo "━━━ $M ━━━"
  curl -s https://openrouter.ai/api/v1/images -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
    -H "HTTP-Referer: https://hehulab.org" -H "X-Title: HehuLab Studio" \
    -d "{\"model\":\"$M\",\"aspect_ratio\":\"3:2\",\"n\":1,\"prompt\":\"A soft watercolor children's picture-book illustration: a smiling golden Sun and a calm silver Moon standing beside a gentle river in an African village at sunset. Wide 16:9 scene. No text.\"}" \
    -o /tmp/sd.json
  python3 - "$M" <<'PY'
import sys, json, base64, urllib.request
m = sys.argv[1].split("/")[-1]
try:
    d = json.load(open("/tmp/sd.json"))
except Exception:
    print("   ❌ no answer"); sys.exit()
if d.get("error"):
    print("   ❌", str(d["error"])[:300]); sys.exit()
x = (d.get("data") or [{}])[0]
raw = base64.b64decode(x["b64_json"]) if x.get("b64_json") else urllib.request.urlopen(x["url"]).read() if x.get("url") else b""
if not raw:
    print("   ❌ no picture:", str(d)[:300]); sys.exit()
ext = "jpg" if raw[:3] == b"\xff\xd8\xff" else "png"
open(f"/tmp/{m}.{ext}", "wb").write(raw)
print(f"   ✅ picture {len(raw)//1024} KB ({ext}) · cost $", (d.get("usage") or {}).get("cost"))
print("FILE", f"/tmp/{m}.{ext}")
PY
done 2>&1 | tee /tmp/sd_out.txt | grep -v "^FILE"
for F in $(grep "^FILE" /tmp/sd_out.txt | cut -d' ' -f2); do
  N=$(basename $F)
  aws s3 cp $F s3://$B/studio/tests/$N --quiet && echo "   👀 $N: $(aws s3 presign s3://$B/studio/tests/$N --expires-in 3600)"
done
unset KEY
echo; echo "✅ Done. Open the 👀 links to see the pictures, and send Claude a screenshot."
