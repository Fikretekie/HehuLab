#!/bin/bash
# 🔎 Is the newest push (Short + thumbnails + same logo) live, and how is my last video? Checks only — it changes nothing and costs nothing.
STAGE=hehulab-kids-staging-807954077262; B=hehulab-voices-data; FN=hehulab-studio-api
RAW=https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server
T=$(mktemp -d); BAD=0
ok()  { echo "   ✅ $1"; }
bad() { echo "   ❌ $1"; BAD=$((BAD+1)); }
echo "🔎 Checking the newest push..."

echo "1/5 Website"
has() { # page, words that only the new page has, what it is
  aws s3 cp "s3://$STAGE/$1" $T/i.html --quiet; rm -rf $T/js; mkdir -p $T/js
  for f in $(grep -oE '_next/static/chunks/[^"\\]+\.js' $T/i.html 2>/dev/null | sort -u); do aws s3 cp "s3://$STAGE/$f" $T/js/ --quiet; done
  grep -rq "$2" $T/js && ok "$3" || bad "$3 — not on the website yet"
}
has studio/create/index.html "as last time" "one question for the same logo and intro"
has studio/create/index.html "Your professional ad" "the ad maker"
has studio/create/index.html "type any number" "growing scene numbers (10, 25, 50, 100)"
has studio/video/index.html "TikTok / Facebook copy" "the TikTok / Facebook copy on the video page"
has studio/video/index.html "Your 30-second Short" "the place for your Short on the video page"

echo "2/5 Video machine programs (same as GitHub?)"
for f in worker.py promo.py gfx_motion.py share.py avatar_job.py ad_film.py ad_page.py world_map.py scene3d_map.py scene3d_city.py; do
  curl -fsSL $RAW/worker/$f -o $T/g_$f; rm -f $T/s_$f; aws s3 cp s3://$B/studio/worker/$f $T/s_$f --quiet 2>/dev/null
  if [ ! -s $T/g_$f ]; then bad "$f — GitHub did not answer, run this check again"; elif cmp -s $T/g_$f $T/s_$f; then ok "$f is the newest"; else bad "$f is old or missing"; fi
done

echo "3/5 Server program"
curl -fsSL $RAW/api/studio_api.py -o $T/g_api.py
curl -fsS "$(aws lambda get-function --function-name $FN --query Code.Location --output text 2>/dev/null)" -o $T/fn.zip 2>/dev/null
mkdir -p $T/fn; unzip -qo $T/fn.zip -d $T/fn 2>/dev/null
cmp -s $T/g_api.py "$(find $T/fn -name studio_api.py | head -1)" && ok "the server is the newest" || bad "the server is old"

echo "4/5 Is a video machine on now?"
M=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=pending,running" "Name=tag:Name,Values=hehu-studio-worker" --query 'Reservations[].Instances[].[InstanceId,InstanceType,LaunchTime]' --output text 2>/dev/null)
[ -n "$M" ] && echo "   🟡 yes: $M" || echo "   ⚪ no — the next video starts a fresh machine with the newest program"
for K in $(aws s3 ls s3://$B/studio/worker/on/ 2>/dev/null | awk '{print $4}'); do  # 👥 who does what (GPU sharing)
  aws s3 cp s3://$B/studio/worker/on/$K $T/on.json --quiet 2>/dev/null && python3 - "$K" $T/on.json <<'PY'
import json, sys, time
x = json.load(open(sys.argv[2])); ago = time.time() - float(x.get("at", 0))
if ago < 150: print(f"      👥 {sys.argv[1][:-5]}: " + (f"makes {x['job']}" if x.get("job") else f"helps {x['helps']}" if x.get("helps") else "free"))
PY
done

echo "5/5 Your last 3 orders"
for J in $(aws s3 ls s3://$B/studio/jobs/ | awk '{print $2}' | tr -d / | sort | tail -3); do
  aws s3 cp s3://$B/studio/jobs/$J/status.json $T/st.json --quiet 2>/dev/null || continue
  rm -f $T/jb.json; aws s3 cp s3://$B/studio/jobs/$J/job.json $T/jb.json --quiet 2>/dev/null
  python3 - "$J" $T/st.json $T/jb.json <<'PY'
import json, sys
def load(p):
    try: return json.load(open(p))
    except Exception: return {}
j, st, jb = sys.argv[1], load(sys.argv[2]), load(sys.argv[3])
names = [str(k).rsplit("/", 1)[-1] for k in st.get("outputs") or []]
icon = {"done": "✅", "failed": "❌"}.get(st.get("status"), "⏳")
print(f"   {icon} {j} · {jb.get('style') or jb.get('kind') or ''} · {str(jb.get('title') or '')[:45]}")
print(f"      {st.get('status')} {st.get('progress') or ''}% · {str(st.get('message') or '')[:200]}")
if st.get("status") == "done":
    print(f"      files: {', '.join(names)}")
if st.get("status") == "failed":
    print("      why:", str(st.get("owner_error") or st.get("error") or "")[-300:])
PY
done
rm -rf $T
echo
if [ $BAD = 0 ]; then echo "🎉 DONE — the newest push is live."
else echo "🔴 $BAD part(s) are not live yet → run: bash ~/go.sh"; fi
