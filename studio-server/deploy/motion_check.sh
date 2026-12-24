#!/bin/bash
# 🎥 Dec 24 (Fik: "I picked 4 AI videos but only 2 moved"): how many scenes of an order asked for AI video, which ones,
# and what the GPU log says about the AI clips. Read-only.
# Usage:  bash ~/motion_check.sh                       (the NEWEST order)
#         bash ~/motion_check.sh 1224-054605-6de78e    (one order)
JID="$1"; B=hehulab-voices-data
[ -z "$JID" ] && JID=$(aws s3 ls "s3://$B/studio/jobs/" | awk '{print $2}' | tr -d / | sort | tail -1)
echo "🎥 Order: $JID"
aws s3 cp "s3://$B/studio/jobs/$JID/job.json" - 2>/dev/null | python3 -c "
import json,sys
j=json.load(sys.stdin); sc=j.get('scenes') or []
mv=[i+1 for i,s in enumerate(sc) if s.get('motion')]
real=[i+1 for i,s in enumerate(sc) if 'real-' in str(s.get('image') or '')]
print(f'   scenes: {len(sc)} · asked for AI video: {len(mv)} → scenes {mv}')
print(f'   real photos (never moved): {real}')
" || echo "   ⚠️ no job.json"
echo "━━━ GPU log about AI clips ━━━"
aws s3 cp "s3://$B/studio/worker/log.txt" - 2>/dev/null | awk -v id="$JID" 'index($0,id){on=1} on' | grep -E "motion|clip|LTX|🎥|AI video" | head -30
echo; echo "✅ Done — nothing was changed. Copy everything above and send it to Claude."
