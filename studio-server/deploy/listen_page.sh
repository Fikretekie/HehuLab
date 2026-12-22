#!/bin/bash
# 🎧 HehuLab — a simple listening page for test voices (Fik, Dec 21: the long S3 links didn't open).
# Copies the MP3s of one job to staging.hehulab.org/listen/<job>/ and makes a page with a ▶️ player for each.
# Run:  bash ~/listen_page.sh 1222-005151-b1bc6b
set -e
JOB=${1:?give the order number, e.g. 1222-005151-b1bc6b}
SRC=hehulab-voices-data
SITE=hehulab-kids-staging-807954077262
echo "🎧 Making the listening page for $JOB..."
mkdir -p /tmp/listen_$JOB && cd /tmp/listen_$JOB
aws s3 cp s3://$SRC/studio/jobs/$JOB/out/ . --recursive --exclude "*" --include "*.mp3" --only-show-errors
python3 - "$JOB" <<'PY'
import os, sys
job = sys.argv[1]
files = sorted(f for f in os.listdir(".") if f.endswith(".mp3"))
files.sort(key=lambda f: (0 if "mix" in f else 1, f))
rows = "\n".join(f'<div class="r"><b>{f[:-4].replace("blend_", "").replace("_", " · ")}</b><audio controls preload="none" src="{f}"></audio></div>' for f in files)
open("index.html", "w").write(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HehuLab test voices</title><style>body{{font-family:sans-serif;background:#0b1a33;color:#fff;max-width:720px;margin:30px auto;padding:0 16px}}
.r{{background:#13284d;border-radius:14px;padding:14px;margin:10px 0}}audio{{width:100%;margin-top:8px}}</style>
<h1>🎧 HehuLab test voices</h1><p>Order {job} · ⭐ the Mix ones first</p>{rows}""")
print(f"   ✓ {len(files)} voices")
PY
aws s3 cp . s3://$SITE/listen/$JOB/ --recursive --exclude "*" --include "*.mp3" --content-type audio/mpeg --only-show-errors
aws s3 cp index.html s3://$SITE/listen/$JOB/index.html --content-type "text/html; charset=utf-8" --only-show-errors
echo
echo "✅ Open this page and press ▶️:"
echo "   https://staging.hehulab.org/listen/$JOB/index.html"
