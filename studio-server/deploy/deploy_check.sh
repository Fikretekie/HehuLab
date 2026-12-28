#!/bin/bash
# 🔎 Is the newest version really on the website? It only READS and compares; it changes nothing and costs nothing.
#   bash ~/deploy_check.sh
BRANCH=${1:-studio-v1}
B=hehulab-voices-data
SITE=hehulab-kids-staging-807954077262
FN=hehulab-studio-api
RAW=https://raw.githubusercontent.com/Fikretekie/HehuLab/$BRANCH
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
OLD=0; UNK=0
same() {  # name, file from GitHub, file from AWS
  if [ ! -s "$2" ] || [ ! -s "$3" ]; then echo "   ⚠️  $1: could not be read"; UNK=1
  elif cmp -s "$2" "$3"; then echo "   ✅ $1: newest version"
  else echo "   ❌ $1: still an older version"; OLD=1; fi
}
echo "🔎 Comparing GitHub ($BRANCH) with what is live..."
echo "1/3 Website"
curl -fsSL "$RAW/public/ad/film.html" -o $T/film_new
aws s3 cp s3://$SITE/ad/film.html $T/film_live --only-show-errors
same "Ad preview page" $T/film_new $T/film_live
mkdir -p $T/js
aws s3 cp s3://$SITE/studio/create/index.html $T/create.html --only-show-errors
# only the program files this page uses
for f in $(grep -oE '_next/static/chunks/[^"\\ ]+\.js' $T/create.html 2>/dev/null | sort -u); do
  f=$(printf '%s' "$f" | sed 's/%5B/[/g; s/%5D/]/g')
  aws s3 cp "s3://$SITE/$f" "$T/js/$(echo "$f" | tr '/' '_')" --only-show-errors
done
if [ -z "$(ls -A $T/js)" ]; then echo "   ⚠️  Ad maker: could not be read"; UNK=1
elif grep -rqF "Use every word of my script" $T/js; then echo "   ✅ Ad maker: has the new buttons"
else echo "   ❌ Ad maker: still an older version"; OLD=1; fi
echo "2/3 Server"
curl -fsSL "$RAW/studio-server/api/studio_api.py" -o $T/api_new
URL=$(aws lambda get-function --function-name $FN --query Code.Location --output text)
curl -fsS "$URL" -o $T/api.zip && unzip -p $T/api.zip studio_api.py > $T/api_live
same "Studio server" $T/api_new $T/api_live
echo "   🕒 last changed: $(TZ=America/New_York date -d "$(aws lambda get-function-configuration --function-name $FN --query LastModified --output text)" '+%b %d, %I:%M %p') (your time)"
echo "3/3 Video machine programs"
for f in worker.py ad_film.py ad_page.py avatar_job.py; do
  curl -fsSL "$RAW/studio-server/worker/$f" -o $T/w_new; rm -f $T/w_live
  aws s3 cp s3://$B/studio/worker/$f $T/w_live --only-show-errors
  same "$f" $T/w_new $T/w_live
done
echo
if [ $OLD = 1 ]; then echo "❌ NOT fully deployed. Run:  bash ~/go.sh"
elif [ $UNK = 1 ]; then echo "⚠️  Something could not be read. Send Claude this result."
else echo "🎉 YES, everything is deployed. Refresh the page with Ctrl + Shift + R."; fi
