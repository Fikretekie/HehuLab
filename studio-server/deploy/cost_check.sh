#!/bin/bash
# 💲 Dec 24 (Fik: "how much did my animation cost me, and what would a customer pay?"): the last orders with
# the customer price and OUR cost (GPU + AI pictures + AI video), newest first. Read-only.
# Usage:  bash ~/cost_check.sh          (last 8 orders)
#         bash ~/cost_check.sh anim     (only one kind: anim, docu, movie, news, ad, series, voice)
B=hehulab-voices-data; WANT="$1"
echo "💲 Orders — customer price vs our cost (newest first)"
printf "%-20s %-8s %-32s %9s %9s %9s\n" "order" "kind" "title" "customer" "our cost" "profit"
for JID in $(aws s3 ls "s3://$B/studio/jobs/" | awk '{print $2}' | tr -d / | sort -r | head -40); do
  aws s3 cp "s3://$B/studio/jobs/$JID/job.json" - 2>/dev/null | python3 -c "
import json,sys
j=json.load(sys.stdin); q=j.get('quote') or {}
k=j.get('style') or q.get('style') or '?'
want='$WANT'
if want and k!=want: sys.exit(1)
p=float(q.get('price_usd') or 0); c=float(q.get('cost_usd') or 0)
print(f\"{'$JID':<20} {k:<8} {(j.get('title') or '')[:32]:<32} {'\$'+format(p,'.2f'):>9} {'\$'+format(c,'.2f'):>9} {'\$'+format(p-c,'.2f'):>9}\")
" && N=$((N+1))
  [ "${N:-0}" -ge 8 ] && break
done
echo
echo "👑 As the owner you pay only OUR cost. 'our cost' = GPU time + AI pictures + AI video clips (estimate made at the order)."
echo "✅ Done — nothing was changed."
