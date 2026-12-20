#!/bin/bash
# 🔍 Why a finished video is missing the look sync / AI motion / full text (Dec 20). Read-only, prints on screen.
# Usage: bash ~/ebed_check.sh 1219-171517-2e2db2
JID="${1:-1219-171517-2e2db2}"; B=hehulab-voices-data
aws s3 cp "s3://$B/studio/jobs/$JID/job.json" /tmp/ec_job.json --quiet || { echo "⚠️ no job.json"; exit; }
aws s3 cp "s3://$B/studio/jobs/$JID/status.json" /tmp/ec_st.json --quiet
aws s3 cp "s3://$B/studio/jobs/$JID/segs/index.json" /tmp/ec_idx.json --quiet 2>/dev/null || echo '{}' > /tmp/ec_idx.json
python3 - <<'PY'
import json
j = json.load(open("/tmp/ec_job.json")); s = json.load(open("/tmp/ec_st.json")); ix = json.load(open("/tmp/ec_idx.json"))
sc = j.get("scenes") or []
print("━━━ 1) The order ━━━")
print("  edit of another video (base):", j.get("base") or "no")
print("  🎨 look_sync:", j.get("look_sync") or "❌ NONE in this order")
print("  picture style:", j.get("look"), "| style:", j.get("style"), "| 4K:", j.get("uhd"))
ai = [i + 1 for i, x in enumerate(sc) if any(x.get(k) for k in ("ai", "motion", "ai_video", "anim"))]
print("  scenes:", len(sc), "| AI-motion scenes marked:", ai[:20] or "❌ none marked")
print("  scene keys used:", sorted({k for x in sc for k in x})[:40])
print("\n━━━ 2) Saved scene pieces ━━━")
p = ix.get("pieces") or []
print("  pieces:", len(p), "| partial:", ix.get("partial"), "| keys of a piece:", sorted(p[0]) if p else "-")
print("\n━━━ 3) Status ━━━")
for k in ("state", "message", "warnings", "uhd_note", "owner_error", "draw_note", "started", "tries"):
    if k in s: print(f"  {k}: {str(s[k])[:400]}")
PY
echo; echo "━━━ 4) Worker log about look / AI video / text ━━━"
aws s3 cp "s3://$B/studio/worker/log.txt" - 2>/dev/null | grep -a -i -E "look sync|color|refine|LTX|AI video|natten|♻️|uv sync|⚠️|Traceback" | tail -40
echo; echo "✅ Check done — nothing was changed. Copy everything above and send it to Claude."
