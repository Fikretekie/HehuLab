#!/bin/bash
# ⏳ HehuLab — where is the avatar test now? Only looks, starts and changes nothing.   bash ~/avatar_eta.sh [order]
export B=hehulab-voices-data P=studio/ W=${1:-} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
ON=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=pending,running" "Name=tag:Name,Values=hehu-studio-worker" --query 'length(Reservations[].Instances[])' --output text 2>/dev/null)
export ON
python3 - <<'PY'
import boto3, json, os, re, time
from datetime import datetime, timedelta, timezone
B, P, W = os.environ["B"], os.environ["P"], os.environ["W"]
s3 = boto3.client("s3")
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
    except Exception: return {}
hide = lambda t: re.sub(r"(sk-|hf_|AKIA)\S+", "(key hidden)", str(t))
if not W:
    ids = []
    for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}jobs/1227-", Delimiter="/"):
        ids += [x["Prefix"].split("/")[-2] for x in p.get("CommonPrefixes", [])]
    W = next((j for j in sorted(ids, reverse=True)[:25] if get(f"{P}jobs/{j}/job.json").get("kind") == "avatartest"), "")
if not W: raise SystemExit("⚪ No avatar test was started yet. Start it with:  bash ~/avatar_test.sh start 2")
job, st = get(f"{P}jobs/{W}/job.json"), get(f"{P}jobs/{W}/status.json")
now, begin = datetime.now(timezone.utc), datetime.fromisoformat(job["created"])
gone = (now - begin).total_seconds() / 60
ny = lambda d: d.astimezone(timezone(timedelta(hours=-5))).strftime("%I:%M %p").lstrip("0")
print(f"🧑‍💼 Order {W} · {job.get('face')} · started {ny(begin)}, {gone:.0f} minutes ago")
print(f"🖥️  Video machines on: {os.environ.get('ON') or '?'}")
print(f"📍 {st.get('status')} · {st.get('message')}")
for k, x in ((st.get("report") or {}).get("programs") or {}).items():
    print(f"   {'❌' if x.get('error') else '✅'} {x['name']}: " + (hide(x["error"])[-400:] if x.get("error") else f"ready, drawn in {(x.get('drawing_s') or 0) / 60:.0f} minutes"))
live = st.get("live") or []
if live:
    print("🗒️  Last lines from the machine:")
    for l in live[-5:]: print(f"   {ny(datetime.fromtimestamp(l['t'], timezone.utc))}  {hide(l['m'])[:200]}")
s = st.get("status")
if s == "done": print(f"\n🎬 Finished! Now run:  bash ~/avatar_test.sh page {W}")
elif s == "failed": print(f"\n❌ It stopped: {hide(st.get('owner_error') or '')[-500:]}\n   Copy these lines to Claude.")
elif s == "queued": print("\n⏳ Waiting for the machine." + (" That is longer than normal: copy these lines to Claude." if gone > 10 else " About 45 minutes left."))
else:
    left = 45 - gone
    print(f"\n⏳ Estimate: done about {ny(now + timedelta(minutes=max(5, left - 5)))} to {ny(now + timedelta(minutes=max(15, left + 10)))}" + (" (it takes longer than I guessed)" if left < 5 else ""))
PY
