#!/bin/bash
# 🎞️ Dec 27: save the free keys of the clip libraries (Pixabay, Pexels, DVIDS) safely in AWS (SSM, encrypted), then try each one.
# A key is typed hidden and never printed. Press Enter to skip a library. Run it again any time to add or change one.
R=us-east-1
for L in pixabay pexels dvids; do
  echo; echo "━━━ $L ━━━"
  echo "Paste your $L key and press Enter (nothing shows while you paste, that is normal). Only Enter = skip."
  read -rs -p "Key: " KEY </dev/tty; echo
  KEY=$(printf %s "$KEY" | tr -d '[:space:]')
  if [ -n "$KEY" ]; then
    aws ssm put-parameter --region $R --name /hehulab/${L}_key --type SecureString --value "$KEY" --overwrite >/dev/null && echo "   ✅ saved (encrypted)" || { echo "   ❌ could not save"; continue; }
  else
    KEY=$(aws ssm get-parameter --region $R --name /hehulab/${L}_key --with-decryption --query Parameter.Value --output text 2>/dev/null)
    [ -z "$KEY" ] && { echo "   skipped, no key saved"; continue; }
    echo "   skipped, the saved key stays"
  fi
  K="$KEY" L="$L" python3 - <<'P'
import json, os, urllib.parse as up, urllib.request as ur, urllib.error as ue
k, l, q = os.environ["K"], os.environ["L"], "Sudan"
u, h = {"pixabay": ("https://pixabay.com/api/videos/?" + up.urlencode({"key": k, "q": q, "video_type": "film"}), {}),
        "pexels": ("https://api.pexels.com/v1/videos/search?" + up.urlencode({"query": q}), {"Authorization": k}),
        "dvids": ("https://api.dvidshub.net/search?" + up.urlencode({"api_key": k, "q": q, "type": "video"}), {})}[l]
try:
    d = json.loads(ur.urlopen(ur.Request(u, headers={"User-Agent": "HehuLabStudio/1.0 (https://hehulab.org/)", "Accept": "application/json", **h}), timeout=20).read())
    n = d.get("totalHits") if l == "pixabay" else d.get("total_results") if l == "pexels" else (d.get("page_info") or {}).get("total_results")
    print(f"   ✅ the key works: {n} videos found for “{q}”")
except ue.HTTPError as e:
    print(f"   ❌ {l} answered {e.code}: the key is not accepted" if e.code in (400, 401, 403) else f"   ⚠️ {l} answered {e.code}, try again later")
except Exception as e:
    print("   ⚠️ no answer:", type(e).__name__)
P
  unset KEY
done
echo; echo "✅ Done. The keys are never shown here, so this screen is safe to send to Claude."
