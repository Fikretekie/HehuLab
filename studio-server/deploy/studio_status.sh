#!/bin/bash
# 🔎 HehuLab Studio check: drafts, today's photos, orders and the GPU — printed on screen (nothing is changed).
# Run:  bash ~/studio_status.sh
B=hehulab-voices-data
P=studio
TODAY=$(date -u +%Y%m%d)
echo "━━━ 📝 Saved drafts (unfinished videos) ━━━"
for k in $(aws s3 ls s3://$B/$P/users/ --recursive | awk '/draft.json$/{print $4}'); do
  aws s3 cp "s3://$B/$k" - 2>/dev/null | python3 -c '
import json, sys
d = json.load(sys.stdin)
sc = d.get("scenes") or []
kind, title = d.get("kind"), (d.get("title") or "(no title)")[:50]
step, saved = d.get("step", 0) + 1, (d.get("saved") or "?")[:19].replace("T", " ")
moving, photos = sum(1 for s in sc if s.get("motion")), len(d.get("pics") or [])
logo = "yes" if d.get("logo") else "no"
print(f"  • {kind} · {title} · step {step}")
print(f"    {len(sc)} scenes · {moving} with AI motion · {photos} photos saved · logo: {logo}")
print(f"    saved at {saved} (UTC)")
'
done
echo
echo "━━━ 🚀 Is today's deploy live? ━━━"
T=$(aws lambda get-function-configuration --function-name hehulab-studio-api --query Timeout --output text 2>/dev/null)
[ "$T" = "240" ] && echo "  ✅ yes — the server has today's picture previews (Dec 17)" || echo "  ⚠️ not yet (server timeout $T) — run: bash ~/go.sh"
echo
echo "━━━ 🖼️ Photos uploaded today ($TODAY) ━━━"
N=$(aws s3 ls s3://$B/$P/uploads/ | grep -c "$TODAY-")
echo "  $N photo(s)"
echo
echo "━━━ 🎞️ Orders ━━━"
J=$(aws s3 ls s3://$B/$P/jobs/ | awk '{print $2}' | tr -d / | tail -5)
if [ -z "$J" ]; then echo "  No orders yet."; fi
for j in $J; do
  aws s3 cp "s3://$B/$P/jobs/$j/status.json" - 2>/dev/null | python3 -c "
import json, sys
s = json.load(sys.stdin)
print(f'  • $j · {s.get(\"status\")} · {s.get(\"progress\", 0)}% · {s.get(\"message\", \"\")[:80]}')
"
done
echo
echo "━━━ 🖥️ GPU machine ━━━"
aws ec2 describe-instances --filters "Name=tag:Name,Values=hehu-studio-worker" "Name=instance-state-name,Values=pending,running,stopping" \
  --query "Reservations[].Instances[].[InstanceType,State.Name,LaunchTime]" --output text | sed 's/^/  /' | grep . || echo "  off (it starts when someone orders or picks pictures)"
echo
echo "✅ Check done — nothing was changed."
