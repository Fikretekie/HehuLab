#!/bin/bash
# ⏳ HehuLab — how much time is left? Only looks, starts and changes nothing. Works for the 3D test and for films.
#   bash ~/eta.sh           -> the newest order, a new line every 30 seconds until it is ready (Ctrl + C closes it; the order goes on)
#   bash ~/eta.sh <order>   -> that order
export B=hehulab-voices-data P=studio/ W=${1:-} NAP=${NAP:-30} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
python3 -u - <<'PY'
import boto3, json, os, re, time
from datetime import datetime, timedelta, timezone
B, P, W, NAP = os.environ["B"], os.environ["P"], os.environ["W"], float(os.environ["NAP"])
s3 = boto3.client("s3")
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
    except s3.exceptions.NoSuchKey: return {}
hide = lambda t: re.sub(r"(sk-|hf_|AKIA)\S+", "(key hidden)", str(t))
try:
    from zoneinfo import ZoneInfo; NY = ZoneInfo("America/New_York")
except Exception: NY = timezone(timedelta(hours=-5))
clock = lambda d: d.astimezone(NY).strftime("%I:%M %p").lstrip("0")
now = lambda: datetime.now(timezone.utc)
if not W:
    ids = set()
    for d in (0, 1):  # today and yesterday
        for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}jobs/{now() - timedelta(days=d):%m%d}-", Delimiter="/"):
            ids |= {x["Prefix"].split("/")[-2] for x in p.get("CommonPrefixes", [])}
    ids = sorted(ids, key=lambda j: str(get(f"{P}jobs/{j}/job.json").get("created") or ""), reverse=True)
    W = next((j for j in ids if get(f"{P}jobs/{j}/status.json").get("status") in ("queued", "running")), ids[0] if ids else "")
if not W: raise SystemExit("⚪ Nothing was started today or yesterday.")
job = get(f"{P}jobs/{W}/job.json")
if not job: raise SystemExit(f"⚪ I can't find the order {W}.")
three = job.get("kind") == "scene3d"
begin = datetime.fromisoformat(job["created"].replace("Z", "+00:00"))
print(f"🎬 {job.get('title') or job.get('kind')} · order {W} · started {clock(begin)}")
last = None
while True:
    st = get(f"{P}jobs/{W}/status.json"); s, msg = st.get("status"), hide(st.get("message") or ""); gone = (now() - begin).total_seconds() / 60
    if s == "done":
        print(f"✅ READY after {(st.get('took_seconds') or gone * 60) / 60:.0f} minutes of work." + (f"  Now run:  bash ~/scene3d_test.sh page {W}" if three else "  Open My videos.")); break
    if s not in ("queued", "running"):
        print(f"❌ It stopped ({s}): {hide(st.get('owner_error') or msg)[-500:]}\n   Copy these lines to Claude."); break
    m, left = re.search(r"about (\d+) min left", msg), None
    if s == "queued": how = f"waiting for a machine ({gone:.0f} min)" + (", then about 20 min (my guess)" if three else "")
    elif m:
        left = max(0, int(m[1]) - (time.time() - (st.get("live_at") or time.time())) / 60) + (1 if three else 0)  # (+ joining the pictures)
        how = f"about {max(1, round(left))} min left → ready about {clock(now() + timedelta(minutes=max(1, left)))}"
    else: how = "the time left comes when the drawing starts" if three and (st.get("progress") or 0) < 13 else "no exact time for this step"
    line = f"{st.get('progress') or 0}% · {msg} · ⏳ {how}"
    if line != last: print(f"{clock(now())}  {line}"); last = line
    quiet = (time.time() - st["live_at"]) / 60 if s == "running" and st.get("live_at") else 0
    if quiet > 15: print(f"   ⚠️ No news from the machine for {quiet:.0f} minutes. Copy these lines to Claude.")
    time.sleep(NAP)
PY
