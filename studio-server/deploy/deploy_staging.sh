#!/bin/bash
# 🚀 HehuLab — put the newest GitHub main on staging.hehulab.org (about 5 minutes).
# Run:  bash ~/deploy_staging.sh            (the newest main)
#       bash ~/deploy_staging.sh studio-v1  (a branch, to test it on staging before it goes to main)
# It downloads main from GitHub, builds the site, uploads it to the staging bucket and refreshes CloudFront.
# Safe: it never deletes anything on staging (old files and the voices folder stay).
set -e
BRANCH=${1:-main}
REPO=https://github.com/Fikretekie/HehuLab.git
BUCKET=hehulab-kids-staging-807954077262
CF=E3JRTINVL61F2X
WORK=/tmp/hehulab-build

echo "🚀 HehuLab → staging.hehulab.org"
echo "1. Checking Node.js..."
NODE_MAJOR=$(node -v 2>/dev/null | sed 's/v\([0-9]*\).*/\1/')
if [ -z "$NODE_MAJOR" ] || [ "$NODE_MAJOR" -lt 18 ]; then
  echo "   STOP: Node.js 18 or newer is needed (found: $(node -v 2>/dev/null || echo none)). Send Claude a screenshot."
  exit 1
fi
echo "   ✓ Node $(node -v)"

echo "2. Downloading the newest $BRANCH from GitHub..."
rm -rf "$WORK"
git clone --depth 1 --branch "$BRANCH" --quiet "$REPO" "$WORK"
cd "$WORK"
echo "   ✓ $(git log -1 --format='%h · %s' | cut -c1-90)"

echo "3. Installing the building tools (about 2 minutes)..."
npm ci --no-audit --no-fund --loglevel=error 2>&1 | tail -3
echo "   ✓ installed"

echo "4. Building the website (about 1 minute)..."
npx next build 2>&1 | grep -E "Compiled|Error|error|Generating static" || true
[ -f out/index.html ] || { echo "   STOP: the build did not finish. Send Claude a screenshot."; exit 1; }
echo "   ✓ built $(find out -type f | wc -l) files"

echo "5. Uploading to staging (live list below)..."
aws s3 sync out/ "s3://$BUCKET/" --exclude "voices/*" --no-progress | sed 's#upload: out/#   ⬆️  #; s# to s3://.*##'
echo "   ✓ uploaded"

echo "6. Refreshing CloudFront so everyone sees the new version..."
ID=$(aws cloudfront create-invalidation --distribution-id "$CF" --paths "/*" --query 'Invalidation.Id' --output text)
printf "   waiting"
for i in $(seq 1 40); do
  S=$(aws cloudfront get-invalidation --distribution-id "$CF" --id "$ID" --query 'Invalidation.Status' --output text)
  [ "$S" = "Completed" ] && break
  printf "."; sleep 10
done
echo " $S"

cd ~ && rm -rf "$WORK"
echo
echo "✅ Done! Open https://staging.hehulab.org/studio/ (press Ctrl + Shift + R once to skip the old copy)."
