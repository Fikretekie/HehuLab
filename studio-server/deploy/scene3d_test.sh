#!/bin/bash
# 🛠️ HehuLab — 8 seconds of 3D film by Blender on our video machine (Dec 28, Fik: "that's the look I want"). Nothing changes for customers.
#   bash ~/scene3d_test.sh start          -> makes the Gallabat film, shows live progress, prints a page to watch it
#   bash ~/scene3d_test.sh start map      -> the 3D map (Gondar, Metema, Gallabat, Doka) instead, Tigrinya · start map-en -> English, for the card · start city | night | highway | plane | takeoff | jet | ship | warship | train | village | heli | tank | march | town (Asmara as a white city model) | war (300 pickups + 500 bikes) -> a new scene (Dec 29) · start fire | fire-night | burn | strike | strike-air | retreat | bridge | falls -> battle and bridge (Dec 30) · start drone | side | gunner | shoulder -> a new camera
#   bash ~/scene3d_test.sh card <order>   -> this film plays on the "3D films" card of the Studio page
#   bash ~/scene3d_test.sh page <order>   -> the progress / result again (starts nothing)
set -o pipefail
export B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
CODE=${CODE:-studio-v1}; RAW=https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server; W=""
if [ "${1:-}" = "card" ]; then  # the finished film becomes the preview on the "3D films" card
  F=$(aws s3 cp s3://$B/${P}jobs/${2:-none}/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s['outputs'][0] if s.get('status')=='done' else '')" 2>/dev/null)
  [ -n "$F" ] || { echo "🟡 That order is not finished. Nothing was changed."; exit 1; }
  aws s3 cp "s3://$B/$F" s3://$B/${P}samples/3d.mp4 --content-type video/mp4 --only-show-errors && echo '{"title": "3D map"}' | aws s3 cp - s3://$B/${P}samples/3d.json --only-show-errors && echo "✅ The 3D films card plays your new film now."
  exit 0
fi
D=$(mktemp -d); trap 'rm -rf $D' EXIT
if [ "${1:-}" = "start" ]; then
  ON=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=pending,running" "Name=tag:Name,Values=hehu-studio-worker" --query 'length(Reservations[].Instances[])' --output text)
  [ "$ON" = "0" ] || { echo "🟡 STOP: the video machine is on now. Wait about 5 minutes after your last film and run this again. Nothing was started."; exit 1; }
  echo "1. Putting the 3D test on our server (14 files)..."
  FILES="scene3d_mark.png scene3d_title.png scene3d_flags.py scene3d_scene.py scene3d_map.py scene3d_world.py scene3d_battle.py scene3d_land.py scene3d_city.py world_map.py map_names.py map_water.py scene3d_job.py worker.py"
  for F in $FILES; do curl -fsSL $RAW/worker/$F -o $D/$F || { echo "   STOP: GitHub did not answer. Nothing was started."; exit 1; }; done
  grep -q 'def do_scene3d' $D/worker.py && grep -q 'CLEANER' $D/scene3d_job.py && grep -q 'ALL_DONE' $D/scene3d_scene.py || { echo "   STOP: GitHub gave an old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  curl -fsSL $RAW/api/city_data.py -o $D/city_data.py || { echo "   STOP: GitHub did not answer. Nothing was started."; exit 1; }; for F in $FILES city_data.py; do aws s3 cp $D/$F s3://$B/${P}worker/$F --only-show-errors || { echo "   STOP: a file could not be saved. Nothing was started."; exit 1; }; done; echo "   ✓ done"
  W=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "2. The order ($W)..."
  W=$W WHAT=${2:-} python3 - <<'PY' || exit 1
import boto3, json, os
from datetime import datetime, timezone
B, P, W = os.environ["B"], os.environ["P"], os.environ["W"]
s3 = boto3.client("s3")
put = lambda n, o: s3.put_object(Bucket=B, Key=f"{P}jobs/{W}/{n}.json", Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
what = os.environ["WHAT"]
shot = {"id": "convoy", "size": os.environ.get("SIZE", "army"), "flag": "sd", "light": "morning", "force": "wrap", **({"cam": what} if what in ("drone", "side", "gunner", "shoulder") else {})}
if what == "war":  # Dec 30: the whole force, from the clouds down (14 seconds)
    shot = {**shot, "size": "war", "cam": "clouds"}
if what == "map":
    shot = {"id": "map", "lang": "ti", "force": "wrap", "who": "ኣር ኤስ ኤፍ", "places": [{"name": n, "lat": a, "lon": o, "role": r} for n, a, o, r in (("ጎንደር", 12.6, 37.47, "road"), ("መተማ", 12.96, 36.20, "road"), ("ጋላባት", 12.97, 36.12, "attack"), ("ዶካ", 13.52, 35.77, "attack"))]}
if what == "map-en":  # the film for the "3D films" card: English names, and the cars start at the border town (Fik, Dec 29: Ethiopia denies they came from its side)
    shot = {"id": "map", "lang": "en", "force": "wrap", "who": "RSF", "places": [{"name": n, "lat": a, "lon": o, "role": r} for n, a, o, r in (("Gallabat", 12.97, 36.12, "road"), ("Doka", 13.52, 35.77, "attack"), ("El Gedaref", 14.04, 35.38, "name"))]}
world = {"city": ("cars", {"place": "city", "cam": "follow"}), "night": ("cars", {"place": "city", "cam": "follow", "light": "night"}), "highway": ("cars", {"place": "highway", "cam": "follow"}), "plane": ("plane", {"kind": "airliner", "act": "fly"}), "takeoff": ("plane", {"kind": "airliner", "act": "takeoff"}),
         "jet": ("plane", {"kind": "fighter", "act": "fly"}), "ship": ("ship", {"kind": "cargo", "cam": "side"}), "warship": ("ship", {"kind": "warship", "cam": "side"}),
         "train": ("train", {"kind": "passenger", "cam": "side"}), "village": ("village", {"cam": "drone"}), "heli": ("heli", {"kind": "transport", "cam": "side"}), "tank": ("tank", {"cam": "side"}), "march": ("march", {"cam": "side", "force": "wrap"})}
battle = {"fire": ("battle", "fire", "ground", "morning"), "fire-night": ("battle", "fire", "ground", "night"), "burn": ("battle", "burn", "ground", "noon"), "strike": ("battle", "strike", "ground", "morning"), "strike-air": ("battle", "strike", "drone", "morning"),
          "retreat": ("battle", "retreat", "ground", "evening"), "bridge": ("bridge", "whole", "ground", "morning"), "falls": ("bridge", "falls", "ground", "morning")}
if what == "town":  # Jan 1: the center of Asmara (the machine reads its streets and houses from OpenStreetMap)
    shot = {"id": "model", "name": "ኣስመራ", "cc": "ER", "lang": "ti", "lat": 15.3353, "lon": 38.9411, "size": "m", "cam": os.environ.get("CAM", "turn"), "light": "morning"}
if what in battle:  # Dec 30
    shot = {**dict(zip(("id", "act", "cam", "light"), battle[what])), "force": "wrap"}
if what in world:
    shot = {"id": world[what][0], "light": "morning", **world[what][1]}
put("job", {"id": W, "kind": "scene3d", "owner": "admin", "email": "", "style": "docu", "title": "🛠️ 3D test: Gallabat", "created": datetime.now(timezone.utc).isoformat(),
            "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}, "frames": 336 if what in ("map", "map-en", "war") else 192, "shot": shot, "samples": 96, "limit_min": 75 if what == "war" else 45})
put("status", {"id": W, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{W}", Body=b"")
print("   ✓ saved")
PY
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' $D/wake.json >/dev/null && echo "   ✓ the video machine: $(cat $D/wake.json)"
  echo "3. Live progress. If this window closes, nothing is lost:  bash ~/scene3d_test.sh page $W"
fi
[ "${1:-}" = "page" ] && W=${2:-}
[ -n "$W" ] || { echo "Use:  bash ~/scene3d_test.sh start   |   bash ~/scene3d_test.sh page <order>"; exit 1; }
LAST=""; LINE=""
for i in $(seq 1 360); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(TZ=America/New_York date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  case "$LINE" in queued*) [ $((i % 9)) = 0 ] && { aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' $D/wake.json >/dev/null 2>&1; echo "   $(TZ=America/New_York date +%H:%M) still waiting, asked again: $(cat $D/wake.json)"; };; esac
  sleep ${NAP:-20}
done
W=$W python3 - <<'PY'
import boto3, json, os, re
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/status.json")["Body"].read())
rep = st.get("report") or {}
print("\n━━━ Lines for Claude (copy them) ━━━")
print(st.get("status"), "all", st.get("took_seconds"), "s", json.dumps(rep), re.sub(r"(sk-|hf_|AKIA)\S+", "(key hidden)", str(st.get("owner_error") or ""))[-600:])
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
if st.get("status") != "done": raise SystemExit("   Not ready. Send Claude the lines above.")
f = st["outputs"][0].rsplit("/", 1)[-1]
s3.copy_object(CopySource={"Bucket": B, "Key": st["outputs"][0]}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="video/mp4", MetadataDirective="REPLACE")
usd = lambda s: s / 3600 * 2.24
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", ContentType="text/html; charset=utf-8", CacheControl="no-cache", Body=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>3D test</title>
<style>body{{font:20px sans-serif;background:#0b1a33;color:#fff;max-width:1300px;margin:24px auto;padding:0 16px}}video{{width:100%;border-radius:14px;background:#000}}</style>
<h1>Gallabat in 3D, {rep["seconds"]:g} seconds</h1><video controls autoplay muted loop playsinline src="{f}"></video><p>No sound yet: this test is about the picture and the movement. Drawing: {rep["drawing_s"] / 60:.0f} minutes, about ${usd(rep["drawing_s"]) / rep["seconds"]:.2f} for each second of film.</p>""".encode())
print(f"\n💲 The whole order: about ${usd(st.get('took_seconds') or 0):.2f} of machine time · drawing about ${usd(rep['drawing_s']) / rep['seconds']:.2f} for each second of film")
print(f"🎬 Open this page:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
