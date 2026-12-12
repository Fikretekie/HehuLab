#!/bin/bash
# 🔍 One Studio order: its status, the files it made, and the end of the GPU worker's log. Read-only.
# Usage:  bash ~/job_check.sh                      (the NEWEST order)
#         bash ~/job_check.sh 1212-153427-4b06c2   (one order)
JID="$1"; B=hehulab-voices-data
case "$JID" in ""|*X*|*x*)  # no number (or the X placeholder): take the newest order
  JID=$(aws s3 ls "s3://$B/studio/jobs/" | awk '{print $2}' | tr -d / | sort | tail -1)
  echo "🔎 Newest order: $JID";;
esac
echo "━━━ Status ━━━"
aws s3 cp "s3://$B/studio/jobs/$JID/status.json" - 2>/dev/null | python3 -c "
import json,sys
s=json.load(sys.stdin)
for k in ('state','status','step','progress','message','error','outputs','note','paid','updated'):
    if k in s: print(f'  {k}: {s[k]}')
print('  (other keys:', ', '.join(k for k in s if k not in ('state','status','step','progress','message','error','outputs','note','paid','updated'))[:300], ')')
" || echo "  ⚠️ no status.json for $JID"
echo; echo "━━━ Files in this order ━━━"
aws s3 ls "s3://$B/studio/jobs/$JID/" --recursive --human-readable | sed "s|studio/jobs/$JID/||" | tail -40
echo; echo "━━━ GPU worker log (lines about this order, last 40) ━━━"
aws s3 cp "s3://$B/studio/worker/log.txt" - 2>/dev/null | grep -i -E "$JID|error|Traceback|fail|ffmpeg|⚠️" | tail -40
echo; echo "✅ Check done — nothing was changed. Copy everything above and send it to Claude."
