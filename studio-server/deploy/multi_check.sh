#!/bin/bash
# 🌍 HehuLab — how did the Somali + Swahili run go? (Dec 13, 2026) Read-only. Prints listen links (work 1 hour).
# Run: bash ~/multi_check.sh
B=hehulab-voices-data
for JID in 1213-194928-77a1d3 1213-201855-0a7c86 1213-201856-2ee0f6; do
  aws s3 cp "s3://$B/studio/jobs/$JID/status.json" - 2>/dev/null | JID=$JID python3 -c "
import json,os,sys
s=json.load(sys.stdin)
name={'1213-194928-77a1d3':'📥 Somali download','1213-201855-0a7c86':'📥 Swahili download','1213-201856-2ee0f6':'🏋️ Training (4 languages)'}[os.environ['JID']]
print(f\"\n━━━ {name} ━━━\n  {s.get('status')} · {s.get('progress','')}% · {s.get('message','')}\")
if s.get('error'): print('  ❌', str(s['error'])[:300])
for l in s.get('report',[]):
    if l.startswith('REPORT '): r=json.loads(l[7:]); print(f\"  kept {r['kept']} clips · {r['hours']} hours · left out {r['left_out']}\")
" || echo "  ⚠️ no status for $JID"
done
echo; echo "━━━ 🎧 Listen (click; links work 1 hour) ━━━"
for k in $(aws s3 ls "s3://$B/studio/jobs/1213-201856-2ee0f6/out/" | awk '{print $4}'); do
  echo "  ▶️ $k"; echo "     $(aws s3 presign s3://$B/studio/jobs/1213-201856-2ee0f6/out/$k --expires-in 3600)"
done
echo; echo "━━━ GPU log (last lines about training) ━━━"
aws s3 cp "s3://$B/studio/worker/log.txt" - 2>/dev/null | grep -E "🌍|1213-2018|RESULT|clear|Traceback|Error|⚠️" | tail -15
echo; echo "✅ Done — nothing was changed. Copy everything above (cut the listen links) and send it to Claude."
